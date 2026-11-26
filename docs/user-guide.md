# User guide

## Start the app

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Sample data loads automatically. Replace any table using a CSV uploader in the sidebar. Preserve the required columns shown in the data dictionary. Findings are calculated locally with pandas.

## Export

Choose **Download Excel report** on Overview. The workbook includes source tables, a quality issue register and a severity/rule summary.

## Claude suggestions

Set `ANTHROPIC_API_KEY` in the environment or enter it in the sidebar. When requested, issue details and up to 100 records per table are sent to Anthropic. Confirm that sharing this architecture data is allowed by your organization. Generate advisory fixes and review each row. Approve only acceptable suggestions and download the separate proposal CSV. Source records are never edited. API calls may incur charges.

## Rules

- Missing required identifiers, names and owners.
- Duplicate identifiers and names within an entity type (case and surrounding whitespace ignored for names).
- Mapping references to missing applications, processes or data objects.
- Data-object system-of-record references to missing applications.
- Business processes without any application or data-object mapping.

These checks support initial curation and do not replace architecture-owner review.
