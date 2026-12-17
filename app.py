import streamlit as st
from src.database import load, DB, ROOT
from src.analytics import analyse
from src.generation import MONTHS, COURSES, SOURCES, REPS
from pages.views import render, TITLES

st.set_page_config(page_title="EnrollIQ | Sales intelligence", layout="wide")
st.html((ROOT/"assets/style.css").read_text())
@st.cache_data(show_spinner=False)
def snapshot(modified):
    return load(DB)


data, targets, issues, raw = snapshot(DB.stat().st_mtime_ns if DB.exists() else 0)
labels = MONTHS.strftime("%Y-%m").tolist()
with st.sidebar:
    st.html('<div class="brand">Enroll<span>IQ</span></div>')
    page = st.radio("Workspace", TITLES, label_visibility="collapsed")
    st.divider()
    st.caption("FILTERS   /   Empty selects all")
    start, end = st.select_slider("Reporting months",labels,value=(labels[0], labels[-1]))
    courses = st.multiselect("Course", COURSES) or COURSES
    sources = st.multiselect("Lead source", SOURCES) or SOURCES
    reps = st.multiselect("Representative", REPS) or REPS
    st.caption("Synthetic CRM · Snapshot 31 Dec 2025")
months = [m for m in labels if start <= m <= end]
scope = f"{start} to {end} | {', '.join(courses)} | {', '.join(sources)} | {', '.join(reps)}"
tables = analyse(data, targets, months, reps, courses, sources)
st.html(f'<div class="kicker">SALES OPERATIONS   /   SYNTHETIC DATA    ·    {start} — {end}</div>')
st.title(page)
if page != TITLES[5]:
    st.caption("Lead metrics follow enquiry month through the snapshot. Financial metrics follow enrolment month. All amounts in INR.")
    if len(courses)<len(COURSES) or len(sources)<len(SOURCES):
        st.info("Achievement compares selected collections with the full representative targets across all courses and sources.")
    k = tables["Executive summary"].iloc[0]
    if not k.Leads and not k.Revenue:
        st.info("No leads or collections in this selection. Try widening the filters.")
render(TITLES.index(page), tables, data, raw, issues, scope)
