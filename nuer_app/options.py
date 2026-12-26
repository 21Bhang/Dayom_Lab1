FIELDS = {"model", "messages", "temperature", "max_tokens"}
from .config import DEFAULT_LIMIT, MODELS
def request(data):
    if not isinstance(data, dict):
        raise ValueError("Expected an object")
    return data
