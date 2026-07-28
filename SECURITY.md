# Security Guide And Audit Record

## Scope

This document records the safeguards implemented for the AI CSV / Excel Explorer and the conditions required before exposing it as a public service. The application is suitable as a GitHub-ready interview project and a controlled internal demo. A public multi-user deployment needs the additional isolation and access controls described below.

## Threat Model

The application accepts three forms of untrusted input:

| Input | Main risk | Implemented control |
| --- | --- | --- |
| CSV and Excel uploads | Resource exhaustion, malformed files, XLSX archive bombs | File-type allowlist, 20 MB file cap, XLSX archive validation, 10-sheet cap, 5,000-row cap, and 200-column cap |
| Questions and spreadsheet cell contents | Prompt injection, excessive prompt cost, malicious instructions embedded in data | 1,000-character question cap, five-row capped sample, explicit model instruction to treat schema and sample as data, and no direct execution of user text |
| Model-generated analysis instructions | File access, network access, code execution, data corruption, denial of service | AST validation, minimal namespace, blocked imports and I/O functions, no loops, dataframe-size limits, code-size and AST-node limits, and a required `result` assignment |

## Implemented Controls

### Secrets And Configuration

- `OPENAI_API_KEY` is loaded from Streamlit secrets or an environment variable.
- `.streamlit/secrets.toml`, `.env` files, virtual environments, logs, and process IDs are ignored by Git.
- `.env.example` contains names only, never a key.
- API errors are converted to safe messages. The app does not display stack traces, request headers, or secret values.
- OpenAI requests use a 20-second timeout, two retries, a 700-token output limit, and `store=False`.

### File Upload Protections

- Only CSV, XLS, and XLSX file extensions are accepted by the UI and loader.
- Every upload is limited to 20 MB.
- CSV files must have at least 250 rows and are read with a 5,001-row ceiling.
- Excel workbooks are limited to 10 sheets; each sheet is read with a 5,001-row ceiling and capped at 200 columns.
- XLSX archives are inspected before parsing. Archives with more than 200 members, more than 100 MB uncompressed content, or a compression ratio over 100:1 are rejected.
- Uploaded bytes are held only in the active Streamlit session and are not saved by application code.

### LLM And Output Protections

- The model receives only the selected sheet name, dataframe shape, column names, data types, and a capped five-row sample. It does not receive the full dataframe through the API prompt.
- Cell values in the sample are truncated to 160 characters and the full schema prompt is capped at 6,000 characters.
- The model is instructed to output only internal structured data. Users see only a scalar answer, a table, or a chart.
- Scalar results are calculated from the full in-memory dataframe when safe generated code is available. For example, the UI shows `577`, not the model's JSON object or its code.
- Plain-text answers are supported when no dataframe calculation is required.

### Analysis Executor Protections

- Imports, loops, function definitions, and arbitrary builtins are not allowed.
- Analysis code must assign a final value to `result`.
- The only available data object is `df`; the namespace contains a small allowlist of basic math helpers plus restricted pandas operations.
- File reads and writes such as `pd.read_csv`, `pd.read_excel`, `to_csv`, `to_sql`, and `savefig` are rejected.
- Dynamic evaluation, `open`, `exec`, `eval`, dunder attributes, pandas I/O internals, and chart saving are rejected.
- Assignments can create only local variables; generated code cannot replace dataframe columns or use pandas `inplace` operations.
- Generated code is limited to 4,000 characters and 300 AST nodes.
- Validation failures return a generic message rather than the rejected code or internal exception details.

### Abuse And Availability Protections

- Empty prompts and prompts over 1,000 characters are rejected.
- A browser session is limited to 10 model requests per minute.
- Clearing the uploader clears the in-memory dataframe selection, preventing stale data from being queried.
- Streamlit upload settings enforce the same 20 MB limit at the server layer.
- The container image runs as a non-root user and excludes secrets and development artifacts through `.dockerignore`.

### Supply Chain Controls

- Runtime and development/security dependencies are separated so deployment images do not include test tooling.
- GitHub Actions compiles the code, runs tests, runs Bandit static analysis, and runs `pip-audit` on every pull request and push to `main`.
- Dependabot is configured to open weekly updates for Python dependencies and GitHub Actions.

## Security Audit Findings And Remediation

| Finding | Risk | Status |
| --- | --- | --- |
| API key configured under an invalid TOML section | App silently used fallback behavior | Fixed: top-level secrets format documented and verified |
| Generated code could call pandas file readers | Local file or network access through analysis code | Fixed: pandas I/O and output methods are blocked |
| Executor lost values assigned to `result` | Calculations did not return correct results | Fixed: execution uses one restricted namespace for globals and locals |
| AST allowlist blocked ordinary dataframe filters | Valid analyses such as `df[df['Age'] > 30]` failed | Fixed: required comparison and boolean operators are allowed |
| Raw model JSON/code could reach the visible answer | Confusing UI and possible code disclosure | Fixed: structured response parsing and answer-only rendering |
| Numeric code could be treated as a chart | Rendering error | Fixed: scalar results become text answers; only requested chart results are rendered |
| XLSX limits were applied only after parsing | Resource exhaustion exposure | Fixed: XLSX archive and row-limit checks occur before or during parsing |
| Uploader clearing retained old dataframe state | Stale data could be queried | Fixed: state resets when uploader is empty |
| No automated dependency audit | Known vulnerable dependencies could be missed | Fixed: CI runs `pip-audit` and Dependabot is enabled |

## Residual Risks And Public Deployment Requirements

AST validation reduces risk but is not a complete operating-system security boundary. Do not expose this same-process executor directly to untrusted internet users without the following controls:

1. Run dataframe analysis in a separate short-lived container or worker process with no filesystem secrets, read-only filesystem, strict CPU/memory/time limits, and restricted egress.
2. Place the app behind HTTPS, authenticated access, a reverse proxy, request-size limits, and a web application firewall appropriate to the environment.
3. Replace the per-session limiter with centralized rate limiting keyed by authenticated user and IP address.
4. Use managed secrets, rotate keys, and restrict the OpenAI project key to a dedicated project with usage budgets and alerts.
5. Add centralized structured logging with secret redaction and alerting. Do not log raw uploads, prompts, or API keys by default.
6. Review OpenAI data handling and obtain approval before users upload personal, confidential, or regulated data.
7. Pin and regularly update dependencies after reviewing CI audit results.

## Incident Response

If a key is exposed in GitHub, a screenshot, logs, or a terminal transcript:

1. Revoke the key immediately in the OpenAI project settings.
2. Create a replacement key and update the deployment secret store.
3. Remove the secret from the repository history; deleting the current file alone is not sufficient.
4. Review OpenAI usage and project audit information for unexpected requests.
5. Add a post-incident test or CI check that would have detected the exposure.

## Verification Checklist

Before each deployment, run:

```powershell
git status
git check-ignore .streamlit/secrets.toml
python -m compileall -q app.py core
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m bandit -q -c bandit.yaml -r app.py core
python -m pip_audit -r requirements.txt
```

Confirm that the deployment platform receives `OPENAI_API_KEY` through its secret manager and that no secret-bearing file is included in the image or Git history.
