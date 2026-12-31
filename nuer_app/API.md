# Nuer Chat API

Base URL http://127.0.0.1:8787/api/v1. Use on one trusted workstation.
Browser calls must be same-origin. Use the built-in web server.
## Readiness

GET /health reports ready and name. The server binds after both
checkpoints load. A connection failure may mean startup is incomplete.
GET /models lists model IDs, token context sizes, parameter counts and
experimental flags. The supported identifiers are v4 and v5.
## Generate a reply

POST /chat accepts UTF-8 JSON. Example using the Python standard library

    import json
    from urllib.request import Request, urlopen

    body = {"model": "v5", "messages": [{"role": "user", "content": "Malɛ!"}]}
    req = Request("http://127.0.0.1:8787/api/v1/chat",
                  data=json.dumps(body).encode(), headers={"Content-Type":"application/json"})
    with urlopen(req, timeout=60) as response:
        result = json.load(response)
    print(result["message"]["content"])

Use unique keys in every JSON object. Duplicate keys, NaN and Infinity return HTTP 400.

The endpoint is stateless. Start with user and alternate assistant and
user. Append the returned message and the next user message when continuing.
Use only role and content for each item. No server-side conversation ID
or persistent history is required.
Use 1 to 31 messages ending in user. Each trimmed NFC turn permits
1 to 1200 characters. The complete request body is limited to 65536 bytes.
Oldest pairs are removed when the available prompt budget is exceeded.
Optional fields are model (default v4), temperature (0 to 1, default 0)
and max_tokens (integer 1 to 96, default 48). Unknown fields are rejected.
The response contains model, message, finish_reason and usage. A stop
indicates the model ended its reply. A length result means the token cap
was reached. Usage includes prompt_tokens, completion_tokens, total_tokens
and omitted_messages. End markers count toward completion tokens.
Errors carry an error string. For 400 check message order and length or
reduce max_tokens. For 403 use the printed loopback address. For 404
check the route. For 415 send application/json. For 500 restart the
local process and check both weight files.

## Stop waiting for a reply

In the browser, press Escape or activate Stop while a reply is pending.
The draft stays in the composer and the canceled answer stays out of the
transcript. Canceling the HTTP request can leave the local model finishing
the current generation, so a retry may briefly wait for it.

## Startup troubleshooting

Use the extracted folder containing nuer_app and the root Python modules.
If verification fails, restore the matching original model and tokenizer
files. Do not disable verification. If a port is occupied, pass --port
with another available local port. Avoid sending prompts to remote APIs.

## Check readiness from a terminal

Run `curl http://127.0.0.1:8787/api/v1/health` on the machine running the default server. Check that `ready` is true, then request [the catalog](http://127.0.0.1:8787/api/v1/models) before choosing a model. A successful health check alone does not exercise generation.
