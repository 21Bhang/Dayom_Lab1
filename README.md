# Dayom Lab · Nuer GPT

[![Python 3.12](https://img.shields.io/badge/Python-3.12-235789)](requirements-gpt.txt)
[![PyTorch](https://img.shields.io/badge/PyTorch-CPU-c44922)](model.py)
[![Good first issues](https://img.shields.io/github/issues/21Bhang/Dayom_Lab1/good%20first%20issue)](https://github.com/21Bhang/Dayom_Lab1/contribute)
[![Stars](https://img.shields.io/github/stars/21Bhang/Dayom_Lab1)](https://github.com/21Bhang/Dayom_Lab1/stargazers)

How does a language model read **Thok Naath (Nuer)**? Dayom Lab built a small decoder-only transformer from scratch to explore that question. Follow a phrase from its UTF-8 bytes through training, generation and evaluation by fluent speakers.

**[Try Nuer GPT in your browser](https://dayom-nuer-gpt.duol-daniel-3746.chatgpt.site)** · [Contribute](CONTRIBUTING.md) · [Installation and releases](demo/README.md)

Try typing **i** and then **i̱**. Compare the token IDs and byte counts. The trained tokenizer runs in your browser. The three paired v4/v5 examples are recorded outputs. For new replies, [local chat](NUER_CHAT.md) needs both private checkpoints. Fluent-speaker validation is pending.

| Local chat | Blind comparison rehearsal |
| --- | --- |
| ![Nuer GPT chat with prompt suggestions and Nuer keyboard](demo/chat.png) | ![Rehearsal showing two anonymous replies to a marked vowel task](demo/pilot.png) |

### Try the tokenizer with Python 3.12

From the repository root, run this in Python. No packages or private files are needed.

```python
from nuer_bpe import Tokenizer

tok = Tokenizer.load("data/nus/tokenizer.json")
phrase = "Malɛ! Ji̱n puɔl?"
ids = tok.encode(phrase)
print(ids)
assert tok.decode(ids) == phrase
```

If the project helps your work, star it to find it again or choose **Watch → Custom → Releases** for updates. To contribute, fork the repo and [browse open issues](https://github.com/21Bhang/Dayom_Lab1/issues?q=is%3Aissue+is%3Aopen).

## Start here

| Goal | Open | Run from this folder |
| --- | --- | --- |
| Chat with v4 or v5 | [Chat setup](NUER_CHAT.md) | `python -m nuer_app.main` |
| Compare replies or run a speaker visit | [Studio](STUDIO.md) · [Pilot](PILOT.md) | `python studio_server.py` |
| Prepare data or train | [Training guide](core/TRAINING.md) | `python -m core.train_gpt --help` |
| Evaluate models | [Benchmarks](benchmarks/) · [Results](experiments/) | `python -m benchmarks.evaluate_sft --help` |
| Verify the application | [Tests](tests/) · [Browser checks](checks/) | `python -m unittest discover -s tests` |

Use Python 3.12 and install dependencies with `python -m pip install -r requirements-gpt.txt`.
Chat and speaker sessions need private checkpoints at `runs/v4/best.pt` and
`runs/v5/best.pt`. Keep the entire `runs/` directory local.

Training and evaluation scripts now run as modules from the project root.
For example, use `python -m core.prepare_nuer` and `python -m benchmarks.dialogue_run`.
Existing inference checkpoints still work. Finish any in-progress training
with the original source revision because resume checks include source hashes.

## Text processing pipeline

A small, language-agnostic starter for processing text datasets, beginning with Nuer (`nus`). Core logic is separate from per-language JSON configuration so a new language can use the same pipeline without duplicating code.

## Current scope

- Reads **local JSONL** input and writes normalized JSONL output; it does not scrape Facebook, X, or other services.
- Normalizes Unicode to NFC, removes URLs and mentions, collapses whitespace, and removes emoji symbols by default. Nuer letters such as `ä`, `ö`, `ɛ`, and `ɔ` are preserved.
- Applies a configurable, whole-term filter lexicon in `mask`, `exclude`, or `keep` mode. The supplied Nuer and Dinka term lists are intentionally empty: this repository does not invent Nuer vocabulary or classify terms without local review.
- Keeps translation and sentiment as provider interfaces. No translation or sentiment model is bundled, so it does not fabricate these labels.

## Requirements

Python 3.10 or newer. The pipeline uses only the Python standard library; no install step is required.

## Run

Input JSONL records may use either `text` or `raw_text`:

```json
{"id":"example-1","text":"Example text with ä, ö, ɛ, ɔ","metadata":{"source":"local_sample"}}
```

Run from the repository root:

```bash
python3 run_pipeline.py --lang nus --input data/nus/raw/input.jsonl --output data/nus/processed/output.jsonl
```

The default language config is `configs/<lang>.json`. Add reviewed terms to `filter_terms`, or use a separate config with `--config`. Override the configured filter mode with `--filter-mode mask|exclude|keep`. Use `--keep-emoji` to preserve emoji symbols.

Term matching is case-insensitive and whole-term based. `mask` replaces matching terms with `[FILTERED]`; `exclude` sets `cleaned_text` to an empty string and marks the row `excluded: true` (the row remains in output for auditability); `keep` records matches without changing text. Keep filter lexicons private or access-controlled if their contents are sensitive.

## Output schema

By default, every JSONL output row contains the common fields `id`, `language_code`, `raw_text`, `cleaned_text`, `english_translation`, `annotations`, `metadata`, `filter_matches`, and `excluded`. Unknown translation and annotation values remain `null`. `filter_matches` contains the configured lexicon terms that matched; consider whether that metadata is appropriate before distributing data.

### Export cleaned text for local training

The default audit file retains raw text even when you mask or exclude matches.
For a smaller local export, add `--clean-only` to the command above. This skips
excluded and empty rows and writes one field per retained row, such as
`{"text":"Ɣän"}`. Use `--column text` when reading this file with
`core.prepare_expansion`. Keep the file private. Names or sensitive details
can remain in the text, especially with `--filter-mode keep`. Run sentiment
analysis separately if you need annotated audit records.

## Add a language

Copy a file under `configs/`, set its ISO 639-3 `language_code`, and add only language resources reviewed by qualified speakers. Then run the same command with `--lang <code>`. No language model weights are included.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Responsible data handling

Use data only when collection and processing are authorized and consent requirements are met. This starter provides no social-media ingestion, translation model, hate-speech detection, or validated Nuer sentiment system. Human review by fluent speakers is needed before deploying language-specific lexicons or labels. Do not treat toxicity or hate-speech outputs as ground truth without a documented validation process.

## English to Nuer course

The supplied Ethio Language Box snapshot contains 4,253 items across 350 lessons.
Keep the UTF-8 BOM, combining marks and slash-separated forms intact.
The importer writes 4,206 pairs and 47 blank exercise items to separate files.
Only feed pairs to the pipeline. Use a new output directory for each run.

    python3 -m core.course_import data/nus/raw/english_to_nuer.csv data/nus/course-output
    python3 run_pipeline.py --lang nus --input data/nus/course-output/pairs.jsonl --output data/nus/course-output/clean.jsonl

Counts describe the supplied file. Translation accuracy and redistribution
rights have not been independently verified. Check permissions before sharing
or training. Group related lessons before splitting data for evaluation.

## Nuer splits and tokenizer

Run from the repository root with Python 3.10+ and the standard library.
The first two commands regenerate tracked artifacts in data/nus.

    python -m core.prepare_nuer
    python -m core.train_nuer_bpe
    python -m unittest discover -s tests

| File under data/nus/splits | Rows | Nuer words (whitespace) | Purpose |
| --- | ---: | ---: | --- |
| train.jsonl | 2,768 | 11,989 | Fit tokenizer and language model |
| validation.jsonl | 154 | 831 | Choose hyperparameters |
| test.jsonl | 154 | 692 | Final evaluation only |

Use the NFC text field for Nuer pretraining. English is aligned reference
material. Topic and ID trace each example to the original CSV. These are
short course items from a single source, with no speaker identifiers.
They cannot establish speaker-independent performance or chat ability.

The script keeps the first normalized Nuer occurrence, ignoring case and
punctuation for matching. It groups lesson titles with exercise and example
variants, orders families by seeded hash and reserves whole families for
validation and test. It drops later cross-split English matches and near
duplicates (character trigram Jaccard >= 0.85 for normalized Nuer strings
of at least 20 characters). Short paraphrases and shared fragments can remain.
The manifest lists 1,121 duplicate rows by first occurrence ID, 47 blanks,
one nonlexical item, six English overlaps and two near duplicates.
The raw file remains unchanged. Review spelling and variants with fluent
speakers before treating the data as a gold standard.

### Use the trained byte BPE

```python
from nuer_bpe import Tokenizer, SPECIAL

tokenizer = Tokenizer.load("data/nus/tokenizer.json")
text = "Ɣän"
ids = tokenizer.encode(text)
assert tokenizer.decode(ids) == text
sequence = [SPECIAL["user"], *ids, SPECIAL["end"]]
```

Bytes occupy IDs 0–255. User, assistant and end occupy 256–258.
Merge number zero creates ID 259. Decoding skips control IDs.
Encode preserves input without normalization. Normalize to NFC before
encoding model inputs to match the corpus. Decode complete byte sequences.
Use this implementation with its own JSON format and save both alongside
future checkpoints.

Training counts adjacent byte pairs within whitespace-delimited pieces
with an optional leading space. Only training Nuer text contributes merges.
The smaller vocabulary uses a prefix of the same deterministic merge list.
Validation results follow.

| Entries including controls | Nuer tokens | Median / p95 per isolated word | Pairs over 257 tokens |
| ---: | ---: | ---: | ---: |
| 2,048 | 1,204 | 2 / 4 | 0 |
| 4,096 | 1,073 | 2 / 4 | 0 |

Pair lengths include English, Nuer and three control IDs. Select by fewest
overflows, then fewest Nuer tokens, then smallest vocabulary. The 4,096
entry model saved 10.9% of validation tokens. This measures compression,
not downstream language quality. Automated round trips cover every training
and validation string. Independent speaker review remains outstanding.

## Nuer GPT architecture

The optional decoder in model.py initializes from random weights. The repository includes a trained tokenizer and pretraining results. Model weights are stored separately.

### Verify on CPU

Run these commands from the repository root in a virtual environment.

    python -m pip install -r requirements-gpt.txt
    python -m unittest discover -s tests -v
    python -m core.smoke_gpt

The smoke check uses the first eight Nuer training rows for ten AdamW updates.
It checks that fixed-batch loss falls and restored logits match exactly, then
removes its temporary weights. This is a mechanical check with no estimate of
generalization. Validation and test files are not read by the smoke script.
Without PyTorch, the data tools still work and decoder tests are skipped.

### Default decoder

| Component | Configuration |
| --- | --- |
| Input | 4,096 BPE IDs, learned token and 256 learned position embeddings |
| Decoder | 4 pre-normalized blocks, hidden width 192, dropout 0.1 |
| Attention | 4 heads of width 48, scaled dot products, upper-triangle mask |
| Feed-forward | 192 → 768 → 192 with GELU, residual after each sublayer |
| Output | Final layer norm and projection tied to token weights |
| Trainable parameters | 2,615,424 |

### Exercise the interface

```python
from gpt_io import from_tokenizer, text_batch, decode_generated

model, tokenizer = from_tokenizer()
x, y = text_batch(tokenizer, ["Ɣän", "Baŋ"], model.cfg.context)
logits, loss = model(x, y)
loss.backward()

import torch
prompt = torch.tensor([tokenizer.encode("Ɣän")])
ids = model.generate(prompt, max_new_tokens=8, temperature=0.0)
print(decode_generated(tokenizer, ids[0].tolist()))
```

For real prompts encode the complete NFC string as a single row of long IDs.
Generation crops the input window to the last 256 positions and stops on ID 258.
Zero temperature is greedy. Positive temperatures sample. Invalid sampled UTF-8
bytes display as replacement characters. The original BPE decoder stays strict.

The batch helper adds an end marker to each passage and shifts targets once.
Inputs and targets are [batch, time]. Targets use -100 for ignored padding.
Right padding cannot affect earlier positions. Logits are [batch, time, vocabulary].
Use the Nuer text field only for pretraining. Supply a new path to
gpt_io.save_weights(path, model) and restore trusted local files with
gpt_io.load_weights(path). Both functions accept tokenizer_path for a
non-default artifact. Inference checkpoints bind the configuration and
weights to the tokenizer checksum. The trainer also saves separate restart state.

## Pretrain Nuer GPT

Install requirements-gpt.txt as above. Use a new output path for each run.
The default is CUDA when available, otherwise CPU. The reference runs used CPU.

    python -m core.train_gpt runs/demo --device cpu
    python -m core.train_gpt runs/demo --device cpu --resume
    python -m core.complete_nuer runs/demo/best.pt "Ɣän"

The second command is for an interrupted run. Repeat the same settings and
use trusted local files. The trainer verifies code, tokenizer, split hashes
and configuration. It restores latest.pt at the last validation boundary
and reconstructs the epoch order. Completed and early-stopped runs do not
restart. CUDA execution may vary numerically and was not tested here.

AdamW uses gradient clipping at 1.0, 5% warmup and cosine decay to 10% of
peak rate. Validation runs every 100 updates and at the final update.
Three consecutive non-improvements stop a default run. metrics.json tracks
progress. best.pt holds inference weights. See python -m core.train_gpt --help
for batch, learning rate, epoch, patience and interval options.

[Pretraining results and model limitations](experiments/V1.md)

## Held-out Nuer evaluation

The [frozen test report](experiments/V1.md) covers 154
passages, the bigram comparison and 42 distinct completion prompts. The
selected checkpoint remains experimental. Keep predictions and reviewer
sheets under the ignored runs directory. Use validation for tuning.

## Expand the training corpus privately

Follow the [private corpus workflow](core/TRAINING.md) to stage Nuer
text, review retained word counts and initialize a fresh decoder. The
optional --expansion argument adds verified training passages without
changing the original course splits. No expanded checkpoint is included.

## Compare expanded Nuer GPT with v1

The [v2 experiment guide](experiments/V2.md) explains how to
audit source counts, train from random weights and compare both private
checkpoints on the frozen validation set. Keep results under runs/.
The old test split is excluded from model selection.

## Fresh v2 evaluation

The [frozen protocol](benchmarks/v2/protocol.md) and [100 synthetic cases](benchmarks/v2/cases.jsonl)
cover five tasks. They were authored for this diagnostic and await fluent-speaker
review. The variation pairs are prompts for review, not dialect labels.
Use trusted files from the private v2 package in the paths shown. Run
from this repository after installing requirements-gpt.txt. Pick a new
output directory to avoid replacing previous answers.

    python -m benchmarks.benchmark_generate runs/issue11-v2 runs/expanded11 runs/issue11-report/training.json runs/bench14
    python -m benchmarks.benchmark_metrics runs/bench14 runs/expanded11
    python -m benchmarks.benchmark_control runs/bench14 runs/issue11-v2/best.pt
    python -m benchmarks.benchmark_review runs/bench14

Generation verifies the fixed cases, split manifest, additional corpus and
selected inference file. The control is a separate post-hoc removal of
speaker labels from everyday prompts. Never pool those outputs with the
primary evaluation. Keep completed ratings and generations private.

Have two fluent readers independently flag malformed cases, record dialect
where known and score meaning, grammar, spelling and naturalness from 1
(unusable) to 5 (fluent and accurate). A 3 requires corrections. Record
nonanswers as failures, leaving unassessable linguistic dimensions blank.
Discuss disagreements of two or more points. Preserve raw scores. Report
case counts, invalid prompts and valid alternate spellings. A synthetic
completion task cannot certify conversational or dialect capability.

## Nuer GPT v3 conversational fine-tuning

The [SFT guide](core/TRAINING.md#nuer-gpt-v3-supervised-fine-tuning) covers dialogue preparation, assistant-only loss,
training from a private v2 checkpoint, local multi-turn chat and evaluation.
Run chat_sft.py with a trusted v3 best.pt file. This experimental model
requires fluent-speaker assessment before public use.

## Evaluate v3 conversational quality

The [v3 diagnostic](benchmarks/v3/README.md) uses 100 synthetic scenarios,
including 40 multi-turn conversations. It screens prior material before
inference and includes a separate human-rating workflow. Keep answers
and review sheets in private storage. These prompts are now disclosed
and should be excluded from future training and release testing.

## Nuer GPT v4

See [continued dialogue training](core/TRAINING.md#nuer-gpt-v4-continued-dialogue-training) for the paired exercises, checkpoint selection, chat command and regression checks. Model weights and private conversations stay outside Git.

## Nuer GPT v5

[Source-based dialogue experiment](core/TRAINING.md#source-based-nuer-gpt-v5-experiment) covers training, pretraining exposure, regression checks and masked review. Speaker verification remains pending.

## Nuer Chat

[Run the local review studio](STUDIO.md) to compare v4 and v5 anonymously or chat with either checkpoint. The private model packages supply the weights.

## Fluent-speaker pilot

[Start the guided v4 and v5 pilot](PILOT.md) for five coded visits, paired feedback and private analysis. See the [prerelease notes](pilot/RELEASE.md).
