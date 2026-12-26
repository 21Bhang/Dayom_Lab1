from . import messages, options, context
from .weights import describe
from .decode import decode
from threading import Lock


def assistant(text):
    return {"role": "assistant", "content": text}


def usage(prompt, count):
    return dict(
        prompt, completion_tokens=count, total_tokens=prompt["prompt_tokens"] + count
    )


def response(name, prompt, result):
    text, count, reason = result
    return dict(
        model=name,
        message=assistant(text),
        usage=usage(prompt, count),
        finish_reason=reason,
    )


class Service:
    def __init__(self, models, generate=decode):
        self.models = models
        self.generate = generate
        self.lock = Lock()

    def catalog(self):
        return [describe(name, pair[0]) for name, pair in self.models.items()]

    def prepare(self, data):
        name, limit, temp = options.parse(data)
        turns = messages.parse(data.get("messages"))
        if name not in self.models:
            raise ValueError("Unavailable model")
        model, tok = self.models[name]
        ids, meta = context.pack(tok, turns, model.cfg.context, limit)
        return name, meta, (model, tok, ids, limit, temp)

    def complete(self, data):
        name, meta, args = self.prepare(data)
        with self.lock:
            return response(name, meta, self.generate(*args))
