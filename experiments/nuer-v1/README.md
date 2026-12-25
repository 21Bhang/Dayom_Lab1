# Nuer GPT pretraining experiment 1

Both runs started from random weights using the same 2,615,424-parameter
decoder, tokenizer and seed 42. Run from the repository root after installing
requirements-gpt.txt. Use new output directories.

    python train_gpt.py runs/nuer-v1 --device cpu
    python train_gpt.py runs/nuer-v2 --device cpu --batch 16 --lr 0.001 --epochs 10 --patience 4

| Run | Batch | Peak LR | Best step | Stop step | Validation loss | Perplexity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 32 | 0.0006 | 600 | 900 | 5.6672 | 289.23 |
| 2 | 16 | 0.001 | 1,000 | 1,400 | 5.5865 | 266.79 |

The second checkpoint scored best on validation after 95,130 target tokens
including repeated passes. Reloading reproduced its loss. Both runs stopped
early. The 154 validation passages guided selection. The test split remains
unused by pretraining. The bigram comparator uses additive smoothing of 0.01
over the same 4,096 IDs and scores the same targets. Its 5.3749 nats per token
beats the selected transformer. This experiment does not pass the roadmap's
baseline criterion.

The loader uses the Nuer column verbatim, including occasional English notes.
Each passage starts with an end marker and predicts every text token and the
final end marker. No crossing between rows. Greedy completions from 20 distinct
two-word validation prefixes showed repetition and English output. Audit
embedded instructions, expand the corpus with reviewed Nuer prose and compare
again on validation before spending the reserved test set.

See results.json for per-interval token-weighted training loss, full validation
scores, source file hashes, timing, checkpoint SHA-256 and settings. Model weights
are distributed separately. No independent language evaluation was performed.
