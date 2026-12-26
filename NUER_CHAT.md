# Dayom Nuer Chat

A local frontend and HTTP backend for the existing Nuer GPT v4 and v5
checkpoints. This release integrates the models without changing weights.
## Installation

Use the complete private archive. Extract the entire ZIP. For a source
checkout also supply runs/v4/best.pt and runs/v5/best.pt from the original
private releases. Never commit the weights.
Use Python 3.12. In the extracted folder run

    python -m pip install -r requirements-gpt.txt
