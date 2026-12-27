# Dayom Nuer Chat

A local frontend and HTTP backend for the existing Nuer GPT v4 and v5
checkpoints. This release integrates the models without changing weights.
## Installation

Use the complete private archive. Extract the entire ZIP. For a source
checkout also supply runs/v4/best.pt and runs/v5/best.pt from the original
private releases. Never commit the weights.
Use Python 3.12. In the extracted folder run

    python -m pip install -r requirements-gpt.txt
    python -m nuer_app.main

Open http://127.0.0.1:8787 in your browser. Keep the terminal open.
On Windows, py can replace python. Stop the process with Ctrl+C.
After installation, both models run offline on CPU. Startup verifies
the weights and tokenizer. To use another port, add --port 8790 and
open the printed URL.
## Choosing a model

Start with v4 as the baseline. V5 is an alternate dialogue experiment.
Switching creates a separate chat. Both small models can misunderstand
Nuer, repeat stock phrases or invent details. Speaker validation is pending.
Type or use the Nuer letter keys. The dotted circle inserts a combining
underline after the previous character. Enter sends, Shift+Enter adds a line.
Edit last prompt removes its answer and restores the text for revision.
Settings controls temperature and the output budget. Zero temperature
is greedy. A short context may cause old exchanges to be dropped.
The reply shows omissions. Stop cancels the browser request. A running
CPU operation may continue until its bounded token budget ends.
Chats live in this tab until reload. Export only if you want a local copy.
Anyone with access to the file can read it. The separate pilot station
uses its own database. This app never writes to that database.
Do not expose this unauthenticated server to a network.
## Developer checks

See [API and troubleshooting](nuer_app/API.md). From a source checkout
run python -m unittest discover -s tests and node --test checks/*.test.mjs
with Node 24. For browser checks install Playwright and Chromium and run
python -m checks.app_browser. To rebuild the private ZIP with both
verified checkpoints run python -m checks.package_app.

## Check the local chat installation

Open [the model catalog](http://127.0.0.1:8787/api/v1/models) after starting the default server. Confirm both v4 and v5 appear. Send `Malɛ!` to each model in a separate chat. A reply confirms connectivity. Ask a fluent reader to assess the wording.
