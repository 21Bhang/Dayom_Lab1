# Nuer GPT v3 • supervised fine-tuning

Start with the selected private v2 inference weights, the matching training
report and the unmodified tokenizer. Use a new directory for each preparation
or training run. The example names below assume local copies under ignored
directories. No data or weights are downloaded by these scripts.

## Prepare

    python -m pip install -r requirements-gpt.txt
    python prepare_sft.py private-corpus/stories.json private-corpus/phrasebook.json runs/dialogue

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

    python train_sft.py runs/base/best.pt runs/base/training.json runs/dialogue runs/v3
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

    python evaluate_sft.py runs/base/best.pt runs/v3 runs/dialogue runs/evaluation
    python -m unittest discover -s tests -v

The comparison feeds the same role IDs to both models. V2 did not learn
the dialogue protocol, so this measures adaptation to that interface.
Token-weighted loss includes all assistant turns and end markers. Final
reply scores use reference history, while the separate repeat check uses
the model's own prior answer. A normalized training-answer match is a
reuse signal, not proof of memorization. Several examples can share an
underlying source, and wording overlap does not establish conversational
correctness. Keep results private and arrange independent speaker review.
