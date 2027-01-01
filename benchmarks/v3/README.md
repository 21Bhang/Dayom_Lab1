# Run the conversation benchmark

Use this repository with the original private v2 and v3 packages. From
the v2 package copy runs/expanded11 and runs/issue11-v2 into runs/.
From the v3 package copy runs/dialogue, runs/v3 and runs/evaluation.
Do not replace any project code when extracting. Use the environment
in requirements-gpt.txt and a new output directory under runs/.

    python -m benchmarks.dialogue_run runs/issue11-v2 runs/expanded11 runs/dialogue runs/v3 runs/evaluation/scores.json runs/check18
    python -m benchmarks.dialogue_metrics runs/check18 runs/dialogue
    python -m benchmarks.dialogue_review runs/check18

The generator verifies the selected checkpoint against the saved v3
scorecard. It checks manifests before screening, uses no reference answers
as history and fails on excessive context. Metrics print to stdout. The
answers and the two CSVs are private. Distribute only the designated sheet
to each authorized reviewer. Do not include the model name or benchmark
targets. Keep pristine copies before editing the sheets.

## Rating guide

Read all turns and rate the final reply in context. Enter yes or no for
prompt validity and record any dialect you recognize, or unknown. Give
meaning, grammar, spelling and naturalness integer scores of 1 (unusable),
2 (major issues), 3 (understandable with corrections), 4 (minor issues)
or 5 (fluent and accurate). Note acceptable alternatives, English drift,
unsupported facts or potential private disclosures. Do not infer dialect
from orthography alone. Flag malformed cases and explain them. Treat
missing responses as failures without assigning invented linguistic scores.
Leave the four scores blank for a missing final response. Once both readers
confirm prompt validity, the report counts a final [empty] or [blocked]
marker as an unanswered failure. It cannot pass, even if scores were entered.
A complete review can include unanswered failures.

After both readers have returned their sheets, use a separate folder with
the same filenames and run the following command.

    python -m benchmarks.dialogue_ratings runs/ratings

The report flags missing values, invalid prompts and score differences
of two or more. Resolve them with the readers. Provisional passes require
both mean meaning and mean naturalness at least 4. They are not release
approval. Review all language, privacy and safety flags separately. Report
per-category and dialect denominators. Replace invalid cases in a subsequent
version rather than silently modifying this freeze.

## Reading the results

See [protocol.md](protocol.md). Whole-word matches allow case and punctuation
variation. Exact spelling preserves case and combining marks under NFC.
Check the complete text when an answer misses an anchor. Identical answers
on variant pairs do not demonstrate dialect competence. Compare repetition
on requested and unrequested turns. Whole-answer matches with training data
are a reuse indicator, not proof of memorization.

## Rehearse the dialogue checks without model weights

With PyTorch installed, run `python -m unittest discover -s tests -p "test_v3_dialogue.py" -v` from the repository root. Check that the frozen case count and history tests pass. Read the [evaluation protocol](protocol.md) before generating any replies.
