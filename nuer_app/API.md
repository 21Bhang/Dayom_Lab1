# Nuer Chat API

Base URL http://127.0.0.1:8787/api/v1. Use on one trusted workstation.
Browser calls must be same-origin. Use the built-in web server.
## Readiness

GET /health reports ready and name. The server binds after both
checkpoints load. A connection failure may mean startup is incomplete.
GET /models lists model IDs, token context sizes, parameter counts and
experimental flags. The supported identifiers are v4 and v5.
