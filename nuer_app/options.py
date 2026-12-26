FIELDS = {"model", "messages", "temperature", "max_tokens"}
from .config import DEFAULT_LIMIT, MODELS


def request(data):
    if not isinstance(data, dict):
        raise ValueError("Expected an object")
    return data


def known(data):
    if set(request(data)) - FIELDS:
        raise ValueError("Unknown parameter")
    return data


def model(name):
    if name not in MODELS:
        raise ValueError("Choose v4 or v5")
    return name


def integer(n):
    if type(n) is not int:
        raise ValueError("Integer token count required")
    return n


def limit(n):
    if not 1 <= integer(n) <= 96:
        raise ValueError("Use 1–96 output tokens")
    return n


def temperature(n):
    if type(n) not in (float, int) or not 0 <= n <= 1:
        raise ValueError("Use a temperature between 0 and 1")
    return float(n)


def sampling(data):
    return limit(data.get("max_tokens", DEFAULT_LIMIT)), temperature(
        data.get("temperature", 0)
    )


def parse(data):
    known(data)
    return model(data.get("model", "v4")), *sampling(data)
