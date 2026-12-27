# V3 independent conversational diagnostic

Lock the checkpoint and all user turns before generation. Use the existing
chat protocol, greedy decoding and 48 generated IDs per reply. Start each
case with no history. On the second turn include the actual first response.
If the model returns nothing, mark the next turn blocked rather than invent
an assistant message. Fail if a context would be truncated. No retries.

These are newly authored synthetic prompts for a model already trained.
Independent means separately constructed and screened for textual overlap.
They are not independently sampled human conversations. Shared templates,
familiar words and possible shared meanings limit generalization.

| Category | Design and observable checks |
| --- | --- |
| Everyday | 20 short two-turn exchanges. Inspect topical relevance and whether replies change. |
| Passage | 16 fact questions and 4 missing-information prompts. Check whole-word mentions and mark unsupported details for review. |
| Spelling | 20 copy probes using a marked form in a two-word example. Check exact NFC output and whether the marked word survives. |
| Variation | 10 pairs of spelling or wording variants. Compare response changes without assigning dialects or assuming either output is correct. |
| Follow-up | 10 cross-turn fact probes and 10 requests to repeat the actual first reply. |

For each user turn check normalized exact matches, contiguous five-word
overlap and character-trigram Jaccard at least 0.85 for strings of at least
20 normalized characters. Screen the original course partitions, the private
training expansion, prior benchmark prompts and SFT user and assistant turns.
A matching answer is not used as evidence of input leakage.

Report availability, repeated word triples, replacement characters, length
caps and normalized whole-reply reuse from SFT training. Report the most
common outputs privately. Do not translate a mechanical match rate into
a fluency score. Exact repetition can be correct on a repetition request.

Have two fluent speakers assess prompt validity and final responses in
context. Preserve the originals, discuss differences of two or more points
and flag English drift or unsupported claims. Leave invalid and unscorable
dimensions blank. An unanswered valid case cannot pass. Apply pilot gates
only after complete review. Reserve a new set for subsequent releases.

## Check turn history before interpreting scores

Follow the [run guide](README.md). Inspect a two-turn example in the private output and confirm the second prompt uses the generated first answer. Keep the raw exchange private. See [the conversation runner](../dialogue_run.py) for the history construction.
