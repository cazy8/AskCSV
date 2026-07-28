# Implementation Notes

## Product Decisions

- Streamlit keeps the interview project small and allows a complete upload, preview, question, history, feedback, and chart workflow without a separate frontend and backend.
- CSV and Excel files are loaded into session memory so users can select a sheet and inspect a user-controlled number of rows.
- OpenAI receives a compact schema and sample rather than the complete dataframe. For questions that depend on the full dataset, the app requests restricted analysis code and runs it locally against the selected dataframe.
- The UI shows only the final answer for scalar questions. Internal fields such as analysis type and code are used only to render a table or chart when appropriate.
- Prompt history and feedback are intentionally session-only for this challenge. No user data or prompts are persisted by application code.

## Security Decisions

- Credentials are external configuration, not source code. The correct Streamlit secret format is a top-level `OPENAI_API_KEY` entry.
- Upload limits and XLSX archive inspection prevent common oversized-file and decompression attacks.
- The generated-code validator permits common dataframe calculations while blocking imports, loops, file I/O, code evaluation, and output methods that could write data.
- Analysis results must be assigned to `result`, allowing the application to render the calculation without relying on `print` output.
- Model requests have token, timeout, and retry limits. Browser sessions have an in-memory request limit.
- CI runs tests and a dependency-vulnerability audit, and Dependabot monitors updates.

## Production Boundary

This repository is GitHub and deployment ready for the coding challenge. For a public service, execute analysis in a locked-down worker container and add authentication, centralized rate limits, HTTPS, logging with redaction, and data-governance approval. The full checklist is in [SECURITY.md](SECURITY.md).
