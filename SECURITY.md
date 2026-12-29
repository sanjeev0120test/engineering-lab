# Security

Report a vulnerability through GitHub private vulnerability reporting on this repository:

https://github.com/sanjeev0120test/engineering-lab/security/advisories/new

Do not open a public issue for secrets, credential leaks, or exploitable defects.

## Controls

- Gitleaks scans pull requests and `main`.
- CI validates repository structure, scripts, and the sample IAM policy.
- Pull requests merge only after checks succeed.
- Dependabot security fixes merge only after checks succeed. Non-security major updates stay open.
- Local virtualenvs, `.env`, Terraform state, and cloud credentials are gitignored.

## Sample IAM policy

[`iam/aws-mcp-preview-policy.json`](iam/aws-mcp-preview-policy.json) is a lab sample. Scope `Resource` and actions before using a policy in a real AWS account.
