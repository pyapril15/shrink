"""URL validation rules applied before shortening."""
import ipaddress
from urllib.parse import urlparse

from app.core.config import BASE_URL

MAX_URL_LENGTH = 2048
_INTERNAL_SUFFIXES = (".local", ".localhost", ".internal", ".lan", ".home.arpa")


def validate_target_url(url: str) -> None:
    """Raise ValueError with a user-friendly message if the URL is not allowed."""
    if len(url) > MAX_URL_LENGTH:
        raise ValueError(f"URL too long (max {MAX_URL_LENGTH} characters)")

    parts = urlparse(url)
    host = (parts.hostname or "").rstrip(".")

    if not host:
        raise ValueError("URL has no hostname")

    if parts.scheme not in ("http", "https"):
        raise ValueError("Only http and https URLs are accepted")

    # Credentials in the URL look legitimate but route elsewhere (e.g. user:pass@evil.com)
    if parts.username or parts.password:
        raise ValueError("URLs with embedded credentials are not allowed")

    # Shortening our own domain creates redirect loops
    if host == (urlparse(BASE_URL).hostname or "").lower():
        raise ValueError("Cannot shorten a link pointing to this service")

    if host == "localhost" or host.endswith(_INTERNAL_SUFFIXES):
        raise ValueError("Links to localhost or internal addresses are not allowed")

    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return  # normal domain name: allowed

    # ::ffff:127.0.0.1 is IPv4-mapped — treat as the IPv4 address
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped

    if not ip.is_global:
        raise ValueError("Links to private or reserved IP addresses are not allowed")
