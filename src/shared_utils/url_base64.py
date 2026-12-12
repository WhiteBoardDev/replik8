import base64


def to_base64_url(text: str) -> str:
    text_bytes = text.encode("utf-8")
    encoded_bytes = base64.urlsafe_b64encode(text_bytes)
    return encoded_bytes.decode("utf-8").rstrip("=")


def from_base64_url(encoded_text: str) -> str:
    encoded_bytes = encoded_text.encode("utf-8")
    padding = len(encoded_bytes) % 4
    if padding:
        encoded_bytes += b"=" * (4 - padding)
    return base64.urlsafe_b64decode(encoded_bytes).decode("utf-8")
