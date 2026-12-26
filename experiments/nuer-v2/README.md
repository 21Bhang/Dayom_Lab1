# Private v2 training and comparison

Use the repository root, a Python environment with requirements-gpt.txt
and authorized source files. Keep the inputs, report and weights outside
Git. The workflow uses the [locked comparison plan](protocol.md).

1. Stage arrays of objects with english and nus string fields under
   private-corpus/pairs/. Keep any excluded single-column dialogue file
   separate. It may have a .json extension while containing one JSON object
   per line with a data field. It is counted only at audit time.
2. Prepare the expansion and review counts before training. Check that
   each source is included once. Inspect retained passages privately.

    python prepare_expansion.py runs/expanded private-corpus/pairs/*.json
    python audit_v2.py runs/expanded private-corpus/pairs/*.json private-corpus/dialogue.json

3. Start a new run. Use a fresh output folder and no resume flag. Add
   --resume only for recovery from an interruption of that same run.

    python train_gpt.py runs/gpt-v2 --device cpu --expansion runs/expanded --epochs 3 --batch 64 --lr 0.0008 --threads 4 --interval 405 --patience 3

4. Locate the earlier v1 best.pt file using the SHA-256 in
   experiments/nuer-v1/results.json. The second trial of the old experiment
   was also named nuer-v2. Put that checkpoint under runs/old/ to avoid
   confusing it with this new model. Run the comparison with a new report
   directory. Omit the last argument if there is no excluded dialogue file.

    python report_v2.py runs/report runs/old/best.pt runs/gpt-v2 runs/expanded private-corpus/pairs/*.json private-corpus/dialogue.json

On shells without wildcard expansion, list paths explicitly in a consistent
order. Source order determines which duplicate survives. The report contains
corpus.json (inventory), training.json (configuration and validation history)
and comparison.json (two reloaded models and paired changes). Treat partial
output as incomplete if any command fails. Do not commit these private files.

## Interpretation

Words are counted by whitespace, including punctuation attached to words.
Chunk counts may exceed input rows after long passages are segmented.
Token counts include repeated passes and end markers. Negative loss or
perplexity change favors the expanded model. Examine text-only accuracy
alongside the all-token measure because end markers can inflate accuracy.
The completion check uses a single leading word per multiword passage.
Many rows share a prompt. Distinct counts help separate repeated prompts
from independent failures. Text matching alone does not measure fluency.
