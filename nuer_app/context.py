from sft_format import encode, turn_ids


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
    validate(turns)
    check_text(turns)
    offset = len(turns) - 1
    latest = attempt(tok, turns[offset:], available)
    if latest is None:
        raise ValueError("Shorten the latest message or lower the reply limit.")
    # Only contiguous pairs can precede the latest prompt. Stop at the first
    # pair that would overflow, without re-encoding any newer turns.
    parts = [latest]
    remaining = available - len(latest)
    while offset:
        pair = turn_ids(tok, turns[offset - 2], "user")
        pair.extend(turn_ids(tok, turns[offset - 1], "assistant"))
        if len(pair) > remaining:
            break
        parts.append(pair)
        remaining -= len(pair)
        offset -= 2
    return [token for part in reversed(parts) for token in part], offset


def usage(ids, offset):
    return {"prompt_tokens": len(ids), "omitted_messages": offset}


def check_text(turns):
    if any(not isinstance(t, str) or not t.strip() for t in turns):
        raise ValueError("Empty message")


def pack(tok, turns, context, limit):
    ids, offset = fit(tok, turns, budget(context, limit))
    return ids, usage(ids, offset)
