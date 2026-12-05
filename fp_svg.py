"""Shared helpers to write SVG output with full precision.

inkex writes transforms and path data with 6 significant digits. Near a
coordinate of 2000 that gives an error of about 0.01. All output code in this
extension writes numbers through these helpers instead.
"""

import math
import re
from copy import deepcopy

import inkex

# A reference such as url(#id), url('#id') or url( #id ) in a property value.
URL_RE = re.compile(r"url\(\s*['\"]?#([^)'\"\s]+)")

# Inheritable painting properties and their initial values. Tile content copies
# move to a new parent, so a group with these values stops inheritance from the
# target and its ancestors.
RESET_STYLE = {
    "fill": "black",
    "fill-opacity": "1",
    "fill-rule": "nonzero",
    "stroke": "none",
    "stroke-width": "1",
    "stroke-opacity": "1",
    "stroke-linecap": "butt",
    "stroke-linejoin": "miter",
    "stroke-miterlimit": "4",
    "stroke-dasharray": "none",
    "stroke-dashoffset": "0",
    "marker-start": "none",
    "marker-mid": "none",
    "marker-end": "none",
    "paint-order": "normal",
    "clip-rule": "nonzero",
    "color": "black",
    "visibility": "visible",
}


# Containers whose content does not render directly.
NON_RENDERED = {
    "defs",
    "clipPath",
    "mask",
    "marker",
    "pattern",
    "symbol",
    "metadata",
    "title",
    "desc",
    "style",
    "script",
}


def rendered(elem):
    """Yield elem and its descendants, but not comments and not the content of
    containers that do not render, such as defs or clipPath."""
    if not isinstance(elem.tag, str) or elem.TAG in NON_RENDERED:
        return
    yield elem
    for child in elem:
        yield from rendered(child)


def up_to(elem, top) -> list:
    """Return elem and its ancestors up to top, with top."""
    nodes = [elem]
    while nodes[-1] is not top and nodes[-1].getparent() is not None:
        nodes.append(nodes[-1].getparent())
    return nodes


def num(value: float) -> str:
    text = f"{value:.12g}"
    return "0" if text == "-0" else text


def box_path(x0: float, y0: float, x1: float, y1: float) -> str:
    """Return the path data of the box from (x0, y0) to (x1, y1)."""
    return f"M {num(x0)} {num(y0)} H {num(x1)} V {num(y1)} H {num(x0)} Z"


def opacity_value(opacity) -> float:
    """Return the opacity value as a number in the range 0 to 1, as a renderer uses
    it. A value that is not a number, such as "nan" or "abc", gives 1."""
    text = str(opacity).strip()
    try:
        value = float(text[:-1]) / 100 if text.endswith("%") else float(text)
    except ValueError:
        return 1.0
    return 1.0 if math.isnan(value) else min(max(value, 0.0), 1.0)


def below_one(opacity) -> bool:
    """Return True when the opacity value is below 1."""
    return opacity_value(opacity) < 1


def fmt_transform(transform: inkex.Transform) -> str | None:
    """Return the transform as a full-precision matrix, or None for the identity."""
    # Not "if not transform": inkex compares with the identity at a tolerance of 1e-5.
    if tuple(transform.to_hexad()) == (1, 0, 0, 1, 0, 0):
        return None
    return "matrix(" + " ".join(num(v) for v in transform.to_hexad()) + ")"


def fmt_path(path) -> str:
    """Return the path data with full precision."""
    return " ".join(" ".join([cmd.letter, *(num(a) for a in cmd.args)]) for cmd in inkex.Path(path))


def set_raw(elem, name: str, value: str | None):
    """Set or remove an attribute without the inkex conversion (which rounds)."""
    if value is None:
        elem.attrib.pop(name, None)
    else:
        elem.attrib[name] = value


def take_props(elem, initials: dict) -> dict:
    """Remove the properties in initials from elem and return their values as text.

    The values come from the full cascade: stylesheet rules, the style attribute
    and presentation attributes. A stylesheet rule stays in the document, so
    elem gets the initial value in its style attribute to stop the rule."""
    cascaded = inkex.Style.cascaded_style(elem)
    taken = {name: cascaded.get(name) for name in initials if name in cascaded}
    # inkex Style.pop() does not return the value, so this uses del.
    style = elem.style
    for name in taken:
        elem.attrib.pop(name, None)
        if name in style:
            del style[name]
    elem.style = style
    still = inkex.Style.cascaded_style(elem)
    set_props(elem, {name: initials[name] for name in taken if name in still})
    return taken


def set_props(elem, values: dict):
    """Set the properties in values (as text) in the style attribute of elem.

    inkex Style item assignment rejects some text values, for example an opacity,
    so this makes a new Style from text."""
    if not values:
        return
    style = elem.style
    elem.style = inkex.Style({**{k: style.get(k) for k in style}, **values})
    for name in values:
        elem.attrib.pop(name, None)  # a presentation attribute must not stay


def url_id(value) -> str | None:
    """Return the id in a value like url(#id), or None."""
    match = URL_RE.match(str(value).strip())
    return match[1] if match else None


def renamed_copy(elem, suffix: str):
    """Return a copy of elem in which each id becomes ID-suffix (or a free id with
    that prefix). References inside the copy, url(#id) and href, change to the
    new ids, so the copy refers to its own parts."""
    elem.get_id()  # the copy needs an id for ID-suffix
    copy = deepcopy(elem)
    names = {}
    for node in copy.iter():
        if isinstance(node.tag, str) and (old := node.get("id")):
            names[old] = unique_id(elem.root, f"{old}-{suffix}")
            node.set("id", names[old])

    def rename(match):
        new = names.get(match[1], match[1])
        return match[0][: match.start(1) - match.start(0)] + new

    for node in copy.iter():
        if not isinstance(node.tag, str):
            continue
        for name, value in node.attrib.items():
            if name.endswith("href") and value[1:] in names and value.startswith("#"):
                node.attrib[name] = f"#{names[value[1:]]}"
            elif "url(" in value:
                node.attrib[name] = URL_RE.sub(rename, value)
    return copy


def unique_id(svg, wanted: str) -> str:
    """Return wanted if no element uses it, else a free id with wanted as prefix."""
    return wanted if svg.getElementById(wanted) is None else svg.get_unique_id(wanted + "-")
