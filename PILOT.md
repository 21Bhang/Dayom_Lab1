# Dayom Lab · Fluent-speaker pilot 1.0.0-rc.1

Use the private pilot ZIP with both weights included. For GitHub source,
copy the two matching private checkpoints to runs/v4/best.pt and
runs/v5/best.pt first. Use one trusted laptop with Python 3.12.

    python -m pip install -r requirements-gpt.txt
    python studio_server.py

Open [the guided visit](http://127.0.0.1:8765/pilot) or select Fluent-speaker
pilot from Nuer Chat. Stop the server with Ctrl+C. See the
[container instructions](pilot/CONTAINER.md) for a Docker installation.

## Plan the visit

- Read the [facilitator run sheet](pilot/GUIDE.md) before enrollment.
- Share the [participant card](pilot/GUIDE.md#speaker-card) with each reader.
- Use P01 through P05 once each. Code entry resumes the first unrecorded
  task. One station supports one active visit at a time.
- Use [the analysis plan](pilot/GUIDE.md#pilot-analysis-plan) after collection.

## On the operator's computer

The pilot writes only to runs/pilot/pilot.sqlite3. This is separate from
ordinary chat ratings. To see counts and scores without exporting text run

    python pilot_admin.py report

Each attempted task is either rated or skipped. The report lists task IDs
with fewer than three ratings in `under_reviewed_tasks`. Check this list
even when visits are complete, since a completed visit can include skips.

For authorized private analysis only, use a fresh filename for the raw
export. It includes the model mapping. Keep it away from reviewers.

    python pilot_admin.py export runs/pilot/private.jsonl

For a requested withdrawal stop the server and replace P03 with the
actual code. If the database is missing, check the station and path before
retrying. A missing database cannot confirm a withdrawal. A successful
withdrawal permanently removes that code's rows. Remove any prior
exports separately. Saved reviews do not grant training permission.

    python pilot_admin.py withdraw P03 --confirm DELETE

## Rehearsal for developers

From the repository root run python -m unittest discover -s tests.
For a disposable full visit with both private models, install Playwright
and its Chromium browser, then run python -m checks.pilot_browser.
Set CHROME_BIN if using a system Chromium executable. Test ratings are
written only to a temporary database. Do not rehearse using real seat codes
in the production database.

## Find the operator materials

Start with the [facilitator run sheet](pilot/GUIDE.md). For a packaged station, use the [container instructions](pilot/CONTAINER.md). Check the [release description](pilot/RELEASE.md) before comparing results across versions.
