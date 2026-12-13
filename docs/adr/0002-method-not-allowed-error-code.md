# ADR 0002: Add a METHOD_NOT_ALLOWED error code

- **Status:** Accepted
- **Date:** 2026-12-13
- **Deciders:** Prathamesh (tech lead), Claude Code
- **Jira:** CM-13

## Context
SPEC §7.1 defines a closed list of error codes for the error envelope. When S1-05 built the exception handler, there
was no code for HTTP 405 (wrong method, e.g. `DELETE` on a read-only endpoint), so 405 responses were rendered as
`VALIDATION_ERROR` while keeping status 405. That is misleading: the request body was not invalid, the *method* was.
A frontend switching on `code` would show "please fix the highlighted fields" for a problem that has no fields.

## Decision
Add `METHOD_NOT_ALLOWED` (405) to the SPEC §7.1 error-code list and map DRF's `MethodNotAllowed` to it. The response
keeps DRF's `Allow` header, which lists the methods the endpoint accepts. 406 (Not Acceptable) and 415 (Unsupported
Media Type) are unchanged and still use `VALIDATION_ERROR` with their own status.

## Options considered
| Option | Pros | Cons |
|---|---|---|
| A. Add `METHOD_NOT_ALLOWED` (chosen) | Code matches the HTTP status and meaning; frontend and logs can tell a client bug (wrong method) from bad input | One more code in the contract; SPEC change |
| B. Keep `VALIDATION_ERROR` for 405 | No SPEC change | Misleading code; frontend must also inspect the status to know what happened |
| C. Add codes for 405, 406 and 415 | Complete one-to-one mapping | 406/415 cannot happen with our JSON-only API in normal use; abstractions "for later" |

## Consequences
- SPEC §7.1 lists 15 codes. `ErrorCode` in `backend/common/errors.py` must stay in sync with it.
- The generated TypeScript client (S1-08) will include the new code once the error code enum is exposed.
- If 406/415 ever matter (e.g. file uploads in Sprint 4), a new ADR decides whether they get codes.

## How to explain this in an interview
Our API errors carry a machine-readable code from a fixed list, so the frontend can react without parsing text. We
found that a wrong HTTP method was being reported as a validation error, which would have shown users the wrong
message, so we added a dedicated code through an ADR. Changing the API contract is a recorded decision, not a
silent code change.
