import numpy as np
import pandas as pd
from .generation import COURSES, REPS, SOURCES, STAGES, LOST, DATES, NUM, END


def validate(raw, as_of=END):
    d = raw.reset_index(drop=True).copy().replace(r"^\s*$", np.nan, regex=True)
    issues = []
    blocked = pd.Series(False, index=d.index)

    def flag(mask, kind, field, action="Quarantine"):
        mask = mask.fillna(False)
        if action == "Quarantine":
            blocked.loc[mask] = True
        for i in d.index[mask]:
            issues.append([i + 1, d.at[i, "id"], kind, field, str(raw.iloc[i].get(field)), action])

    for col in ["id", "customer", "enquiry", "source", "course", "rep", "stage", "reached", "payment", *NUM]:
        if col not in d:
            d[col] = None
        flag(d[col].isna(), "Missing", col)
    for col in ["reason", *DATES]:
        if col not in d:
            d[col] = None
    for col, options in dict(source=SOURCES, rep=REPS, course=COURSES, stage=STAGES+["Lost"],
                             reached=STAGES, reason=LOST, payment=["Paid","Partial","Pending","None due"]).items():
        s = d[col]
        clean = s.astype("string").str.strip().str.lower().map({x.lower(): x for x in options})
        flag(s.notna() & clean.isna(), "Invalid category", col)
        flag(clean.notna() & clean.ne(s), "Category", col, "Standardised")
        d[col] = clean
    for col in DATES:
        s = pd.to_datetime(d[col], errors="coerce", format="%Y-%m-%d")
        flag((d[col].notna() & s.isna()) | (s > as_of), "Invalid date", col)
        d[col] = s
    for col in NUM:
        s = pd.to_numeric(d[col], errors="coerce")
        flag(d[col].notna() & (~np.isfinite(s) | (s < 0)), "Invalid number", col)
        d[col] = s
    flag(d.price.eq(0), "Invalid terms", "price")
    flag(d.discount >= 100, "Invalid terms", "discount")
    enrolled = d.stage.eq("Enrolled")
    lost = d.stage.eq("Lost")
    flag((~lost & d.stage.ne(d.reached)) | (lost & d.reached.eq("Enrolled")) |
         lost.ne(d.reason.notna()), "Invalid stage", "stage")
    for col, required in [("contact", d.reached.ne("New")), ("conversion", enrolled)]:
        flag(required & d[col].isna(), "Missing", col)
        flag((~required & d[col].notna()) | (d[col] < d.enquiry), "Invalid date", col)
    flag(d.conversion < d.contact, "Invalid date", "conversion")
    flag((d.follow_up < d.enquiry) | (d.follow_up < d.contact), "Invalid date", "follow_up")
    due = (d.price * (1-d.discount/100)).round(2)
    ok = (~enrolled & d.payment.eq("None due") & d.paid.eq(0)) | (enrolled & (
        (d.payment.eq("Pending") & d.paid.eq(0)) |
        (d.payment.eq("Paid") & d.paid.eq(due)) |
        (d.payment.eq("Partial") & d.paid.gt(0) & d.paid.lt(due))))
    valid_terms = d.price.gt(0) & d.discount.between(0, 100, inclusive="left")
    flag(~ok & valid_terms, "Payment mismatch", "paid")
    flag(d.id.notna() & d.id.duplicated(False), "Duplicate ID", "id", "Review group")
    flag(~blocked & d.id.where(~blocked).duplicated(), "Duplicate copy", "id")
    d["overdue"] = ~lost & ~enrolled & ((as_of - d.follow_up.fillna(d.contact).fillna(d.enquiry)).dt.days > 7)
    flag(d.overdue & ~blocked, "Overdue", "follow_up", "Retain and contact")
    d["raw_row"] = d.index + 1
    return d.loc[~blocked].copy(), pd.DataFrame(issues, columns=["raw_row","id","issue","field","original","action"])
