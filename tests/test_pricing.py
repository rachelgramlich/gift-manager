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


def test_resolve_price_manual_wins_and_rounds() -> None:
    from gift_manager.pricing import resolve_price

    boom = lambda _u: 1 / 0  # noqa: E731 - must not be called
    assert resolve_price("https://x.test", typed="$24.60", lookup=boom) == 25.0
    # Typed value overrides the stored price even when the link is unchanged.
    got = resolve_price(
        "https://x.test", old_link="https://x.test", old_price=40.0, typed="30", lookup=boom
    )
    assert got == 30.0
    # No link: a typed price is still kept.
    assert resolve_price("", typed="12") == 12.0


def test_resolve_price_auto_and_keep() -> None:
    from gift_manager.pricing import resolve_price

    assert resolve_price("https://x.test", lookup=lambda _u: 9.0) == 9.0
    # Unchanged link and untouched price field: keep, no new lookup.
    kept = resolve_price(
        "https://x.test",
        old_link="https://x.test",
        old_price=40.0,
        typed="40",
        lookup=lambda _u: 1 / 0,
    )
    assert kept == 40.0
    # Link changed, price field left alone: look up the new link.
    new = resolve_price(
        "https://y.test",
        old_link="https://x.test",
        old_price=40.0,
        typed="40",
        lookup=lambda _u: 7.0,
    )
    assert new == 7.0
    assert resolve_price("", old_link="https://x.test", old_price=40.0) is None
