from sft_format import encode
def budget(context, limit):
    if not 0 < limit < context:
        raise ValueError("Invalid output reservation")
    return context-limit
def validate(turns):
    if not turns or len(turns) % 2 == 0:
        raise ValueError("Expected a final user turn")
def candidates(turns):
    validate(turns)
    for offset in range(0, len(turns), 2):
        yield offset, turns[offset:]
def prompt(tok, turns, available):
    return encode(tok, turns, available, prompt=True)
def attempt(tok, turns, available):
    try:
        return prompt(tok, turns, available)
    except ValueError as exc:
        if str(exc) != "Prompt exceeds context":
            raise
        return None
