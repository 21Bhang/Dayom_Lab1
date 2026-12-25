# Frozen evaluation protocol

Evaluate run 2 step 1,000 from issue #7 without updating the decoder,
tokenizer, decoding settings or bigram smoothing. Use every reserved row
for next-token loss, including its final boundary marker. Report accuracy
both with and without the final marker. Compare token-weighted negative
log likelihood with the training-only bigram (alpha 0.01) on identical
targets. Show per-topic results because lesson sizes differ.

For every multiword row, give only its first whitespace-delimited word.
Generate greedily until the end marker or 24 new IDs. Keep repeated prompts
for row-level comparisons and report unique prompt counts separately.
Compare the remaining text after NFC and whitespace normalization, preserving
case, punctuation and combining marks. Measure first-word agreement, exact
suffix agreement and multiset word F1. Flag empty answers, replacement
characters, repeated contiguous word trigrams, non-NFC output, cap hits and
exact normalized training-passage matches. These flags are diagnostics.
Alternative answers can be valid. No automatic score establishes fluency.

Keep predictions and ratings private. Two independent fluent readers should
judge language quality. This single-source completion benchmark cannot
substitute for the separate 100-prompt conversational pilot. Treat the test
set as disclosed after analysis. Use validation for future tuning.
