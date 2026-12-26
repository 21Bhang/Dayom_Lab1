from . import messages, options, context
from .weights import describe
from .decode import decode
from threading import Lock
def assistant(text):
    return {"role": "assistant", "content": text}
def usage(prompt, count):
    return dict(prompt, completion_tokens=count, total_tokens=prompt["prompt_tokens"]+count)
