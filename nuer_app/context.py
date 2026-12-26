from sft_format import encode


def budget(context, limit):
    if not 0 < limit < context:
        raise ValueError("Invalid output reservation")
    return context - limit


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


def fit(tok, turns, available):
    for offset, suffix in candidates(turns):
        ids = attempt(tok, suffix, available)
        if ids is not None:
            return ids, offset
    raise ValueError("Shorten the latest message or lower the reply limit.")


def usage(ids, offset):
    return {"prompt_tokens": len(ids), "omitted_messages": offset}


def check_text(turns):
    if any(not isinstance(t, str) or not t.strip() for t in turns):
        raise ValueError("Empty message")


def pack(tok, turns, context, limit):
    check_text(turns)
    ids, offset = fit(tok, turns, budget(context, limit))
    return ids, usage(ids, offset)
