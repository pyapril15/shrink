"""Base-62 short-code encoding. Pure functions, no dependencies."""
import string

ALPHABET = string.digits + string.ascii_letters  # 62 chars: 0-9, a-z, A-Z
CODE_OFFSET = 1_000_000  # first codes start at ~4 chars instead of 1


def encode_base62(number: int) -> str:
    """Encode a positive integer as a base-62 string. Unique inputs give unique outputs."""
    if number == 0:
        return ALPHABET[0]
    chars: list[str] = []
    while number:
        number, rem = divmod(number, 62)
        chars.append(ALPHABET[rem])
    return "".join(reversed(chars))
