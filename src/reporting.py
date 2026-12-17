from io import BytesIO
import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from .analytics import insights
from .forecast import forecast


def report_tables(tables, issues):
    """Use identical calculations for downloaded and command-line workbooks."""
    results, scores = forecast(tables["Revenue analysis"])
    summary = tables["Executive summary"].iloc[0]
    notes = list(insights(tables)) if summary.Leads or summary.Revenue else []
    return {
        **tables,
        "Data quality report": issues,
        "Forecast results": results,
        "Forecast errors": scores,
        "Recommendations": pd.DataFrame({"Insight": notes}),
    }


def workbook(tables, scope):
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        for title, frame in tables.items():
            if not len(frame.columns):
                frame = pd.DataFrame({"Status":["Insufficient history for evaluation"]})
            frame.to_excel(writer, sheet_name=title, index=False, startrow=3)
            ws = writer.sheets[title]
            ws.freeze_panes = "B5"
            ws.sheet_view.showGridLines = False
            ws.auto_filter.ref = f"A4:{get_column_letter(ws.max_column)}{ws.max_row}"
            ws["A1"] = f"EnrollIQ   /   {title}    •    SYNTHETIC"
            ws["A1"].font = Font(size=15, bold=True, color="142F50")
            ws.row_dimensions[1].height = 28
            ws["A2"] = "Full CRM snapshot" if title=="Data quality report" else scope
            for col in ws.columns:
                head = col[3]
                head.fill = PatternFill("solid", fgColor="087F78")
                head.font = Font(color="FFFFFF", bold=True)
                ws.column_dimensions[head.column_letter].width = min(110, max(17, max(len(str(x.value)) for x in col[3:])+5))
                for cell in col[4:]:
                    if cell.row % 2:
                        cell.fill = PatternFill("solid", fgColor="EDF5F7")
                    if "%" in head.value:
                        cell.number_format = '0.0"%"'
                    elif head.value in ["Revenue","Gross profit","Target","Discounts","Revenue per enrolment","Actual","Holdout","Naive","Forecast","MAE","RMSE","price","paid","cost"]:
                        cell.number_format = '"₹"#,##0'
                    elif head.value == "Avg days":
                        cell.number_format = "0.0"
    return buf.getvalue()


if __name__ == "__main__":
    from .analytics import analyse
    from .database import ROOT, load
    from .generation import REPS, SOURCES, COURSES

    data, targets, issues, _ = load()
    tables = analyse(data, targets, sorted(targets.month.unique()), REPS, COURSES, SOURCES)
    tables = report_tables(tables, issues)
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT/"reports/EnrollIQ-Synthetic.xlsx").write_bytes(workbook(tables, "2024–2025 | All segments"))
    print(tables["Forecast errors"].to_string(index=False))
