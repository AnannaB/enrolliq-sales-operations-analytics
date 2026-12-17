"""Deterministic fictional CRM snapshot."""
from datetime import timedelta
import numpy as np
import pandas as pd

END = pd.Timestamp("2025-12-31")
MONTHS = pd.date_range("2024-01-01", END, freq="MS")
REPS = ["Asha Rao", "Kabir Jain", "Neha Das", "Rohan Sen", "Sara Roy"]
SOURCES = ["Search", "Social", "Referral", "Webinar", "Partner"]
COURSES = ["Data Science", "Web Development", "Business Analytics", "Cloud Engineering"]
STAGES = ["New", "Contacted", "Qualified", "Proposal", "Enrolled"]
LOST = ["Budget", "Timing", "Competitor", "No response"]
DATES = ["enquiry", "contact", "conversion", "follow_up"]
NUM = ["price", "discount", "paid", "cost"]


def generate(seed=42):
    r = np.random.default_rng(seed)
    weights = np.array([13, 9, 8, 7, 8, 12, 14, 11, 9, 7, 10, 6] * 2)
    weights = weights * np.linspace(.85, 1.15, 24)
    rows = []
    for i, m in enumerate(r.choice(24, 5000, p=weights / weights.sum())):
        month = MONTHS[m]
        date = month + timedelta(days=int(r.integers(month.days_in_month)))
        rep = r.integers(5)
        src = r.choice(5, p=[.31, .27, .13, .19, .1])
        c = r.integers(4)
        price = [68000, 45000, 32000, 59000][c]
        cost = [31000, 21000, 12500, 43000][c]
        discount = int(r.choice([0, 5, 10, 15, 20]))
        step, last = 0, date
        contact = conversion = reason = None
        for prob in [.91, .73, .76, .54]:
            event = last + timedelta(days=int(r.integers(1, 4 if step == 0 else 12)))
            if event > END:
                break
            last = event
            if r.random() > prob + (.04 - .02 * rep) + [0, -.09, .08, .03, -.02][src]:
                reason = r.choice(LOST)
                break
            step += 1
            if step == 1:
                contact = last
            if step == 4:
                conversion = last
        status = r.choice(["Paid", "Partial", "Pending"], p=[.84, .12, .04]) if step == 4 else "None due"
        paid = round(price * (1 - discount / 100) * {"Paid": 1, "Partial": .5}.get(status, 0))
        name = r.choice("Mira Jai Diya Dev Aman Isha Kiran Leela Tara".split()) + " " + r.choice("Ghosh Malik Nair Lal Shah Gill Patel".split())
        rows.append([f"L{i+1:05}", name, date, SOURCES[src], COURSES[c], REPS[rep],
                     "Lost" if reason else STAGES[step], contact, conversion, price, discount,
                     status, paid, cost, reason, last if last != date else None, STAGES[step]])
    raw = pd.DataFrame(rows, columns="id customer enquiry source course rep stage contact conversion price discount payment paid cost reason follow_up reached".split())
    for col in DATES:
        raw[col] = raw[col].dt.strftime("%Y-%m-%d")
    raw.loc[:9, "customer"] = None
    raw.loc[10:17, "enquiry"] = "2025-02-30"
    raw.loc[18:25, "discount"] = 120
    raw.loc[26:33, "paid"] = 999999
    raw.loc[34:45, "source"] = " social "
    raw.loc[46:49, "course"] = "Unknown"
    targets = pd.DataFrame([(d.strftime("%Y-%m"), rep, round(w * 47000 * (1.1 - j * .05), -3))
                            for d, w in zip(MONTHS, weights) for j, rep in enumerate(REPS)],
                           columns=["month", "rep", "target"])
    return pd.concat([raw, raw.iloc[100:115]], ignore_index=True), targets
