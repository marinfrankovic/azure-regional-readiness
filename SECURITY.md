# Security Policy

## Supported Versions

Security fixes are applied to the latest version on the `main` branch.

## Reporting A Vulnerability

Do not open a public issue for a suspected vulnerability or include credentials, Azure resource identifiers, assessment exports, or customer data in a report.

Use GitHub's private vulnerability reporting feature for this repository. Include a clear description, steps to reproduce, affected files or components, and potential impact. The maintainers will acknowledge the report and coordinate remediation privately.

## Deployment Guidance

Each deployment must set its own `APP_USERNAME`, `APP_PASSWORD`, and `SESSION_SECRET`. Store them only in the Azure Developer CLI environment and Azure Container Apps secrets. Do not reuse passwords or session secrets across deployments.