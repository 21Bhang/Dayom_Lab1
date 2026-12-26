from sft_format import encode
def budget(context, limit):
    if not 0 < limit < context:
        raise ValueError("Invalid output reservation")
    return context-limit
def validate(turns):
    if not turns or len(turns) % 2 == 0:
        raise ValueError("Expected a final user turn")
