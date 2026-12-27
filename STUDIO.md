# Dayom Lab · Nuer Chat

Use one trusted computer and one browser tab per review station. The private
studio ZIP already contains both checkpoints and the tokenizer. Extract the
whole archive. For a Git checkout, copy only runs/v4/best.pt and runs/v5/best.pt
from the matching private releases. Checkpoint and tokenizer digests are
verified on startup.

## Start

In this folder with Python 3.11 or 3.12 run

    python -m pip install -r requirements-gpt.txt
    python studio_server.py

Open http://127.0.0.1:8765 on that computer. Keep the terminal open.
On Windows use py in place of python if needed. After installation, inference
works offline on CPU. Stop with Ctrl+C. The server binds only to loopback.
Do not publish it or expose it through a tunnel. There is no user login.

## Fluent-speaker session

1. Use Blind comparison first. New chat independently assigns v4 and v5
   to A/B. The order stays fixed for follow-ups. Each model sees only its
   own answers. Changing the mode opens a new chat. Named modes are for
   exploratory testing. They can affect subsequent blind judgments.
2. Enter your own Nuer prompt, without real personal details. Starter
   cards are examples awaiting language review. The dotted-circle key adds
   a combining underline to the preceding letter. Enter sends and Shift+Enter
   adds a line. Use a new chat if the context fills.
3. Choose Rate replies. Score meaning, grammar, spelling and naturalness
   separately. Use 1 for unusable, 2 for major issues, 3 for understandable
   with corrections, 4 for minor issues and 5 for excellent. Choose neither
   when both fail. Use notes for wrong assumptions or dialect differences.
   If a prompt is invalid, skip it. You can supply an improved Nuer reply.
4. Only consent and save if comfortable keeping all turns through the rated
   reply, both model histories, corrections and scores on this computer.
   No name is requested. This consent is for evaluation only. Training
   reuse requires separate permission. One submission is allowed per turn.
5. Clear session before the next reader. This clears the server's in-memory
   turns and the current tab. Close other tabs separately. Refresh loses the
   sidebar. The server retains up to 256 turn records until cleared or stopped.

## Private export

Saved feedback survives closing the app in runs/studio/reviews.sqlite3.
Run the following from the same folder and choose a fresh output filename.

    python studio_feedback.py runs/studio/reviews.jsonl

Each UTF-8 line contains one review with a UTC timestamp. Positions in order,
ratings, histories and outputs correspond to A then B in blind mode. Use
order to decode the choice after ratings are complete. Count ties and neither
separately. Multiple turns from one session are correlated. Avoid treating
them as independent speaker votes. No actual speaker ratings ship with the app.

The database and exports are unencrypted. Restrict device access. Keep them
under ignored runs/ and outside shared drives. To erase all submitted feedback,
stop the server and remove the database, its sidecars and any exported copies.
Clearing chat alone keeps submitted reviews. The local UI has no export route.

## Choose a review workflow

Use [local chat](NUER_CHAT.md) for informal exploration. For a scheduled blind comparison, follow the [pilot setup](PILOT.md) and [facilitator guide](pilot/GUIDE.md) before showing a volunteer any named model responses.
