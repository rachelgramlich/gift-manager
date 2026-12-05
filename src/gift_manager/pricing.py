"""Best-effort price lookup for a product link (no API keys; reads the page's own metadata)."""

from __future__ import annotations

import ipaddress
import json
import re
import socket
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlparse

import requests

_TIMEOUT = 6
_MAX_BYTES = 1_500_000
_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; GiftManager/1.0)", "Accept": "text/html"}
_PRICE_META = {"product:price:amount", "og:price:amount", "twitter:data1"}


def _public_http_url(url: str) -> bool:
    """Only fetch http(s) URLs that resolve to public addresses."""
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    try:
        infos = socket.getaddrinfo(parts.hostname, None)
    except OSError:
        return False
    return all(ipaddress.ip_address(i[4][0]).is_global for i in infos)


def parse_amount(text: Any) -> float | None:
    """'$1,299.99' / '1299.99' / '1.299,99' -> float. None if there isn't a positive number."""
    m = re.search(r"\d[\d.,\s]*", str(text))
    if not m:
        return None
    raw = m.group(0).strip().replace(" ", "")
    if "," in raw and "." in raw:
        decimal = "," if raw.rfind(",") > raw.rfind(".") else "."
        raw = raw.replace("." if decimal == "," else ",", "").replace(decimal, ".")
    elif "," in raw:
        head, _, tail = raw.rpartition(",")
        raw = f"{head.replace(',', '')}.{tail}" if len(tail) == 2 else raw.replace(",", "")
    try:
        value = float(raw)
    except ValueError:
        return None
    return value if value > 0 else None


class _Scan(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.meta: list[str] = []
        self.jsonld: list[str] = []
        self._in_ld = False
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: v or "" for k, v in attrs}
        if tag == "meta":
            key = (a.get("property") or a.get("name") or a.get("itemprop") or "").lower()
            if key in _PRICE_META or key == "price":
                self.meta.append(a.get("content", ""))
        elif tag == "script" and a.get("type") == "application/ld+json":
            self._in_ld, self._buf = True, []

    def handle_data(self, data: str) -> None:
        if self._in_ld:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._in_ld:
            self._in_ld = False
            self.jsonld.append("".join(self._buf))


def _offer_prices(node: Any) -> list[float]:
    found: list[float] = []
    if isinstance(node, list):
        for n in node:
            found += _offer_prices(n)
    elif isinstance(node, dict):
        for key in ("price", "lowPrice"):
            if key in node:
                v = parse_amount(node[key])
                if v is not None:
                    found.append(v)
        for v in node.values():
            if isinstance(v, (dict, list)):
                found += _offer_prices(v)
    return found


def price_from_html(html: str) -> float | None:
    scan = _Scan()
    try:
        scan.feed(html)
    except Exception:  # noqa: BLE001 - malformed pages are normal
        pass
    for blob in scan.jsonld:
        try:
            prices = _offer_prices(json.loads(blob))
        except ValueError:
            continue
        if prices:
            return prices[0]
    for content in scan.meta:
        v = parse_amount(content)
        if v is not None:
            return v
    return None


def fetch_price(url: str) -> float | None:
    """Price at `url` rounded to whole dollars, or None (blocked, no price, timeout)."""
    url = url.strip()
    if not url or not _public_http_url(url):
        return None
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=_TIMEOUT, stream=True)
        if resp.status_code >= 400 or not _public_http_url(resp.url):
            return None
        body = resp.raw.read(_MAX_BYTES, decode_content=True)
        price = price_from_html(body.decode(resp.encoding or "utf-8", errors="replace"))
        return float(round(price)) if price is not None else None
    except requests.RequestException:
        return None


def resolve_price(
    link: str,
    *,
    old_link: str = "",
    old_price: float | None = None,
    typed: str = "",
    lookup=fetch_price,
) -> float | None:
    """Price to save: one typed in the form wins; else keep it if the link is unchanged;
    else look it up from the link. Always whole dollars."""
    manual = parse_amount(typed)
    if manual is not None and (old_price is None or round(manual) != round(old_price)):
        return float(round(manual))
    if not link:
        return float(round(manual)) if manual is not None else None
    if link == old_link and old_price is not None:
        return old_price
    return lookup(link)
