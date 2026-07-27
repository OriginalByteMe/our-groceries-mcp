# Security Policy

## Critical deployment requirement

This server stores access to an OurGroceries account and its Streamable HTTP transport has **no built-in application authentication**. Never expose `/mcp` directly to the internet: any caller that can reach it can read and change the configured grocery account.

Run HTTP only on localhost, or put it behind an authenticated, trusted tunnel or reverse proxy that verifies every caller before forwarding to the server. Network reachability alone is not an acceptable access-control boundary. Stdio is the safest default because the MCP client starts the server locally.

Do not commit `.env`, client configuration containing credentials, logs with sensitive data, or grocery-list contents.

## Supported versions

Security fixes are applied to the latest `0.1.x` release line.

## Reporting a vulnerability

Please report vulnerabilities privately through [GitHub Security Advisories](https://github.com/OriginalByteMe/our-groceries-mcp/security/advisories/new). Do not include account credentials, access tokens, or personal grocery data in the report. Include a minimal reproduction, affected version, impact, and any safe mitigation you found.
