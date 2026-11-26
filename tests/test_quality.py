import pandas as pd
from archilens.quality import analyze_quality
from archilens.io import validate_tables, excel_report

def sample():
    return {"applications":pd.DataFrame([{"application_id":"A1","name":"Portal","owner":""},{"application_id":"A2","name":" portal ","owner":"Team"}]),
        "business_processes":pd.DataFrame([{"process_id":"P1","name":"Unmapped","owner":"Team"}]),
        "data_objects":pd.DataFrame([{"data_object_id":"D1","name":"Customer","owner":"Team"}]),
        "process_applications":pd.DataFrame([{"process_id":"P1","application_id":"MISSING"}]),
        "process_data_objects":pd.DataFrame(columns=["process_id","data_object_id"])}

def test_detects_missing_owner_duplicate_and_orphan():
    result = analyze_quality(sample())
    rules = set(result.rule)
    assert {"Missing required value","Duplicate name","Orphaned application reference","Unmapped process"} <= rules

def test_unmapped_process_without_mapping_is_flagged():
    data = sample(); data["process_applications"] = pd.DataFrame(columns=["process_id","application_id"])
    assert ((analyze_quality(data).rule == "Unmapped process") & (analyze_quality(data).entity_id == "P1")).any()

def test_detects_duplicate_identifiers_and_orphaned_system_of_record():
    data = sample()
    data["applications"].loc[1, "application_id"] = "A1"
    data["data_objects"].loc[0, "system_of_record"] = "MISSING"
    result = analyze_quality(data)
    assert "Duplicate identifier" in set(result.rule)
    assert "Orphaned system of record" in set(result.rule)

def test_valid_relationships_do_not_flag_unmapped_process():
    data = sample()
    data["process_applications"] = pd.DataFrame([{"process_id":"P1", "application_id":"A1"}])
    assert "Unmapped process" not in set(analyze_quality(data).rule)

def test_blank_mapping_references_are_reported_without_nan_text():
    data = sample()
    data["process_applications"] = pd.DataFrame([{"process_id":"P1", "application_id":None}])
    result = analyze_quality(data)
    missing = result[result.rule == "Missing relationship reference"]
    assert len(missing) == 1
    assert "nan" not in " ".join(missing.message).lower()

def test_validate_tables_and_excel_export():
    data = sample(); assert validate_tables(data) == []
    assert excel_report(data, analyze_quality(data))[:2] == b"PK"
    del data["applications"]
    assert "Missing table: applications" in validate_tables(data)
