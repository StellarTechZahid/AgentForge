# Security Policy

## Reporting a vulnerability

Please do not disclose security vulnerabilities in public issues. Contact the repository owner privately through the contact method listed on your GitHub profile and include reproduction steps, impact, and any relevant logs with secrets removed.

## Safe use

- Never commit `.env`, API keys, tokens, credentials, or private research data.
- Treat retrieved web content as untrusted input; prompt-injection defenses are not a security boundary.
- Run AgentForge on trusted machines and keep dependencies updated.
- The included web extraction server is a development feature. Before exposing it to untrusted users, add DNS pinning, comprehensive SSRF controls, authentication, rate limits, and outbound network restrictions.
- Approval records are audit/workflow metadata only. They do not authorize or execute arbitrary actions.
