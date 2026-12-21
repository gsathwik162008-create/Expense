"""CSV and formatted Excel report generation."""

from io import BytesIO

import pandas as pd


EXPORT_COLUMNS = [
    "id",
    "date",
    "title",
    "category",
    "amount",
    "payment_method",
    "description",
    "is_recurring",
]
EXPORT_LABELS = {
    "id": "ID",
    "date": "Date",
    "title": "Expense Title",
    "category": "Category",
    "amount": "Amount (₹)",
    "payment_method": "Payment Method",
    "description": "Description",
    "is_recurring": "Recurring",
}


def prepare_export(expenses):
    available = [column for column in EXPORT_COLUMNS if column in expenses.columns]
    result = expenses.loc[:, available].copy().rename(columns=EXPORT_LABELS)
    if "Date" in result:
        result["Date"] = pd.to_datetime(result["Date"], errors="coerce")
    if "Amount (₹)" in result:
        result["Amount (₹)"] = pd.to_numeric(
            result["Amount (₹)"], errors="raise"
        ).round(2)
    if "Recurring" in result:
        result["Recurring"] = result["Recurring"].map({1: "Yes", 0: "No"}).fillna("No")
    return result


def to_csv_bytes(expenses):
    return prepare_export(expenses).to_csv(index=False, date_format="%Y-%m-%d").encode(
        "utf-8-sig"
    )


def to_excel_bytes(expenses):
    from openpyxl import load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    output = BytesIO()
    prepare_export(expenses).to_excel(output, index=False, sheet_name="Expenses")
    output.seek(0)
    workbook = load_workbook(output)
    worksheet = workbook["Expenses"]
    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions
    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="168C68")
        cell.alignment = Alignment(vertical="center")
    headers = {cell.value: cell.column for cell in worksheet[1]}
    for row in range(2, worksheet.max_row + 1):
        if "Date" in headers:
            worksheet.cell(row, headers["Date"]).number_format = "dd mmm yyyy"
        if "Amount (₹)" in headers:
            worksheet.cell(row, headers["Amount (₹)"]).number_format = (
                '"₹"#,##0.00;[Red]-"₹"#,##0.00'
            )
    for column in worksheet.columns:
        width = min(
            max(len(str(cell.value or "")) for cell in column) + 2,
            42,
        )
        worksheet.column_dimensions[column[0].column_letter].width = max(width, 12)
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()
