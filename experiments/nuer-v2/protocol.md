# Issue 11 • Nuer GPT v2

Start from random weights with seed 42. Keep the v1 decoder, 4,096-entry
BPE, and course validation split fixed. Use only designated Nuer fields
from the new translation exports. Exclude English prompts and unpaired
conversation records. Use the existing course training passages as well.

Train on CPU with AdamW for up to three epochs, batch 64, peak learning
rate 0.0008 and four threads. Validate every 405 updates and at the final
step. Stop after three consecutive validation checks without improvement.
Select the lowest token-weighted validation loss. Compare each checkpoint
with its own training-only bigram. Recompute both selected models' scores
on the same 154 validation passages. Report next-token accuracy including
and excluding end markers and inspect deterministic completions.

The old course test set has already informed project decisions. Use its
text only for exclusion checks here. Validation differences are descriptive
and cannot establish out-of-domain quality. A future release needs a fresh,
independently reviewed test set. Do not publish private examples or weights.
