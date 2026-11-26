"""Optional Claude-powered correction suggestions. Suggestions never modify source data."""
from __future__ import annotations
import json
import os
import pandas as pd

def suggest_corrections(issues: pd.DataFrame, tables: dict[str, pd.DataFrame], api_key: str | None = None) -> list[dict]:
    key = api_key or os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise ValueError("Set ANTHROPIC_API_KEY in the environment or provide it in Streamlit settings.")
    if issues.empty:
        return []
    try:
        from anthropic import Anthropic
    except ImportError as exc:
        raise RuntimeError("Install the optional Anthropic SDK with pip install anthropic.") from exc
    context = {name: df.head(100).fillna("").to_dict(orient="records") for name, df in tables.items()}
    payload = {"issues": issues.head(100).fillna("").to_dict(orient="records"), "architecture_records": context}
    prompt = ("Suggest conservative corrections for these enterprise architecture data quality issues. "
        "Never invent owners or identifiers. If evidence is insufficient, return an empty suggested_value and explain. "
        "Return only a JSON array with objects containing entity_id, field, suggested_value, rationale. "
        "These are suggestions for human review and must not be treated as approved changes.\n" + json.dumps(payload, ensure_ascii=False))
    client = Anthropic(api_key=key)
    response = client.messages.create(model=os.getenv("ANTHROPIC_MODEL", "claude-haiku-4-5-20251001"), max_tokens=1800,
        messages=[{"role": "user", "content": prompt}])
    raw = "".join(block.text for block in response.content if getattr(block, "type", None) == "text").strip()
    if raw.startswith("```json"):
        raw = raw[7:]
    if raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    parsed = json.loads(raw.strip())
    if not isinstance(parsed, list):
        raise ValueError("Claude returned an unexpected response. Please retry.")
    return parsed
