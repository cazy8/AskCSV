# Security Considerations During Development

## Purpose

This document explains the security risks considered while designing the AI CSV / Excel Explorer. It is intended as a concise record of the engineering decisions behind the application.

## 1. Protecting API Credentials

The OpenAI API key was treated as a secret from the beginning. It is loaded only from Streamlit secrets or the `OPENAI_API_KEY` environment variable, never from source code. The repository ignores `.streamlit/secrets.toml`, `.env` files, logs, and virtual environments so credentials cannot be committed accidentally.

Before pushing to GitHub, the key should be checked with `git status` and rotated immediately if it has appeared in a screenshot, terminal capture, chat, or commit history.

## 2. Treating Uploads As Untrusted

Uploaded CSV and Excel files can be malformed, too large, or designed to consume memory. The application therefore limits file size to 20 MB, dataframe rows to 5,000, columns to 200, and Excel sheets to 10.

XLSX files are ZIP archives, so the application checks archive entry count, total uncompressed size, and compression ratio before parsing. This reduces the risk of compressed archive bombs. Uploaded bytes remain in the active session and are not written to disk by application code.

## 3. Limiting Data Sent To The AI Service

The full dataframe is not placed in the model prompt. The application sends only the selected sheet name, shape, columns, data types, and a capped five-row sample. Cell values and the final schema prompt are truncated to control both privacy exposure and token cost.

Users should not upload confidential, personal, regulated, or sensitive business data unless the organization has approved the data flow to the AI provider.

## 4. Defending Against Prompt Injection

Spreadsheet values and user questions are untrusted input. A cell could contain text that attempts to change the model's behavior. The prompt explicitly identifies spreadsheet content as data rather than instructions. The user question is limited to 1,000 characters, and model output is treated as untrusted until it passes validation.

## 5. Controlling Model-Generated Code

The main application risk is model-generated code. The design does not allow model text to run directly with normal Python privileges.

Before execution, generated code is parsed as an abstract syntax tree (AST). The validator blocks imports, loops, arbitrary builtins, dynamic evaluation, file operations, network-related pandas I/O, output methods, dunder attributes, and code that does not assign a final value to `result`.

The restricted runtime exposes only the selected dataframe, a narrow set of basic helpers, restricted pandas operations, and math. Generated code is also capped by length and AST complexity. This allows common dataframe operations such as filtering, grouping, counting, and chart construction while reducing the available attack surface.

Generated code may create local variables but cannot assign into dataframe columns or use pandas `inplace` operations, so an analysis request cannot silently alter the uploaded dataframe for the rest of the session.

## 6. Keeping Internal Details Out Of The UI

The model may return internal fields such as `answer_type` and `code`. These are parsed internally and are never rendered as part of a normal scalar response. For example, users see `577`, not a JSON object or generated Python code.

Unsafe optional code is rejected. Safe scalar results can replace the model's proposed text with a value calculated from the selected dataframe.

## 7. Preventing Abuse And Excessive Cost

The application rejects empty or oversized prompts, caps OpenAI output tokens, applies a request timeout and retry limit, and allows only ten model requests per browser session per minute. These limits help reduce accidental excessive usage and basic abuse in a demo deployment.

## 8. Safe Errors And Operational Monitoring

OpenAI authentication, connection, and provider errors are converted into user-safe messages. The app avoids displaying Python tracebacks, API headers, secrets, or raw rejected code to users.

GitHub Actions compiles the app, runs tests, runs Bandit static analysis, and checks dependencies with `pip-audit`. Dependabot is configured to monitor dependency and GitHub Action updates.

## 9. Production Deployment Boundary

AST validation is a strong application-level control, but it is not a replacement for operating-system isolation. For a public multi-user deployment, dataframe analysis should run in a short-lived isolated worker with CPU, memory, timeout, filesystem, and network-egress restrictions. Authentication, HTTPS, centralized rate limiting, managed secrets, and redacted centralized logging should also be added.

## Summary

The app was built with a defense-in-depth approach: protect secrets, validate uploads, minimize shared data, treat model output as untrusted, restrict analysis execution, limit requests, avoid exposing internals, and continuously check code and dependencies. The detailed controls and audit results are documented in `SECURITY.md`.
