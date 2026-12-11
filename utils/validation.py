"""Shared helpers for safely parsing untrusted query/form values."""


def parse_int(value, default=None):
    """Return int(value) for a plain integer string, else default.

    Accepts ints and digit strings (optionally signed). Anything else,
    including floats-as-strings and junk like "abc", yields default so
    callers can show an empty result (web) or a 400 (API) instead of a 500.
    """
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    text = str(value).strip()
    if text.lstrip("-").isdigit():
        try:
            return int(text)
        except ValueError:
            return default
    return default
