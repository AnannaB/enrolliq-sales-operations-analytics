import pandas as pd
import plotly.express as px
import streamlit as st
from src.analytics import insights
from src.forecast import forecast
from src.reporting import workbook

TITLES = ["Executive Overview", "Sales Pipeline", "Sales Representative Performance",
          "Revenue and Financial Analytics", "Revenue Forecasting", "CRM Data Quality", "Reports and Insights"]
COLORS = ["#087F78","#193A60","#D39B54","#789CB9","#86BBB5","#475A73"]


def show(frame):
    if frame.empty:
        st.caption("No matching records.")
    else:
        st.dataframe(frame.round(2), hide_index=True, width="stretch")


def chart(frame, x, y, title, kind="bar", money=True):
    if frame.empty:
        st.caption(f"{title} · No matching records")
        return
    with st.container(border=True):
        st.markdown(f"**{title}**")
        fig = getattr(px, kind)(frame, x=x, y=y, color_discrete_sequence=COLORS)
        fig.update_layout(height=325, margin=dict(t=12,b=0,l=0,r=5), barmode="group",
                          legend=dict(orientation="h", title="", y=-.28), hovermode="x unified",
                          plot_bgcolor="white", font_color="#193A60", separators=".,")
        fig.update_xaxes(title=None, type="category")
        fig.update_yaxes(title=None, tickprefix="₹" if money else "", gridcolor="#ecf0f4")
        if kind=="line":
            fig.update_traces(mode="lines+markers")
        st.plotly_chart(fig, theme=None, width="stretch")


def cards(k, names):
    for i, name in enumerate(names):
        if i%4 == 0:
            cols = st.columns(4)
        v = k[name]
        label = f"{v:.1f}%" if "%" in name else f"{v:,.0f}" if name in ("Leads","Paid enrolments") else f"₹{v:,.0f}"
        cols[i%4].metric(name, label)


def render(page, t, data, raw, issues, scope):
    k = t["Executive summary"].iloc[0]
    m, c, s, r = [t[x] for x in ["Revenue analysis","Sales performance","Sources","Representative performance"]]
    if page == 0:
        cards(k, list(k.index[:8]))
        if k.Revenue:
            best = c.loc[c.Revenue.idxmax()]
            st.info(f"{best.Course} leads with {best.Revenue/k.Revenue:.1%} of collections. "
                    f"Collections are ₹{abs(k.Revenue-k.Target):,.0f} {'above' if k.Revenue>=k.Target else 'below'} target. "
                    f"{len(t['Overdue'])} open leads need follow-up.")
        a,b = st.columns([3,2])
        with a:
            chart(m,"Month",["Revenue","Target"],"Collections vs target","line")
        with b:
            chart(c.sort_values("Revenue",ascending=False),"Course","Revenue","Collections by course")
    elif page == 1:
        f = t["Pipeline analysis"]
        a,b = st.columns(2)
        with a:
            st.subheader("Cumulative progression")
            fig = px.funnel(f,x="Reached",y="Stage",color_discrete_sequence=COLORS)
            fig.update_layout(height=320,margin=dict(t=0,b=0))
            st.plotly_chart(fig, width="stretch")
            show(f)
            st.caption("Progress uses the previous step as denominator. Drop-off includes open opportunities and pending payments.")
        with b:
            chart(t["Current stages"],"Stage","Count","Current stage • mutually exclusive",money=False)
            chart(t["Loss reasons"],"Reason","Count","Lost opportunities",money=False)
        st.subheader("Overdue by more than seven days")
        show(t["Overdue"])
    elif page == 2:
        chart(r,"Rep",["Revenue","Target"],"Collections vs full target")
        chart(r,"Rep",["Leads","Paid enrolments"],"Enquiry cohort",money=False)
        show(r)
        st.caption("Avg days measures enquiry to conversion for paid leads. Click any column to sort.")
    elif page == 3:
        cards(k,["Revenue","Gross profit","Margin %","Achievement %"])
        chart(m,"Month",["Revenue","Gross profit","Target"],"Monthly financials","line")
        a,b = st.columns(2)
        with a:
            chart(c,"Course",["Revenue","Discounts"],"Discount value vs collections")
            show(c)
        with b:
            chart(s,"Source","Revenue","Source contribution")
            show(s)
        st.subheader("Monthly ledger")
        show(m)
        st.caption("Profit = collections less full delivery costs for all enrolments. Growth is blank after zero revenue or without a prior month.")
    elif page == 5:
        st.caption("Full CRM audit across all filters. Raw row numbers start at 1, excluding the header.")
        for col, (label,value) in zip(st.columns(4),[("Raw rows",len(raw)),("Accepted",len(data)),
             ("Quarantined",len(raw)-len(data)),("Overdue",data.overdue.sum())]):
            col.metric(label,int(value))
        show(issues.groupby(["issue","action"]).size().reset_index(name="Flags"))
        st.caption("First valid ID retained. Invalid records and extra copies are quarantined. Category repairs and overdue flags retain the lead.")
        selection = st.multiselect("Inspect issue types",issues.issue.unique())
        selected = issues[issues.issue.isin(selection)] if selection else issues
        show(selected)
        with st.expander("Original records with selected flags"):
            show(raw[raw.raw_row.isin(selected.raw_row)])
        for label,frame in [("Validation report",issues),("Clean leads",data)]:
            st.download_button(label,frame.to_csv(index=False).encode("utf-8-sig"),f"Synthetic {label}.csv","text/csv")
    else:
        results,scores = forecast(m)
        if page == 4:
            if results.empty:
                st.info("Select at least 12 consecutive months with some revenue.")
                return
            chart(results,"Month",["Actual","Holdout","Naive","Forecast"],"Collections • three-month outlook","line")
            show(results.tail(3)[["Month","Forecast"]])
            st.subheader("Final three historical months • errors in INR")
            show(scores)
            st.caption("Ridge fits trend and annual seasonality. The baseline repeats the last training month. Lower errors are better. The outlook refits on all selected months. Short history, changing demand and sparse filters limit reliability.")
        else:
            notes = list(insights(t)) if k.Leads or k.Revenue else []
            for note in notes:
                st.markdown(f"- {note}")
            if not notes:
                st.info("No recommendations triggered for this selection.")
            t.update({"Data quality report":issues,"Forecast results":results,"Forecast errors":scores,
                      "Recommendations":pd.DataFrame({"Insight":notes})})
            st.caption("Workbook includes filtered results and the full synthetic CRM audit. Forecast requires 12 months and some revenue.")
            st.download_button("Download Excel workbook",workbook(t,scope),"EnrollIQ-Synthetic.xlsx",
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",type="primary")
