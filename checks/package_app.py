from pathlib import Path
from zipfile import ZipFile
from nuer_app.config import ROOT
from nuer_app.weights import verify
CORE = ["model.py","gpt_io.py","nuer_bpe.py","sft_format.py","studio_chat.py","chat_sft.py"]
SUPPORT = ["requirements-gpt.txt","data/nus/tokenizer.json"]
BACK = ["nuer_app/"+s+".py" for s in "config messages options context weights decode service routes http main".split()]
WEB = ["nuer_app/web/"+s for s in "app.js api.js composer.js export.js preferences.js render.js state.js index.html style.css".split()]
GUIDES = ["NUER_CHAT.md","nuer_app/API.md"]
