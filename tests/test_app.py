from io import BytesIO
from unittest.mock import patch
import streamlit as st
import pandas as pd
import pytest
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest
from src.generation import generate, REPS, SOURCES, COURSES
from src.validation import validate
from src.database import build, load, ROOT
from src.analytics import metrics, analyse, funnel
from src.reporting import workbook
from src.forecast import forecast


@pytest.fixture(scope="module")
def sample(tmp_path_factory):
    path = tmp_path_factory.mktemp("crm")/"test.db"
    build(path)
    return load(path)


def test_reproducible():
    a,b = generate()
    x,y = generate()
    assert a.equals(x) and b.equals(y)
    assert a.id.nunique()==5000 and a.enquiry.str[:7].nunique()==24


def test_audit(sample):
    d,t,q,raw = sample
    assert d.id.is_unique and len(d)==4962
    assert (q.issue=="Duplicate copy").sum()==15
    assert (q.issue=="Payment mismatch").sum()==8
    assert set(q[q.issue=="Category"].raw_row)<=set(d.raw_row)
    assert d.overdue.sum()>0
    assert validate(raw.iloc[:0])[0].empty


@pytest.fixture
def k():
    d = pd.DataFrame(dict(paid=[80,20,0,0],cost=[30,15,5,0],price=[100]*4,discount=[20]*4,
                          enquiry=pd.to_datetime(["2025-01-01"]*4),
                          conversion=pd.to_datetime(["2025-01-04"]*3+[None])))
    return metrics(d,d.iloc[:3],125)


def test_revenue(k):
    assert k["Revenue"]==100 and k["Revenue per enrolment"]==50


def test_conversion(k):
    assert k["Conversion %"]==50 and k["Avg days"]==3


def test_margin(k):
    assert k["Gross profit"]==50 and k["Margin %"]==50


def test_target(k):
    assert k["Achievement %"]==80


def test_empty(sample):
    d=sample[0].iloc[:0]
    assert metrics(d,d,0)["Margin %"]==0
    assert funnel(d).Reached.sum()==0
    assert forecast(pd.DataFrame())[0].empty


def test_forecast():
    m=pd.DataFrame({"Month":pd.date_range("2024-01-01",periods=18,freq="MS"),"Revenue":range(18)})
    result,score=forecast(m)
    assert score.iloc[1].MAE==2 and result.Forecast.count()==3
    m.loc[15:,"Revenue"]=1000
    assert result.Holdout.equals(forecast(m)[0].Holdout)
    assert forecast(m.iloc[::-1])[0].empty


def test_report(sample):
    d,t,q,_=sample
    tables=analyse(d,t,t.month.unique(),REPS,COURSES,SOURCES)
    assert tables["Revenue analysis"].Revenue.sum()==d.paid.sum()
    tables["Data quality report"]=q
    tables["Forecast results"],tables["Errors"]=forecast(tables["Revenue analysis"])
    book=load_workbook(BytesIO(workbook(tables,"Test")))
    assert set(book.sheetnames)==set(tables)
    assert book["Executive summary"]["D5"].value==d.paid.sum()


def test_pages(sample):
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=90).run()
    assert not app.exception
    assert len(app.metric)==8
    pages = app.radio[0].options
    assert len(pages) == 7
    for page, expected in zip(pages, [2, 3, 2, 3, 1, 0, 0]):
        with patch.object(st, "plotly_chart", wraps=st.plotly_chart) as charts:
            app.radio[0].set_value(page).run()
            assert not app.exception, page
            assert app.title[0].value == page
            assert charts.call_count == expected
            for call in charts.call_args_list:
                assert call.args[0].data

    app.select_slider[0].set_value(("2025-01", "2025-12"))
    for control, value in zip(app.multiselect, [COURSES[0], SOURCES[0], REPS[0]]):
        control.select(value)
    with patch.object(st, "download_button", wraps=st.download_button) as download:
        app.run()
        assert not app.exception
        label, payload, filename, mime = download.call_args.args
        assert filename.endswith(".xlsx") and mime.endswith("spreadsheetml.sheet")
        book = load_workbook(BytesIO(payload))
    data, targets, issues, _ = sample
    segment = data[(data.rep == REPS[0]) & (data.source == SOURCES[0]) & (data.course == COURSES[0])]
    summary = book["Executive summary"]
    assert summary["A5"].value == (segment.enquiry.dt.year == 2025).sum()
    assert summary["D5"].value == segment.loc[segment.conversion.dt.year == 2025, "paid"].sum()
    assert summary["I5"].value == targets.loc[(targets.rep == REPS[0]) & targets.month.str.startswith("2025"), "target"].sum()
    assert book["Data quality report"].max_row == len(issues) + 4
    assert len(book.sheetnames) == 13


def test_forecast_requires_training_sales():
    m = pd.DataFrame({"Month": pd.date_range("2024-01-01", periods=12, freq="MS"),
                      "Revenue": [0] * 9 + [100, 200, 300]})
    assert forecast(m)[0].empty
    m.loc[0, "Revenue"] = 50
    result, scores = forecast(m)
    assert result.Month.iloc[-1] == "2025-03"
    assert scores.iloc[1].RMSE == pytest.approx((140000 / 3) ** .5)


def test_duplicate_retains_first_valid_copy(sample):
    raw = sample[3]
    rows = raw[raw.payment == "Paid"].tail(1)
    copies = pd.concat([rows] * 5, ignore_index=True)
    copies.loc[0, "price"] = 0
    copies.loc[3:, "id"] = None
    clean, audit = validate(copies)
    assert clean.raw_row.tolist() == [2]
    assert audit.loc[audit.issue == "Invalid terms", "field"].tolist() == ["price"]
    assert audit.loc[audit.issue == "Duplicate ID", "raw_row"].tolist() == [1, 2, 3]


def test_snapshot_totals(sample):
    data, targets, _, raw = sample
    tables = analyse(data, targets, sorted(targets.month.unique()), REPS, COURSES, SOURCES)
    k = tables["Executive summary"].iloc[0]
    # Reconcile with original rows and payment statuses independently of the KPI code.
    accepted = raw[raw.raw_row.isin(data.raw_row)]
    wins = accepted.payment.isin(["Paid", "Partial"]).sum()
    cash = accepted.paid.sum()
    profit = cash - accepted.loc[accepted.stage == "Enrolled", "cost"].sum()
    assert len(targets) == 120 and not targets.duplicated(["month", "rep"]).any()
    assert k.Leads == len(accepted) and k["Paid enrolments"] == wins
    assert k["Conversion %"] == pytest.approx(100 * wins / len(accepted))
    assert k.Revenue == cash and k["Gross profit"] == profit
    assert k["Margin %"] == pytest.approx(100 * profit / cash)
    assert k["Achievement %"] == pytest.approx(100 * cash / targets.target.sum())
    assert k["Revenue per enrolment"] == pytest.approx(cash / wins)
    assert tables["Pipeline analysis"].Reached.is_monotonic_decreasing
    assert tables["Current stages"].Count.sum() == len(accepted)
    for name in ["Revenue analysis", "Representative performance", "Sales performance", "Sources"]:
        assert tables[name].Revenue.sum() == cash
        assert tables[name]["Gross profit"].sum() == profit
