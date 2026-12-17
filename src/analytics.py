import pandas as pd
from .generation import STAGES


def ratio(a, b):
    return a / b if b else 0.


def metrics(leads, sales, target):
    wins = leads[leads.paid > 0]
    revenue = sales.paid.sum()
    profit = revenue - sales.cost.sum()
    return {"Leads": len(leads), "Paid enrolments": len(wins),
            "Conversion %": 100 * ratio(len(wins), len(leads)), "Revenue": revenue,
            "Gross profit": profit, "Margin %": 100 * ratio(profit, revenue),
            "Achievement %": 100 * ratio(revenue, target),
            "Revenue per enrolment": ratio(revenue, (sales.paid > 0).sum()),
            "Target": target, "Avg days": (wins.conversion-wins.enquiry).dt.days.mean(),
            "Discounts": (sales.price * sales.discount / 100).sum()}


def funnel(leads):
    reached = leads.reached.map(STAGES.index)
    counts = [(reached >= i).sum() for i in range(len(STAGES))] + [(leads.paid > 0).sum()]
    f = pd.DataFrame({"Stage": STAGES + ["Payment received"], "Reached": counts})
    f.loc[0,"Stage"] = "Enquiry"
    f["Progress %"] = f.Reached.div(f.Reached.shift().replace(0, float("nan")))*100
    f["Drop-off"] = f.Reached.shift() - f.Reached
    return f


def analyse(data, targets, months, reps, courses, sources):
    base = data[data.rep.isin(reps) & data.course.isin(courses) & data.source.isin(sources)]
    enquiry_month = base.enquiry.dt.strftime("%Y-%m")
    conversion_month = base.conversion.dt.strftime("%Y-%m")
    leads = base[enquiry_month.isin(months)]
    sales = base[conversion_month.isin(months)]
    t = targets[targets.month.isin(months) & targets.rep.isin(reps)]
    tables = {"Executive summary": pd.DataFrame([metrics(leads, sales, t.target.sum())]),
              "Pipeline analysis": funnel(leads),
              "Current stages": leads.stage.value_counts().rename_axis("Stage").reset_index(name="Count"),
              "Loss reasons": leads.reason.value_counts().rename_axis("Reason").reset_index(name="Count"),
              "Overdue": leads[leads.overdue.eq(1)]}
    for field, values, title in [("month",months,"Revenue analysis"), ("rep",reps,"Representative performance"),
                                ("course",courses,"Sales performance"), ("source",sources,"Sources")]:
        rows = []
        for v in values:
            if field == "month":
                a = base[enquiry_month == v]
                b = base[conversion_month == v]
            else:
                a, b = leads[leads[field]==v], sales[sales[field]==v]
            goal = t.loc[t[field]==v,"target"].sum() if field in t else 0
            row = metrics(a,b,goal)
            if field not in t:
                del row["Target"], row["Achievement %"]
            rows.append({field.title():v, **row})
        tables[title] = pd.DataFrame(rows)
    m = tables["Revenue analysis"]
    m["Growth %"] = (m.Revenue / m.Revenue.shift().replace(0,float("nan"))-1)*100
    return tables


def insights(t):
    k = t["Executive summary"].iloc[0]
    for _, s in t["Sources"].iterrows():
        if s.Leads >= 30 and s["Conversion %"] < .8*k["Conversion %"]:
            yield f"Review {s.Source} targeting. Conversion is {s['Conversion %']:.1f}% against {k['Conversion %']:.1f}% overall."
    for _, c in t["Sales performance"].iterrows():
        if c.Revenue > 0 and c.Revenue >= t["Sales performance"].Revenue.median() and c["Margin %"] < k["Margin %"]:
            yield f"Check delivery costs and discounts for {c.Course}. Revenue is ₹{c.Revenue:,.0f} with a below-average {c['Margin %']:.1f}% margin."
    for _, r in t["Representative performance"].iterrows():
        if r["Achievement %"] < 100:
            yield f"Review {r.Rep}’s pipeline. Selected collections are ₹{r.Target-r.Revenue:,.0f} short of the full target."
    for _, f in t["Pipeline analysis"].iterrows():
        if f["Progress %"] < 70:
            yield f"Review handoffs into {f.Stage}. {f['Drop-off']:.0f} leads have yet to reach this step, including losses."
