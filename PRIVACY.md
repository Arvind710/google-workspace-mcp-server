# Privacy policy

**Google Workspace MCP server** · last updated 2026-12-13

This server is a personal tool. Its only Google user is its operator, the owner of this repository. It is not offered as a service to anyone else.

## What it accesses

With the operator's consent, through Google OAuth:

| Scope | Used for |
|---|---|
| `gmail.compose` | Creating draft emails. Sending is disabled in the code. |
| `drive.file` | Inserting text into Google Docs that this app created, on an allowlist. It cannot see any other Docs or Drive files. |

It does not read the inbox, contacts, other Drive files or any other Google data.

## What it stores

Only the OAuth token, kept as an encrypted secret in the operator's own deployment. It keeps no logs of document or email content and has no database.

## Sharing

No data is sold, shared or sent anywhere other than Google's own APIs.

## Contact

Open an issue on this repository, or use **Security → Report a vulnerability** for anything sensitive.
