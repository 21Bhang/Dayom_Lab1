from . import messages, options, context
from .weights import describe
from .decode import decode
from threading import Lock
def assistant(text):
    return {"role": "assistant", "content": text}
