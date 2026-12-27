# Installation and release guide

| Goal | What you need |
| --- | --- |
| [Public demo](https://dayom-nuer-gpt.duol-daniel-3746.chatgpt.site) | A modern browser. The three paired replies were generated locally with a fresh history per question, temperature 0 and 48 output tokens. They are unverified model samples. |
| [Local chat](../NUER_CHAT.md) | Python 3.12, PyTorch and the matching private v4 and v5 checkpoints |
| [Speaker pilot](../PILOT.md) | A trusted review station, both private checkpoints and the facilitator guide |

## Run the public demo locally

From the repository root, run `node checks/demo.cjs` to compare the Python and JavaScript encoders. To serve only the public assets, run the following in Python from the same directory and open http://127.0.0.1:8040. Stop with Ctrl+C.

```python
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile

with TemporaryDirectory() as folder:
    root = Path(folder)
    copyfile("demo/bpe.js", root / "bpe.js")
    copyfile("data/nus/tokenizer.json", root / "tokenizer.json")
    copyfile("demo/index.html", root / "index.html")
    handler = partial(SimpleHTTPRequestHandler, directory=folder)
    with ThreadingHTTPServer(("127.0.0.1", 8040), handler) as server:
        server.serve_forever()
```

## Choose a release

Check [GitHub Releases](https://github.com/21Bhang/Dayom_Lab1/releases) for the tag and prerelease status. A source archive contains the code at its tag. Use the instructions from that revision. For the latest demo use main. Keep weights and feedback outside release assets.

Before tagging a new revision, run the [checks](../CONTRIBUTING.md), verify the tokenizer round trip and compare the two recorded outputs for each prompt against the intended checkpoints. Record the commit, supported Python version, known limitations and any changes to data requirements in the release notes. Inspect the archive for private files before publishing.

## Launch copy for community channels

**For developers**

What happens when you add an underline to a Nuer vowel? Try i and i̱ in Dayom Lab’s [interactive tokenizer](https://dayom-nuer-gpt.duol-daniel-3746.chatgpt.site). Compare the token IDs, then trace them through our [Python implementation](https://github.com/21Bhang/Dayom_Lab1/blob/main/nuer_bpe.py). We welcome tests for punctuation and keyboard input.

**For language and AI communities**

Do you read Thok Naath? Dayom Lab is testing a small experimental Nuer language model. [Compare three recorded replies from two versions](https://dayom-nuer-gpt.duol-daniel-3746.chatgpt.site) and see which sounds more natural. If a letter displays incorrectly, [report it here](https://github.com/21Bhang/Dayom_Lab1/issues) using an invented example. Please leave private conversations out of public reports.
