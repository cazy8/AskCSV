# AI CSV / Excel Explorer

A Streamlit application for uploading CSV or Excel files, previewing selected sheets, asking data questions, generating charts, and keeping in-session prompt history and feedback.

The app is designed for the FullStack Challenge. It supports the Titanic dataset and enforces a minimum CSV size of 250 rows.

## Quick Startup

If the virtual environment and `.streamlit/secrets.toml` are already set up, start the project with:

```powershell
cd path\to\ai-csv-explorer
.\.venv\Scripts\streamlit.exe run app.py
```

Then open `http://localhost:8501` in a browser.

If port `8501` is already in use:

```powershell
.\.venv\Scripts\streamlit.exe run app.py --server.port 8510
```

## Screenshots

### Empty Upload State

![Empty upload state showing the file uploader and app overview](docs/screenshots/empty-state.png)

### Data Preview

![Titanic CSV loaded with top rows displayed in the data explorer](docs/screenshots/data-preview.png)

### Question Answering

![Question answering view showing a natural-language question and concise answer](docs/screenshots/question-answer.png)

Expected screenshot files:

- `docs/screenshots/empty-state.png`
- `docs/screenshots/data-preview.png`
- `docs/screenshots/question-answer.png`

## Project Architecture

```mermaid
flowchart LR
    user[User Browser] --> ui[Streamlit UI - app.py]
    ui --> loader[Upload Validation - core/data_loader.py]
    loader --> session[Session DataFrames]
    ui --> history[Prompt History + Feedback - core/history_store.py]
    ui --> agent[AI Analyst - core/agent.py]
    agent --> prompt[Schema + 5-row Sample]
    prompt --> openai[OpenAI Responses API]
    openai --> parsed[Parsed JSON Result]
    parsed --> sandbox[AST Sandbox - core/sandbox.py]
    sandbox --> session
    sandbox --> output[Answer, Table, or Chart]
    output --> ui
```

```mermaid
flowchart TD
    upload[Uploaded CSV/XLS/XLSX] --> checks{Validation Checks}
    checks --> size[File size, rows, columns, sheets]
    checks --> zip[XLSX zip bomb checks]
    size --> memory[In-session dataframe]
    zip --> memory
    memory --> sample[Only schema + capped sample sent to OpenAI]
    sample --> model[Model suggests answer/code]
    model --> gate{Safety Gate}
    gate -->|Safe code| execute[Restricted execution namespace]
    gate -->|Unsafe code| reject[User-safe error or fallback answer]
    execute --> result[Final UI result only]
    reject --> result
```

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

Create `.streamlit/secrets.toml` locally from the tracked example template. The real secrets file is ignored by Git.

```powershell
Copy-Item .streamlit/secrets.toml.example .streamlit/secrets.toml
```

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

For this prepared local folder, use:

```powershell
git commit -m "Prepare secure AI CSV Explorer"
git remote add origin https://github.com/YOUR-USERNAME/ai-csv-explorer.git
git push -u origin main
```

If starting from a fresh folder that has not been initialized as a Git repository yet, run this first:

```powershell
git init
git branch -M main
git add .
```

Before committing, confirm that no secret is tracked:

```powershell
git status
git check-ignore .streamlit/secrets.toml
```

`.streamlit/secrets.toml`, `.env`, virtual environments, Python caches, logs, and process IDs are ignored by `.gitignore`.

Include in GitHub:

- Application source: `app.py` and `core/`.
- Tests and quality config: `tests/`, `pytest.ini`, and `bandit.yaml`.
- Dependency and runtime files: `requirements.txt`, `requirements-dev.txt`, and `runtime.txt`.
- Deployment files: `Dockerfile`, `.dockerignore`, `.github/`, and `.streamlit/config.toml`.
- Safe setup examples: `.env.example` and `.streamlit/secrets.toml.example`.
- Documentation: `README.md` and `SECURITY.md`.
- Public screenshots: `docs/screenshots/*.png`, after checking that they do not show secrets, private data, or local tokens.

Do not include in GitHub:

- Real credentials: `.streamlit/secrets.toml`, `.env`, or any copied API key.
- Local runtime files: `.venv/`, caches, logs, PID files, and test caches.
- Private notes and reference Markdown: `PROJECT_CONTEXT.md`, `ai_csv_explorer_plan (1).md`, `SECURITY_CONSIDERATIONS.md`, and `THOUGHT_PROCESS_AND_SECURITY.md`.
- Uploaded user datasets unless they are intentionally public, anonymized, and allowed for submission.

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

Read [SECURITY.md](SECURITY.md) for the threat model, implemented controls, residual risks, incident response guidance, and public-deployment requirements.
