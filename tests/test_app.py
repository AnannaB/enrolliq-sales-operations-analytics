from io import BytesIO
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


def test_pages():
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=90).run()
    assert not app.exception
    assert len(app.metric)==8
    for page in app.radio[0].options:
        app.radio[0].set_value(page).run()
        assert not app.exception, page
    app.multiselect[0].select(COURSES[0]).run()
    assert not app.exception
