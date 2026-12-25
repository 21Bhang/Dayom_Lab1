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

    python prepare_expansion.py runs/expanded private-corpus/pairs.csv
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

    python train_gpt.py runs/gpt-v2 --expansion runs/expanded --batch 16 --lr 0.001 --epochs 10 --patience 4 --interval 1000
    python complete_nuer.py runs/gpt-v2/best.pt "Ɣän"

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
