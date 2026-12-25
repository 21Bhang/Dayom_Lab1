# Nuer GPT v1 held-out assessment

**Decision: keep this checkpoint experimental.** The transformer lost to the
training-only bigram baseline. Frequent empty completions and low reference
agreement make it unsuitable for an unsupervised Nuer chatbot. This measures
course-text prediction. The model has no dialogue training.

## What the model predicted

| Metric | GPT | Bigram |
| --- | ---: | ---: |
| Mean test loss in nats per target | 6.7428 | 6.6310 |
| Perplexity | 847.94 | 758.28 |

Lower is better on both. Loss rose from 5.5865 on validation to 6.7428 on
test. The splits contain different lesson families, so the difference alone
cannot establish the cause. Ten topics are represented. Topics 251 and 275
account for 84 of 154 rows. The comparison describes this sample only.

The GPT predicted 178 of 1,171 next tokens correctly (15.20%) when given
the preceding reference tokens. Of these hits, 125 were end markers.
Removing markers leaves 53 correct out of 1,017 text targets (5.21%).
Token accuracy is not the percentage of words translated correctly.

## Nuer completion quality

Thirteen one-word rows contributed to loss only. Among 141 longer rows,
the first generated word matched the reference in 14 cases, no complete
suffix matched and mean word F1 was 0.0505. The first word alone rarely
specifies a unique answer, so a mismatch does not establish a grammar error.

Repeated prefixes reduce this to 42 distinct greedy outputs by prompt.
Fifteen stopped without adding text. One looped on a slash-prefixed form
until the 24-token cap, affecting nine rows. Three reconstructed passages
matched normalized training text across 28 rows. Short conventional phrases
can coincide naturally, so these matches warrant review without proving
memorization. Several distinct prefixes led to the same short ending.
Some suffixes extended the prompt word instead of starting a new one.

All 154 passages survived an exact tokenizer round trip. No output contained
a replacement character or failed NFC. Neither check establishes correct
vowels or diacritics. Inspection found Greek epsilon (ε) in a generated
form as well as course text, alongside Latin open e (ɛ) elsewhere. Ask a
fluent editor to review such lookalikes before applying any normalization.
No independent grammar, dialect, meaning or naturalness ratings are available.

## Reproduce and review

From the repository root install requirements-gpt.txt. Supply the trusted
private step-1,000 checkpoint from run 2. Choose a new output folder.

    python evaluate_nuer.py runs/nuer-v2/best.pt runs/heldout
    python review_nuer.py runs/heldout

The first command checks the recorded hashes and partition boundaries
and writes summary.json and private.json. The second creates two shuffled
review sheets and prints counts for distinct prompts. The published
[results](results.json) combine summary.json with those counts under
distinct. See the [protocol](protocol.md) for scoring rules.

Give each fluent reader only their own sheet. Rate the full completion in
context. Leave linguistic scores blank for empty outputs and record them
as failures separately. For each dimension use 1 for unusable, 3 for
understandable with corrections and 5 for fluent and accurate. Note language
switches, valid dialect forms and corrections. Reconcile differences of
two or more points by case ID. Keep both original ratings.

Next, audit mixed-language explanations, exercise fragments and character
variants in training data. Expand reviewed Nuer prose across sources.
Tune on validation only. This test is now disclosed. Use a fresh independent
benchmark for the next release decision, including the separate 100-prompt
conversation study once dialogue training exists.
