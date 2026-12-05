"""Tests for the effects of targets (clip, mask, filter), hidden originals and
the cleanup of the definitions that only flattened targets used."""

from conftest import load
from test_flatten import flatten

DOTS = (
    '<pattern id="p" patternUnits="userSpaceOnUse" width="10" height="10">'
    '<rect width="5" height="5" fill="#06c"/></pattern>'
)


def write(tmp_path, defs: str, body: str) -> str:
    path = tmp_path / "doc.svg"
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="100" height="100" viewBox="0 0 100 100"><defs>{DOTS}{defs}</defs>{body}</svg>'
    )
    return str(path)


def test_hidden_original_in_switch_comes_after_output(tmp_path):
    # A <switch> renders its first child. The output group must be that child.
    path = write(
        tmp_path,
        "",
        '<switch id="s"><rect id="r" class="target" width="50" height="50" '
        'fill="url(#p)"/></switch>',
    )
    switch = load(flatten(path, "--keep_original=true")).getElementById("s")
    assert [c.get("id") for c in switch] == ["r-flat", "r-original"]


def test_effect_copy_keeps_its_internal_references(tmp_path):
    mask = (
        '<mask id="m" maskContentUnits="objectBoundingBox">'
        '<linearGradient id="g"><stop offset="0" stop-color="#fff"/></linearGradient>'
        '<linearGradient id="h" xlink:href="#g" x2="0.5"/>'
        '<rect width="1" height="1" fill="url(#h)"/></mask>'
    )
    path = write(
        tmp_path,
        mask,
        '<rect id="r" class="target" width="50" height="50" fill="url(#p)" mask="url(#m)"/>',
    )
    doc = load(flatten(path))
    # The content of the copy is in a wrapper group with the box transform.
    gradient, linked, rect = doc.getElementById("m-flat")[0]
    assert gradient.get("id") == "g-flat"
    assert linked.get("xlink:href") == "#g-flat"
    assert rect.get("fill") == "url(#h-flat)"
    assert doc.getElementById("g") is None  # the original mask is unused, so it goes


def test_bounding_box_effect_on_box_with_no_area_hides_output(tmp_path):
    # A filter in objectBoundingBox units on a box with no area disables rendering.
    path = write(
        tmp_path,
        '<filter id="f"><feGaussianBlur stdDeviation="1"/></filter>',
        '<path id="l" class="target" d="M 10 50 H 90" '
        'style="stroke:url(#p);stroke-width:10;filter:url(#f)"/>',
    )
    group = load(flatten(path)).getElementById("l-flat")
    assert group.style.get("display") == "none"


def test_effect_copy_follows_href_chain(tmp_path):
    filters = (
        '<filter id="base" x="0" y="0" width="1" height="1">'
        '<feGaussianBlur stdDeviation="1"/></filter>'
        '<filter id="f" xlink:href="#base"/>'
    )
    path = write(
        tmp_path,
        filters,
        '<rect id="r" class="target" x="10" y="20" width="50" '
        'height="40" fill="url(#p)" filter="url(#f)"/>',
    )
    copy = load(flatten(path)).getElementById("f-flat")
    # The region comes from #base: the box itself, not the default -10% / 120%.
    assert [copy.get(n) for n in ("x", "y", "width", "height")] == ["10", "20", "50", "40"]
    assert copy.get("xlink:href") is None
    assert copy[0].TAG == "feGaussianBlur"


def flat_effect(tmp_path, defs: str, prop: str, effect_id: str):
    """Flatten a rect at x 10..60, y 20..60 with prop="url(#effect_id)".
    Return the copy of the effect."""
    body = (
        '<rect id="r" class="target" x="10" y="20" width="50" height="40" '
        f'fill="url(#p)" {prop}="url(#{effect_id})"/>'
    )
    return load(flatten(write(tmp_path, defs, body))).getElementById(f"{effect_id}-flat")


def test_effect_copy_ignores_circular_href(tmp_path):
    filters = (
        '<filter id="f" xlink:href="#g"><feGaussianBlur stdDeviation="1"/></filter>'
        '<filter id="g" xlink:href="#f"/>'
    )
    copy = flat_effect(tmp_path, filters, "filter", "f")
    assert copy.get("xlink:href") is None
    assert [c.TAG for c in copy] == ["feGaussianBlur"]


def test_effect_copy_bad_region_value_gives_default(tmp_path):
    # The defaults are -10% for x and y, 120% for width and height.
    copy = flat_effect(
        tmp_path,
        '<filter id="f" x="abc"><feGaussianBlur stdDeviation="1"/></filter>',
        "filter",
        "f",
    )
    assert [copy.get(n) for n in ("x", "y", "width", "height")] == ["5", "16", "60", "48"]


def test_effect_copy_of_empty_clip_stays_empty(tmp_path):
    # An empty clipPath clips all of the element away.
    clip = '<clipPath id="c" clipPathUnits="objectBoundingBox"/>'
    copy = flat_effect(tmp_path, clip, "clip-path", "c")
    assert copy.TAG == "clipPath"
    assert len(copy) == 0


def test_note_for_filter_primitive_units(tmp_path, capsys):
    path = write(
        tmp_path,
        '<filter id="f" primitiveUnits="objectBoundingBox">'
        '<feGaussianBlur stdDeviation="0.05"/></filter>',
        '<rect id="r" class="target" width="50" height="50" fill="url(#p)" filter="url(#f)"/>',
    )
    flatten(path)
    assert "Note for #r: the filter uses primitiveUnits=objectBoundingBox" in (
        capsys.readouterr().err
    )


INNER = (
    '<clipPath id="inner"><circle cx="2" cy="2" r="2"/></clipPath>'
    '<pattern id="q" patternUnits="userSpaceOnUse" width="10" height="10">'
    '<rect width="5" height="5" clip-path="url(#inner)"/></pattern>'
)


def test_cleanup_removes_replaced_effect(tmp_path):
    defs = (
        '<clipPath id="round" clipPathUnits="objectBoundingBox">'
        '<circle cx="0.5" cy="0.5" r="0.5"/></clipPath>'
    )
    path = write(
        tmp_path,
        defs,
        '<rect id="r" class="target" width="50" height="50" '
        'fill="url(#p)" clip-path="url(#round)"/>',
    )
    doc = load(flatten(path))
    assert doc.getElementById("round") is None
    assert doc.getElementById("round-flat") is not None


def test_cleanup_removes_defs_that_only_removed_pattern_used(tmp_path):
    # The stroke paints nothing, so no tile copy refers to #inner.
    path = write(
        tmp_path,
        INNER,
        '<rect id="r" class="target" width="50" height="50" '
        'style="fill:none;stroke:url(#q);stroke-width:0"/>',
    )
    doc = load(flatten(path))
    assert doc.getElementById("q") is None
    assert doc.getElementById("inner") is None
    assert doc.getElementById("p") is not None  # an unrelated pattern stays


def test_cleanup_keeps_defs_that_tile_copies_use(tmp_path):
    path = write(
        tmp_path, INNER, '<rect id="r" class="target" width="50" height="50" fill="url(#q)"/>'
    )
    doc = load(flatten(path))
    assert doc.getElementById("q") is None
    assert doc.getElementById("inner") is not None
