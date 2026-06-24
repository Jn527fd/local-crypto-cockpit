# Security Policy

Local Crypto Cockpit is designed as a local-first educational dashboard. It does not require exchange credentials, does not custody funds, and should not store secrets in the repository.

## Supported Versions

Security fixes are currently handled on the main branch.

## Reporting A Vulnerability

If you find a vulnerability, please avoid opening a public issue with exploit details. Instead, contact the maintainer privately through GitHub once the repository is published.

When reporting, include:

- A short description of the issue.
- Steps to reproduce.
- Impact and affected routes or files.
- Whether the issue requires local access, network access, or a malicious website.

## Security Expectations

- Do not commit API keys, tokens, local `.env` files, SQLite databases, or model artifacts.
- Keep external data providers optional and configured through environment variables.
- Treat model predictions, market briefings, and backtests as educational output, not financial advice.
- Use Docker Compose for a repeatable local runtime when possible.

## Current Scope

The current app is intended for local use on trusted machines and local networks. Future hosted or cloud-sync modes should add authentication, CSRF protection, stronger session handling, security headers, and deployment-specific secret management before public internet exposure.
