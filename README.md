# ArchiLens

**Enterprise Architecture Data Quality Analyser** built with Python, pandas, Streamlit, Excel, optional Claude API suggestions, pytest and GitHub Actions.

ArchiLens models applications, business processes and data objects plus their dependencies. It finds missing owners and required values, duplicate identifiers and names, orphan references and unmapped processes. Findings export to Excel. Optional Claude suggestions require explicit human review and never update source data. When requested, issue details and a limited sample of records are sent to Anthropic; follow your organization’s data-sharing policy.

## Run locally

Requires Python 3.10 or newer.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit. Sample data loads from `data/`; replace tables with CSV uploads.

## Claude (optional)

Set `ANTHROPIC_API_KEY` in the environment or enter it in the sidebar at runtime. ArchiLens does not persist the entered key. An active Anthropic API account is required and charges may apply. Review and approve suggestions before downloading the proposal.

## Tests

```bash
python -m pytest -q
```

GitHub Actions runs this suite on pushes and pull requests. See [the ER diagram](docs/er-diagram.md) and [user guide](docs/user-guide.md).
