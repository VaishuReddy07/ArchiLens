"""Deterministic data quality rules for the ArchiLens model."""
from __future__ import annotations

from typing import Mapping
import pandas as pd

TABLES = ("applications", "business_processes", "data_objects")
KEYS = {"applications": "application_id", "business_processes": "process_id", "data_objects": "data_object_id"}
REQUIRED = {
    "applications": ["application_id", "name", "owner"],
    "business_processes": ["process_id", "name", "owner"],
    "data_objects": ["data_object_id", "name", "owner"],
}


def _issue(rule: str, severity: str, entity_type: str, entity_id: object, entity_name: object,
           field: str, message: str, suggested_value: str = "") -> dict:
    return {"rule": rule, "severity": severity, "entity_type": entity_type,
            "entity_id": _text(entity_id), "entity_name": _text(entity_name), "field": field,
            "message": message, "suggested_value": suggested_value}


def _text(value: object) -> str:
    """Normalize CSV values so blank cells do not become the string 'nan'."""
    return "" if pd.isna(value) else str(value).strip()


def analyze_quality(tables: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    """Return one row per issue, including duplicate and referential integrity checks."""
    issues: list[dict] = []
    for table in TABLES:
        df = tables.get(table, pd.DataFrame()).copy()
        key = KEYS[table]
        for col in REQUIRED[table]:
            if col not in df.columns:
                continue
            missing = df[col].isna() | df[col].astype("string").str.strip().eq("")
            for _, row in df[missing].iterrows():
                issues.append(_issue("Missing required value", "High" if col in (key, "owner") else "Medium",
                    table, row.get(key, ""), row.get("name", ""), col, f"{col.replace('_', ' ').title()} is missing."))
        if key in df.columns:
            normalized_ids = df[key].astype("string").str.strip()
            duplicate_ids = normalized_ids.notna() & normalized_ids.ne("") & normalized_ids.duplicated(keep=False)
            for _, row in df[duplicate_ids].iterrows():
                issues.append(_issue("Duplicate identifier", "High", table, row.get(key, ""), row.get("name", ""),
                    key, f"Identifier {row.get(key, '')} is used by multiple {table.replace('_', ' ')} records."))
        if key in df.columns and "name" in df.columns:
            normalized = df["name"].astype("string").str.strip().str.casefold()
            dup = normalized.notna() & normalized.ne("") & normalized.duplicated(keep=False)
            for _, row in df[dup].iterrows():
                issues.append(_issue("Duplicate name", "Medium", table, row.get(key, ""), row.get("name", ""),
                    "name", "Name is duplicated within this entity type; confirm whether these are separate records."))

    apps = tables.get("applications", pd.DataFrame())
    processes = tables.get("business_processes", pd.DataFrame())
    objects = tables.get("data_objects", pd.DataFrame())
    app_ids = set(apps.get("application_id", pd.Series(dtype=str)).dropna().astype(str).str.strip())
    process_ids = set(processes.get("process_id", pd.Series(dtype=str)).dropna().astype(str).str.strip())
    object_ids = set(objects.get("data_object_id", pd.Series(dtype=str)).dropna().astype(str).str.strip())
    for _, row in objects.iterrows():
        record_id = str(row.get("data_object_id", "")).strip()
        system = _text(row.get("system_of_record", ""))
        if system and system not in app_ids:
            issues.append(_issue("Orphaned system of record", "High", "data_objects", record_id,
                row.get("name", ""), "system_of_record", f"Referenced application {system} does not exist."))
    pa = tables.get("process_applications", pd.DataFrame())
    if "application_id" in pa:
        for _, row in pa.iterrows():
            ref = _text(row.get("application_id", ""))
            if not ref:
                issues.append(_issue("Missing relationship reference", "High", "process_applications",
                    _text(row.get("process_id", "")), _text(row.get("process_id", "")), "application_id",
                    "Application reference is missing."))
            if ref and ref not in app_ids:
                issues.append(_issue("Orphaned application reference", "High", "process_applications",
                    row.get("process_id", ""), row.get("process_id", ""), "application_id",
                    f"Referenced application {ref} does not exist."))
            refp = _text(row.get("process_id", ""))
            if not refp:
                issues.append(_issue("Missing relationship reference", "High", "process_applications",
                    _text(row.get("application_id", "")), _text(row.get("application_id", "")), "process_id",
                    "Process reference is missing."))
            if refp and refp not in process_ids:
                issues.append(_issue("Orphaned process reference", "High", "process_applications", refp, refp,
                    "process_id", f"Referenced process {refp} does not exist."))
    pdm = tables.get("process_data_objects", pd.DataFrame())
    for _, row in pdm.iterrows():
        refp, refd = _text(row.get("process_id", "")), _text(row.get("data_object_id", ""))
        if not refp:
            issues.append(_issue("Missing relationship reference", "High", "process_data_objects", refd, refd,
                "process_id", "Process reference is missing."))
        if not refd:
            issues.append(_issue("Missing relationship reference", "High", "process_data_objects", refp, refp,
                "data_object_id", "Data object reference is missing."))
        if refp and refp not in process_ids:
            issues.append(_issue("Orphaned process reference", "High", "process_data_objects", refp, refp,
                "process_id", f"Referenced process {refp} does not exist."))
        if refd and refd not in object_ids:
            issues.append(_issue("Orphaned data object reference", "High", "process_data_objects", refp, refp,
                "data_object_id", f"Referenced data object {refd} does not exist."))
    linked_apps = pa[
        pa.get("process_id", pd.Series(dtype=str)).astype("string").str.strip().isin(process_ids)
        & pa.get("application_id", pd.Series(dtype=str)).astype("string").str.strip().isin(app_ids)
    ] if {"process_id", "application_id"} <= set(pa.columns) else pd.DataFrame()
    linked_objects = pdm[
        pdm.get("process_id", pd.Series(dtype=str)).astype("string").str.strip().isin(process_ids)
        & pdm.get("data_object_id", pd.Series(dtype=str)).astype("string").str.strip().isin(object_ids)
    ] if {"process_id", "data_object_id"} <= set(pdm.columns) else pd.DataFrame()
    linked = set(linked_apps.get("process_id", pd.Series(dtype=str)).astype(str).str.strip()) | set(linked_objects.get("process_id", pd.Series(dtype=str)).astype(str).str.strip())
    for _, row in processes.iterrows():
        pid = str(row.get("process_id", "")).strip()
        if pid and pid not in linked:
            issues.append(_issue("Unmapped process", "Medium", "business_processes", pid, row.get("name", ""),
                "process_id", "Process has no application or data-object relationships."))
    columns = ["rule", "severity", "entity_type", "entity_id", "entity_name", "field", "message", "suggested_value"]
    return pd.DataFrame(issues, columns=columns)
