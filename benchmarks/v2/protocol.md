# Frozen v2 diagnostic • issue 14

This is a synthetic challenge set written after training, independent of
the training examples by construction and overlap screening. It is not a
sample of natural speaker traffic. Lexical and spelling references include
the [Nuer Lexicon](https://www.nuerlexicon.com/language.php) and
[Indiana University Nuer materials](https://dlib.indiana.edu/collections/nuer/grammar/prelesson1.utx.html).
The prompts, including the Nuer wording, need fluent review. No dialect
membership or linguistically authoritative answer key is assumed.

Use the fixed v2 best checkpoint, one independent prefix per row,
end-of-passage start, greedy decoding, end stop, 24 generated BPE IDs.
No fine-tuning, chat markers, demonstrations from training, or retries.
For dialogue, A and B label speakers. This measures prefix completion with
a plain decoder and also tests its ability to follow unfamiliar formatting.

- Everyday conversation: assess appropriateness manually.
- Passage: 16 questions with a supplied fact and four deliberately
  underspecified cases. Score factual anchors only on answerable items.
- Spelling: 20 pattern continuations with exact case-sensitive NFC targets.
  Report first-word fidelity and exact output separately.
- Variation: ten paired elicitation contexts. These are candidate wording
  and writing variants, not validated dialect pairs. Record output changes
  without assuming that either answer is correct. Compare trimmed NFC
  text with case and combining marks preserved. The `identical_pairs`
  total includes pairs with two blank outputs. Use `identical_nonempty_pairs`
  for matching replies and report `both_empty` and `one_empty` separately.
- Follow-up: 20 prompts require retaining a named detail across turns.

For factual items report whether the intended standalone word appears
in the generated suffix. A mention does not prove comprehension. Score
spelling only on the copying task. Report empty, repeated trigram, end
limit, replacement character and previously seen suffix counts. Do not
use hand-authored single answers as gold labels for open conversation.

Screen the complete normalized prompts against v1 and v2 training passages,
earlier validation/test rows and previously used completion prompts.
Reject exact matches, shared contiguous five-word spans and character
trigram Jaccard at or above 0.85 for strings of at least 20 characters.
These checks cannot detect all paraphrases. Do not count related templates
as independent observations for population estimates. Freeze before any
generation. After evaluation, reserve a different set for future releases.

## Verify the diagnostic file before scoring

From the repository root run `python -m unittest discover -s tests -p "test_independent.py" -v` with PyTorch installed. Confirm the frozen balance test runs and passes. It compares [the cases](cases.jsonl) with the [recorded digest](cases.sha256).
