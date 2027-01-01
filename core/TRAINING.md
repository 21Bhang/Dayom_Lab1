# Private corpus expansion

The importer stages additional Nuer training data locally. No new source
data, training result or checkpoint accompanies this change. Keep the
original course, validation and disclosed test files unchanged.

## Prepare a reviewed export

Use authorized, de-identified files. Review mixed English instructions,
PII, translation quality and spelling before import. Place inputs under
private-corpus/ in the repository root. Extract trusted archives first.
Use UTF-8 CSV with a Nuer or nus column, nested JSON, JSONL with named
Nuer fields, or one Nuer passage per line in TXT. Pass --column text for
a reviewed monolingual text field. Never select the English field. Mixed
nested JSON can contain objects without matching fields which are skipped.
Check counts against the source inventory before training.

    python -m core.prepare_expansion runs/expanded private-corpus/pairs.csv
    python -m pip install -r requirements-gpt.txt
    python -m unittest discover -s tests -v

Supply multiple input paths after the destination if needed. Choose a
new destination each time. A failed import has no completed expansion.json.
Review sources, source_words, stats.added_words and train_words in that
manifest. Counts use whitespace-delimited words. The original course
training words are included only in train_words. Investigate discrepancies
with the expected source count before starting a run.

The importer uses NFC, normalizes whitespace and reserves space for the
boundary marker. It removes duplicate normalized chunks and blocks exact
held-out rows, shared five-word spans and high character-trigram overlap
(Jaccard at least 0.85 for strings of 20 or more normalized characters).
These conservative filters can remove frequent phrases and miss paraphrases,
short embedded passages, and duplicates across chunk boundaries. Verify
source provenance independently. Set aside fresh documents or speakers
for future evaluation before importing training-only data.

## Train and compare

    python -m core.train_gpt runs/gpt-v2 --expansion runs/expanded --batch 16 --lr 0.001 --epochs 10 --patience 4 --interval 1000
    python -m core.complete_nuer runs/gpt-v2/best.pt "Ɣän"

The first command initializes random model weights. It retains the original
4,096-entry tokenizer and validation split for comparison with v1. A
new run does not read a previous checkpoint. The trainer keeps encoded
sequences in memory. Benchmark memory and throughput before committing
to a long run. For an interrupted run repeat the command with --resume.
Changed source manifests invalidate resume. Pre-expansion restart files
require their original code revision because the trainer verifies code hashes.

Compare the best validation loss with 5.5865 from v1 and the new training-only
bigram score. Record retained words, tokens, settings and the checkpoint
checksum. Never tune on the disclosed test split. Keep source files,
predictions, weights and optimizer states private.

---

# Nuer GPT v3 supervised fine-tuning

Start with the selected private v2 inference weights, the matching training
report and the unmodified tokenizer. Use a new directory for each preparation
or training run. The example names below assume local copies under ignored
directories. No data or weights are downloaded by these scripts.

## Prepare

    python -m pip install -r requirements-gpt.txt
    python -m core.prepare_sft private-corpus/stories.json private-corpus/phrasebook.json runs/dialogue

The inputs are ordered English/nus JSON arrays from the original private
exports. The first contains narrative quotations. The second is a specific
phrasebook edition. Verify its order before using positional mappings.
The importer extracts pairs of quoted utterances, selected adjacent
question/answer rows and alternating shop turns. It does not assume that
arbitrary adjacent translations are dialogue.

Synthetic tasks include repeating a reply, requesting clarification after
a partial question, and restoring missing marks in words with a single
observed marked form. The spelling cue is a seed pattern followed by an
unmarked word. Unambiguous within one vocabulary does not mean unambiguous
in Nuer. No examples have been certified by a fluent reviewer. Inspect the
prepared rows before using this workflow with other data.

Each JSONL record has a kind, source key, split group and alternating
turns starting with the user. Source indices are zero-based. Related
English question intents and spelling keys are assigned together. The
preparer rejects normalized user overlap between dialogue splits, repeated
contexts and matches to earlier evaluation materials. Common assistant
replies can recur. Data originally seen in v2 pretraining can appear again
here. Hold out genuinely new speaker-authored material for release testing.

## Train and chat

    python -m core.train_sft runs/base/best.pt runs/base/training.json runs/dialogue runs/v3
    python chat_sft.py runs/v3/best.pt

The model keeps the v2 vocabulary. ID 256 introduces a user, 257 an assistant
and 258 ends each turn. Only assistant content and its final marker contribute
to cross-entropy. Padding, role markers and user text receive label -100.
The trainer updates all parameters using AdamW and gradient clipping.
Validation chooses best.pt. latest.pt holds the last completed epoch,
optimizer and random states. Add --resume with identical settings to resume
an interrupted run. Use only trusted files. The CLI retains recent complete
turns in memory. /reset clears them and /quit exits.

## Assess

    python -m benchmarks.evaluate_sft runs/base/best.pt runs/v3 runs/dialogue runs/evaluation
    python -m unittest discover -s tests -v

The comparison feeds the same role IDs to both models. V2 did not learn
the dialogue protocol, so this measures adaptation to that interface.
Token-weighted loss includes all assistant turns and end markers. Final
reply scores use reference history, while the separate repeat check uses
the model's own prior answer. A normalized training-answer match is a
reuse signal, not proof of memorization. Several examples can share an
underlying source, and wording overlap does not establish conversational
correctness. Keep results private and arrange independent speaker review.

