from sft_format import encode
def budget(context, limit):
    if not 0 < limit < context:
        raise ValueError("Invalid output reservation")
    return context-limit
