# Contribute to Nuer GPT

Start with a [good first issue](https://github.com/21Bhang/Dayom_Lab1/contribute). If you speak Nuer, you can also describe a spelling or keyboard problem in an issue. Include the expected behavior and a short example you wrote yourself. Mention a regional spelling only if relevant. Never post participant records or personal messages.

## Send a small change

1. Fork the repository, clone your fork and create a branch with `git switch -c fix/short-description`.
2. Reproduce the issue and add a test. Keep underlined vowels and other combining marks intact.
3. Run the relevant checks below from the root. Note your Python or Node version and any checks you could not run.
4. Inspect `git diff --cached` after staging only the intended files. Exclude weights, raw exports, logs, reviews and credentials.
5. Commit, push your branch to your fork and open a PR against `21Bhang/Dayom_Lab1:main`. Link the issue and describe the before and after behavior. Use synthetic examples for screenshots.

## Checks

| Scope | Command |
| --- | --- |
| Tokenizer | `python -m unittest discover -s tests -p test_nuer_bpe.py` |
| Browser tokenizer parity | `node checks/demo.cjs` with Python 3.12 on PATH |
| Chat JavaScript | `node --test checks/*.test.mjs` with Node 22.18+ |
| Python suite | `python -m pip install -r requirements-gpt.txt` then `python -m unittest discover -s tests` |

The full suite expects local course fixtures. For an isolated tokenizer smoke test use the [README example](README.md). Browser rehearsals need authorized checkpoints. Do not request or attach private files in an issue.
