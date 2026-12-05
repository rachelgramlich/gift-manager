from __future__ import annotations

from gift_manager.pricing import _public_http_url, fetch_price, parse_amount, price_from_html


def test_parse_amount() -> None:
    assert parse_amount("$1,299.99") == 1299.99
    assert parse_amount("49") == 49.0
    assert parse_amount("1.299,99 €") == 1299.99
    assert parse_amount("12,50") == 12.5
    assert parse_amount("free") is None
    assert parse_amount("0") is None


def test_price_from_json_ld() -> None:
    html = (
        '<script type="application/ld+json">{"@type":"Product","offers":'
        '{"@type":"Offer","price":"34.50","priceCurrency":"USD"}}</script>'
    )
    assert price_from_html(html) == 34.5


def test_price_from_meta() -> None:
    html = '<meta property="og:price:amount" content="19.99">'
    assert price_from_html(html) == 19.99


def test_no_price() -> None:
    assert price_from_html("<html><body>hello</body></html>") is None


def test_refuses_private_and_non_http() -> None:
    assert not _public_http_url("file:///etc/passwd")
    assert not _public_http_url("http://127.0.0.1/")
    assert fetch_price("http://localhost:8080/x") is None
    assert fetch_price("") is None