---

# Nuer GPT v4 continued dialogue training

This experiment targets a specific failure in v3. Varying the place while
holding a person's name fixed should change a location answer. Asking for
the name instead should change which fact the model selects. The first
turn is identical across these two tasks. A fourth task demonstrates copying
a marked word. The wording is synthetic and awaits fluent Nuer review.

## Reproduction

Use Python with requirements-gpt.txt and the tokenizer in this repository.
From the private v3 archive stage the original runs/dialogue, runs/v3
and runs/evaluation folders. Use fresh destinations. From the repo root run

    python -m core.v4_data runs/dialogue runs/v3 runs/evaluation/scores.json runs/data20
    python -m core.v4_train runs/v3 runs/data20 runs/v4
    python -m benchmarks.v4_compare runs/v3 runs/v4 runs/data20 runs/dialogue runs/compare20
    python -m unittest discover -s tests
    python chat_sft.py runs/v4/best.pt

For example, try two turns in the same chat.

1. Malɛ! Ciötdä ɛ Gatwech. Ɣän cieŋ kä Juba.
2. Ɣän cieŋ ni nɛ?

The intended final answer is Juba. This is a disclosed diagnostic example.

## Data and training

The replay pass keeps up to three examples per normalized final answer in
source order. It can favor early sources. It reads only verified v3 training
rows. The synthetic grid uses 24 names and 24 places or words with four
tasks per cell. Reserve the diagonal for test and the next cyclic diagonal
for validation. This holds out combinations while sharing vocabulary,
questions and frames. Check complete contexts across splits and screen all
turns against the frozen v3 benchmark before writing. Keep private files
under runs/ and exclude evaluation cases from later training.

Continue all weights with the existing tokenizer and assistant-only loss.
Use seed 42, AdamW, batch 32, peak learning rate 0.00065, up to 12 epochs
and patience 3. Select the lowest synthetic validation loss. This selection
can favor short answers over conversational ability.

## How to read scores.json

- drills compares greedy final answers under NFC with real generated history.
  Check older private comparison files before reusing scores. If the
  standard name or recall records contain three user messages, the
  evaluator included a reference greeting as a user message. Rerun the
  comparison in a fresh folder. Both tasks should have two user messages.
  Each frame has 24 trials per task. The shift probes change only the
  greeting or delimiter. They reuse the same pairs. Never count them as
  independent conversations or evidence of unseen vocabulary mastery.
- previous reruns the disclosed v3 benchmark as a regression check. Both
  training-match counts use the same original v3 answer bank. Neither
  diversity nor word inclusion establishes meaning.
- retention reuses the older SFT test with reference history for word F1
  and token loss. Free repetition uses generated history. The original
  references are only one possible response per prompt.

Check all three before choosing a checkpoint. Keep v3 available. Require
review by fluent speakers on newly collected dialogues before public use.

---

# Source-based Nuer GPT v5 experiment

Use the original private bilingual story and phrasebook exports, the v3
dialogue folder, v4 training package and v2 expansion. Set STORIES and BOOK
to the two original file paths. Run from the repository root with the
dependencies in requirements-gpt.txt and fresh output directories.

    python -m core.v5_data "$STORIES" "$BOOK" runs/dialogue runs/data20 runs/v4 runs/compare20/scores.json runs/data22
    python -m core.train_sft runs/v4/best.pt runs/data22/manifest.json runs/data22 runs/v5 --epochs 8 --peak .00012 --patience 2
    python -m benchmarks.v5_eval runs/v4 runs/v5 runs/data22 runs/data20 runs/expanded11/extra.jsonl runs/compare22
    python -m benchmarks.v5_review runs/compare22 runs/review22
    python -m unittest discover -s tests
    python chat_sft.py runs/v5/best.pt

## Evidence and limits

The source IDs use zero-based offsets. Ranges exclude the upper endpoint.
Recover quoted exchanges and adjacent phrasebook pairs by matching original
records. Strip speaker prefixes for selected scenes, normalize NFC and
whitespace, and keep contiguous chunks of two or four turns. Do not pair
unrelated lines from the English daily file. No new responses are generated
for supervision. Earlier weights include synthetic training. Source linkage
alone cannot certify spontaneous conversation, translation accuracy or
speaker authorship. Keep all data and checkpoints private.

Select by assistant-token validation loss. Compare free-running answers
with each source reference, including empty replies. The hotel blocks
belong to one scene. Earlier pretraining can contain reserved text, so
inspect exposure flags per turn. They indicate normalized contiguous text
inside a single expansion record and cannot exclude paraphrases or unseen
sources. Reused tests are regression checks only. Teacher loss measures
reference likelihood with gold history. Word overlap cannot establish fluency.

## Speaker review

Give each authorized fluent reader only their own CSV. Keep the key private.
Check whether the prompt is valid, choose left, right, tie or neither and
rate meaning and naturalness from 1 (unusable) to 5 (fully appropriate).
Flag dialect alternatives, mistranslation, private information and unsupported
claims. Discuss disagreements after both reviews. Collect new consented,
de-identified, speaker-authored conversations with distinct speakers across
splits before a release decision. Keep the current baseline available.

## Select a reproducible training starting point

For the original course baseline, use the [v1 experiment](../experiments/V1.md). For the expanded corpus, follow the [v2 comparison plan](../experiments/V2.md). Record `git rev-parse HEAD` beside the private run before starting. Resume from that revision so the source fingerprint matches.
