# AI CSV / Excel Explorer

A Streamlit application for uploading CSV or Excel files, previewing selected sheets, asking data questions, generating charts, and keeping in-session prompt history and feedback.

The app is designed for the FullStack Challenge. It supports the Titanic dataset and enforces a minimum CSV size of 250 rows.

## Features

- Upload one or more `.csv`, `.xls`, or `.xlsx` files.
- Select a file or Excel sheet and preview a user-chosen number of rows.
- Ask questions about the selected dataframe.
- Receive only the final answer in the UI, such as `577`; model metadata and generated code are never shown to the user.
- Render tables and charts when requested.
- Reuse in-session prompt history and leave useful/not-useful feedback.
- Limit uploads, dataframe size, prompt size, model output size, and per-session request frequency.

## How It Works

1. The browser uploads a file to the active Streamlit session.
2. The loader validates its type, compressed XLSX contents, size, sheet count, row count, and column count.
3. The selected dataframe stays in memory for the session; raw uploads are not written to disk by the app.
4. The app sends only schema information and a capped five-row sample to OpenAI.
5. For data-dependent questions, the model returns internal analysis instructions. The app validates those instructions and calculates against the full in-memory dataframe.
6. The UI displays only the final scalar answer, table, or chart.

## Local Setup

Use Python 3.12 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Create `.streamlit/secrets.toml` locally. This file is ignored by Git.

```toml
OPENAI_API_KEY = "your-openai-api-key"
OPENAI_MODEL = "gpt-4o-mini"
```

An environment variable is also supported for container or CI deployments:

```powershell
$env:OPENAI_API_KEY = "your-openai-api-key"
$env:OPENAI_MODEL = "gpt-4o-mini"
```

Start the app:

```powershell
.\.venv\Scripts\streamlit run app.py
```

Open `http://localhost:8501` in a browser.

## Testing And Security Checks

```powershell
python -m compileall -q app.py core
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m bandit -q -c bandit.yaml -r app.py core
python -m pip_audit -r requirements.txt
```

GitHub Actions runs these checks for pull requests and pushes to `main`.

## GitHub Deployment Preparation

The repository is ready to push, but GitHub authentication and creating the remote repository must be done from your own GitHub account.

```powershell
git init
git add .
git commit -m "Prepare secure AI CSV Explorer"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/ai-csv-explorer.git
git push -u origin main
```

Before committing, confirm that no secret is staged:

```powershell
git status
git check-ignore .streamlit/secrets.toml
```

`.streamlit/secrets.toml`, `.env`, virtual environments, Python caches, logs, and process IDs are ignored by `.gitignore`.

## Streamlit Community Cloud

1. Push the repository to GitHub.
2. Create a Streamlit Community Cloud app from `main` using `app.py` as the entry point.
3. In the app settings, add `OPENAI_API_KEY` and optionally `OPENAI_MODEL` to the Secrets section.
4. Do not add a real secret to the repository, README, issue tracker, or screenshots.

## Docker Deployment

Build the included non-root container image:

```powershell
docker build -t ai-csv-explorer .
docker run --rm -p 8501:8501 -e OPENAI_API_KEY="your-openai-api-key" ai-csv-explorer
```

For a public deployment, provide authentication, HTTPS termination, a reverse-proxy request limit, centralized rate limiting, and an isolated worker for analysis execution. See [SECURITY.md](SECURITY.md) for the threat model and production checklist.

## Operational Limits

| Control | Limit |
| --- | --- |
| Upload size | 20 MB per file |
| CSV rows | 250 minimum, 5,000 maximum |
| Excel sheets | 10 maximum |
| Rows per sheet | 5,000 maximum |
| Columns per sheet | 200 maximum |
| Prompt length | 1,000 characters |
| Model output | 700 tokens |
| Model requests | 10 per browser session per minute |

## Privacy

The full uploaded dataframe remains in the Streamlit session. To decide how to answer, the app sends the selected sheet name, shape, columns, dtypes, and a capped five-row sample to OpenAI. Do not upload regulated, confidential, or personal data unless this data flow has been approved for your environment.

## Security

Read [SECURITY_CONSIDERATIONS.md](SECURITY_CONSIDERATIONS.md) for the security decisions made during development. [SECURITY.md](SECURITY.md) contains the detailed audit, residual risks, incident response guidance, and public-deployment requirements. [THOUGHT_PROCESS_AND_SECURITY.md](THOUGHT_PROCESS_AND_SECURITY.md) summarizes the implementation choices for the interview.
