from __future__ import annotations
import os
from pathlib import Path
import pandas as pd
import streamlit as st
from archilens.claude import suggest_corrections
from archilens.io import excel_report, validate_tables
from archilens.quality import analyze_quality

ROOT = Path(__file__).parent
TABLE_FILES = {"applications":"applications.csv", "business_processes":"business_processes.csv", "data_objects":"data_objects.csv", "process_applications":"process_applications.csv", "process_data_objects":"process_data_objects.csv"}
st.set_page_config(page_title="ArchiLens", page_icon="🔎", layout="wide")
st.title("🔎 ArchiLens")
st.caption("Enterprise Architecture Data Quality Analyser")
st.markdown("Explore application, process and data-object relationships, find quality issues, and export a review-ready report.")

with st.sidebar:
    st.header("Architecture data")
    st.caption("Start with included sample data or replace any table with a CSV upload.")
    tables = {}
    for name, filename in TABLE_FILES.items():
        uploaded = st.file_uploader(f"{name.replace('_', ' ').title()} CSV", type="csv", key=f"upload_{name}")
        try:
            tables[name] = pd.read_csv(uploaded) if uploaded else pd.read_csv(ROOT / "data" / filename)
        except Exception as exc:
            st.error(f"Could not read {name}: {exc}")
            st.stop()
    st.divider()
    st.subheader("Claude suggestions")
    api_key = st.text_input("Anthropic API key (optional)", type="password", value=os.getenv("ANTHROPIC_API_KEY", ""), help="Used only when you request suggestions. Never saved by ArchiLens.")

errors = validate_tables(tables)
if errors:
    st.error("The uploaded data is incomplete.\n\n" + "\n".join(f"• {e}" for e in errors))
    st.stop()
issues = analyze_quality(tables)
total = sum(len(tables[n]) for n in ("applications", "business_processes", "data_objects"))
high = int((issues.severity == "High").sum()) if not issues.empty else 0
c1, c2, c3, c4 = st.columns(4)
c1.metric("Architecture records", total); c2.metric("Quality findings", len(issues)); c3.metric("High severity", high); c4.metric("Processes", len(tables["business_processes"]))
overview, findings, relationships, suggestions, dictionary = st.tabs(["Overview", "Quality findings", "Relationships", "Claude review", "Data dictionary"])
with overview:
    st.subheader("Quality overview")
    if issues.empty: st.success("No quality issues found.")
    else:
        left, right = st.columns(2)
        left.bar_chart(issues.groupby("severity").size().rename("Findings")); right.bar_chart(issues.groupby("rule").size().rename("Findings"))
    st.subheader("Architecture inventory")
    st.dataframe(pd.DataFrame({"Entity":["Applications","Business processes","Data objects"],"Records":[len(tables[n]) for n in ("applications","business_processes","data_objects")]}), hide_index=True, use_container_width=True)
    st.download_button("Download Excel report", excel_report(tables, issues), "archilens_quality_report.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
with findings:
    st.subheader("Detected quality issues")
    if issues.empty: st.success("No findings for the loaded data.")
    else:
        f1, f2 = st.columns(2)
        severity = f1.multiselect("Severity", sorted(issues.severity.unique()), default=sorted(issues.severity.unique()))
        rules = f2.multiselect("Rule", sorted(issues.rule.unique()), default=sorted(issues.rule.unique()))
        st.dataframe(issues[issues.severity.isin(severity) & issues.rule.isin(rules)], hide_index=True, use_container_width=True)
    st.caption("Rules: missing required values/owners, duplicate names, orphaned references, and processes with no mappings.")
with relationships:
    st.subheader("Process to system mappings")
    pa = tables["process_applications"].merge(tables["business_processes"][["process_id","name"]], on="process_id", how="left", suffixes=("","_process"))
    pa = pa.merge(tables["applications"][["application_id","name"]], on="application_id", how="left", suffixes=("_process","_application"))
    if not pa.empty: st.dataframe(pa.rename(columns={"name_process":"process_name","name_application":"application_name"}), hide_index=True, use_container_width=True)
    st.subheader("Process to data-object mappings")
    pdm = tables["process_data_objects"].merge(tables["business_processes"][["process_id","name"]], on="process_id", how="left", suffixes=("","_process"))
    pdm = pdm.merge(tables["data_objects"][["data_object_id","name"]], on="data_object_id", how="left", suffixes=("_process","_object"))
    if not pdm.empty: st.dataframe(pdm.rename(columns={"name_process":"process_name","name_object":"data_object_name"}), hide_index=True, use_container_width=True)
with suggestions:
    st.subheader("Human reviewed suggestions")
    st.caption("Claude suggestions are advisory. When requested, issue details and up to 100 records per table are sent to Anthropic for analysis. Check your organization’s data-sharing policy first. Nothing changes in your source data unless you approve and download the proposed corrections.")
    if "suggestions" not in st.session_state: st.session_state.suggestions = []
    if st.button("Generate suggestions with Claude", disabled=not bool(len(issues)), type="primary"):
        try:
            with st.spinner("Requesting suggestions…"): st.session_state.suggestions = suggest_corrections(issues, tables, api_key)
        except Exception as exc: st.error(str(exc))
    if st.session_state.suggestions:
        reviewed = pd.DataFrame(st.session_state.suggestions)
        if "approved" not in reviewed: reviewed["approved"] = False
        edited = st.data_editor(reviewed, hide_index=True, use_container_width=True, disabled=[c for c in reviewed.columns if c != "approved"], column_config={"approved":st.column_config.CheckboxColumn("Approve", help="Check only after human validation.")})
        approved = edited[edited.approved]
        if not approved.empty: st.download_button("Download approved correction proposal", approved.drop(columns="approved").to_csv(index=False).encode("utf-8"), "archilens_approved_corrections.csv", "text/csv")
    else: st.info("Add an API key in the sidebar, then generate suggestions when wanted. Quality checks work without Claude.")
with dictionary:
    st.subheader("Data dictionary")
    st.markdown("""| Entity | Key | Core attributes | Relationship |
|---|---|---|---|
| Application | `application_id` | name, description, owner, criticality, lifecycle, technology | Supports processes; may own data objects |
| Business process | `process_id` | name, description, owner, criticality | Linked through mapping tables |
| Data object | `data_object_id` | name, description, owner, sensitivity, system_of_record | Linked to processes; system_of_record points to application |
| Process application | (`process_id`, `application_id`) | relationship | Many-to-many process/application bridge |
| Process data object | (`process_id`, `data_object_id`) | relationship | Many-to-many process/data bridge |""")
