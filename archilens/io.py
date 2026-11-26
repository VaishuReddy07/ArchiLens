"""Input validation and report exports."""
from __future__ import annotations
from io import BytesIO
import pandas as pd

REQUIRED_COLUMNS = {
    "applications": {"application_id", "name", "owner"},
    "business_processes": {"process_id", "name", "owner"},
    "data_objects": {"data_object_id", "name", "owner"},
    "process_applications": {"process_id", "application_id"},
    "process_data_objects": {"process_id", "data_object_id"},
}

def validate_tables(tables: dict[str, pd.DataFrame]) -> list[str]:
    errors = []
    for name, required in REQUIRED_COLUMNS.items():
        if name not in tables:
            errors.append(f"Missing table: {name}")
        else:
            missing = sorted(required - set(tables[name].columns))
            if missing:
                errors.append(f"{name} is missing columns: {', '.join(missing)}")
    return errors

def excel_report(tables: dict[str, pd.DataFrame], issues: pd.DataFrame) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for name, df in tables.items():
            df.to_excel(writer, sheet_name=name[:31], index=False)
        issues.to_excel(writer, sheet_name="quality_issues", index=False)
        summary = issues.groupby(["severity", "rule"], dropna=False).size().rename("count").reset_index() if not issues.empty else pd.DataFrame(columns=["severity", "rule", "count"])
        summary.to_excel(writer, sheet_name="summary", index=False)
    return output.getvalue()
