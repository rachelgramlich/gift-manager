from __future__ import annotations

from gift_manager.domain.asklist import (
    AskOptions,
    asked_ids,
    clean_link,
    format_list,
    format_list_html,
    intro_line,
    matching_ideas,
    sections,
    wish_owners,
)
from gift_manager.models import Idea, Occasion, Person

ME = Person("me", "Me", is_self=True)
US = Person("us", "Me & Sam", is_group=True, member_ids=("me", "sam"))
OTHER = Person("oth", "Sam's list", is_group=True, member_ids=("sam",))
SAM = Person("sam", "Sam")
MOM = Person("mom", "Mom")
DAD = Person("dad", "Dad")
SMITHS = Person("smiths", "The Smiths", is_group=True, member_ids=("mom", "dad"))
PEOPLE = [ME, US, OTHER, SAM, MOM, DAD, SMITHS]
XMAS = Occasion("x", "Christmas", "fixed", month=12, day=25)


def test_wish_owners_are_me_and_my_groups() -> None:
    assert [p.name for p in wish_owners(PEOPLE)] == ["Me", "Me & Sam"]


def test_picking_a_group_adds_its_members() -> None:
    assert asked_ids(["smiths"], PEOPLE) == {"smiths", "mom", "dad"}
    assert asked_ids(["mom"], PEOPLE) == {"mom"}


def test_matches_asked_people_and_group_members_and_skips_bought() -> None:
    ideas = [
        Idea("1", "Socks", "me", ask_from_person_ids=("mom",)),
        Idea("2", "Oven", "me", ask_from_person_ids=("dad",)),
        Idea("3", "Kindle", "me", ask_from_person_ids=("sam",)),
        Idea("4", "Bought", "me", purchased=True, ask_from_person_ids=("mom",)),
        Idea("5", "Elsewhere", "sam", ask_from_person_ids=("mom",)),
        Idea("6", "Nobody", "me"),
    ]
    got = matching_ideas(ideas, PEOPLE, asking=["smiths"], wishes_for=["me"])
    assert sorted(i.title for i in got) == ["Oven", "Socks"]
    got = matching_ideas(ideas, PEOPLE, asking=["mom"], wishes_for=["me"], include_unassigned=True)
    assert sorted(i.title for i in got) == ["Nobody", "Socks"]


def test_occasion_filter_keeps_untagged_and_matching() -> None:
    ideas = [
        Idea("1", "Any", "me", ask_from_person_ids=("mom",)),
        Idea("2", "Xmas", "me", occasion_id="x", ask_from_person_ids=("mom",)),
        Idea("3", "Bday", "me", occasion_id="b", ask_from_person_ids=("mom",)),
    ]
    got = matching_ideas(ideas, PEOPLE, asking=["mom"], wishes_for=["me"], occasion_id="x")
    assert sorted(i.title for i in got) == ["Any", "Xmas"]


def test_format_list_matches_the_mockup() -> None:
    ideas = [
        Idea("1", "Cozy wool socks", "me", notes="Size M", link="https://e.test/s", price=24),
        Idea("2", "Pottery class gift card", "me"),
    ]
    text = format_list(intro_line(XMAS, group=False), [(None, ideas)], AskOptions())
    assert text == (
        "Here are a few ideas for me this Christmas:\n\n"
        "• Cozy wool socks ($24)\nSize M\nhttps://e.test/s\n\n"
        "• Pottery class gift card"
    )


def test_options_hide_fields_and_intro_can_be_empty() -> None:
    idea = Idea("1", "Socks", "me", notes="n", link="https://l", price=9.5)
    off = AskOptions(notes=False, prices=False, links=False)
    assert format_list("", [(None, [idea])], off) == "• Socks"
    assert intro_line(None, group=True) == "Here are a few ideas for us:"


def test_clean_link_drops_tracking_but_keeps_product_options() -> None:
    url = (
        "https://www.quince.com/women/cardigan?color=sapphire-blue&size=l&utm_campaign=A+B"
        "&fb_ad=1&utm_term=x&fbclid=PAZn&aem_x=y&media_type=image&utm_source=ig#reviews"
    )
    assert (
        clean_link(url)
        == "https://www.quince.com/women/cardigan?color=sapphire-blue&size=l#reviews"
    )
    assert clean_link("https://e.test/p?utm_source=ig&fbclid=1") == "https://e.test/p"
    assert clean_link("https://e.test/p?v=2") == "https://e.test/p?v=2"
    assert clean_link("https://e.test/p") == "https://e.test/p"


def test_html_list_links_item_names_in_a_bulleted_list() -> None:
    ideas = [
        Idea(
            "1",
            "Socks & <more>",
            "me",
            notes="Size M",
            link="https://e.test/s?color=red&utm_source=x",
            price=24,
        ),
        Idea("2", "Mug", "me", link="javascript:alert(1)"),
    ]
    got = format_list_html("Ideas:", [(None, ideas)], AskOptions())
    assert got == (
        "<p>Ideas:</p><ul>"
        '<li><a href="https://e.test/s?color=red">Socks &amp; &lt;more&gt;</a> ($24)<br>Size M</li>'
        "<li>Mug</li></ul>"
    )


def test_html_list_respects_options() -> None:
    idea = Idea("1", "Socks", "me", notes="n", link="https://l", price=9.5)
    off = AskOptions(notes=False, prices=False, links=False)
    assert format_list_html("", [(None, [idea])], off) == "<ul><li>Socks</li></ul>"


def test_sections_label_each_wish_list_only_when_there_are_several() -> None:
    mine = Idea("1", "Socks", "me")
    ours = Idea("2", "Fondue set", "us")
    owners = [ME, US]
    assert sections([ours, mine], owners) == [("Me", [mine]), ("Me & Sam", [ours])]
    assert sections([mine], owners) == [(None, [mine])]
    assert sections([], owners) == []


def test_grouped_output_has_a_heading_per_wish_list() -> None:
    mine = Idea("1", "Socks", "me")
    ours = Idea("2", "Fondue set", "us", link="https://e.test/f")
    groups = sections([mine, ours], [ME, US])
    assert format_list("Hi:", groups, AskOptions()) == (
        "Hi:\n\nMe\n\n• Socks\n\nMe & Sam\n\n• Fondue set\nhttps://e.test/f"
    )
    assert format_list_html("", groups, AskOptions()) == (
        "<p><b>Me</b></p><ul><li>Socks</li></ul>"
        '<p><b>Me &amp; Sam</b></p><ul><li><a href="https://e.test/f">Fondue set</a></li></ul>'
    )
