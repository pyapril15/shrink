"""Lightweight parsing of Referer and User-Agent headers for analytics.

Intentionally simple — no external library required.
"""
from urllib.parse import urlparse

_BOT_TOKENS = ("bot", "crawler", "spider", "preview", "curl", "wget", "python-requests", "headless")


def parse_referrer(referer: str | None) -> str:
    if not referer:
        return "Direct"
    host = urlparse(referer).netloc.lower().removeprefix("www.")
    return host[:100] or "Direct"


def parse_device(user_agent: str | None) -> str:
    ua = (user_agent or "").lower()
    if not ua or any(t in ua for t in _BOT_TOKENS):
        return "Bot"
    if "ipad" in ua or "tablet" in ua:
        return "Tablet"
    if "mobi" in ua or "android" in ua or "iphone" in ua:
        return "Mobile"
    return "Desktop"


def parse_browser(user_agent: str | None) -> str:
    ua = (user_agent or "").lower()
    # Order matters: Edge and Opera both include "Chrome", Chrome includes "Safari".
    if "edg/" in ua:
        return "Edge"
    if "opr/" in ua or "opera" in ua:
        return "Opera"
    if "firefox" in ua or "fxios" in ua:
        return "Firefox"
    if "chrome" in ua or "crios" in ua:
        return "Chrome"
    if "safari" in ua:
        return "Safari"
    return "Other"
