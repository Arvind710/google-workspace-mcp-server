"""Turn a small Markdown subset into Google Docs batchUpdate requests.

Supported, one construct per line:
    # Heading 1          ## Heading 2          ### Heading 3
    - bullet / * bullet  1. numbered item
    > quote              (indented, italic, grey left border)
    ---                  (a divider: an empty paragraph with a bottom border)
    **bold**, *italic* and [text](https://link) inline
Blank lines are dropped: Docs paragraph spacing replaces them.

Docs indexes text in UTF-16 code units, so every offset here is counted that way.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_INLINE = re.compile(r"\*\*(.+?)\*\*|\*(.+?)\*|\[([^\]]+)\]\((https?://[^)\s]+)\)")
_NUMBERED = re.compile(r"^\d+\.\s+")
# Paragraph borders take an OptionalColor, hence the double "color".
_GREY = {"color": {"color": {"rgbColor": {"red": 0.8, "green": 0.8, "blue": 0.8}}}}


def _u16(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2


@dataclass
class _Para:
    text: str
    kind: str = "normal"  # normal | h1 | h2 | h3 | bullet | numbered | quote | rule
    bold: list[tuple[int, int]] = field(default_factory=list)
    italic: list[tuple[int, int]] = field(default_factory=list)
    links: list[tuple[int, int, str]] = field(default_factory=list)


def _parse_inline(raw: str):
    """Strip **, * and [](...) markers; return text plus bold, italic and link
    ranges (UTF-16, relative to the paragraph)."""
    out, bold, italic, links, pos = [], [], [], [], 0
    for m in _INLINE.finditer(raw):
        out.append(raw[pos:m.start()])
        start = _u16("".join(out))
        bold_t, italic_t, link_t, url = m.groups()
        inner = bold_t or italic_t or link_t
        out.append(inner)
        end = start + _u16(inner)
        if bold_t is not None:
            bold.append((start, end))
        elif italic_t is not None:
            italic.append((start, end))
        else:
            links.append((start, end, url))
        pos = m.end()
    out.append(raw[pos:])
    return "".join(out), bold, italic, links


def parse(markdown: str) -> list[_Para]:
    paras = []
    for line in markdown.splitlines():
        s = line.strip()
        if not s:
            continue
        if re.fullmatch(r"-{3,}|={3,}|\*{3,}", s):
            paras.append(_Para("", "rule"))
            continue
        kind = "normal"
        for prefix, k in (("### ", "h3"), ("## ", "h2"), ("# ", "h1"), ("> ", "quote"), ("- ", "bullet"), ("* ", "bullet")):
            if s.startswith(prefix):
                kind, s = k, s[len(prefix):]
                break
        else:
            if _NUMBERED.match(s):
                kind, s = "numbered", _NUMBERED.sub("", s, count=1)
        text, bold, italic, links = _parse_inline(s)
        paras.append(_Para(text, kind, bold, italic, links))
    return paras


_NAMED = {"h1": "HEADING_1", "h2": "HEADING_2", "h3": "HEADING_3"}


def to_requests(markdown: str, index: int) -> list[dict]:
    """Requests that insert `markdown`, formatted, at `index` of the document body."""
    paras = parse(markdown)
    if not paras:
        return []
    text = "".join(p.text + "\n" for p in paras)
    reqs: list[dict] = [{"insertText": {"location": {"index": index}, "text": text}}]
    total = _u16(text)

    # Reset inherited styling so the new block never picks up its neighbour's look.
    reqs.append({"updateTextStyle": {
        "range": {"startIndex": index, "endIndex": index + total},
        "textStyle": {}, "fields": "bold,italic,foregroundColor,link"}})
    reqs.append({"deleteParagraphBullets": {"range": {"startIndex": index, "endIndex": index + total}}})

    pos = index
    list_runs: list[tuple[str, int, int]] = []
    for p in paras:
        start, end = pos, pos + _u16(p.text) + 1  # +1 for the newline
        style: dict = {"namedStyleType": _NAMED.get(p.kind, "NORMAL_TEXT")}
        fields = ["namedStyleType"]
        if p.kind == "quote":
            # indentFirstLine is absolute, so it must match indentStart for a one-line quote
            style.update({
                "indentStart": {"magnitude": 18, "unit": "PT"},
                "indentFirstLine": {"magnitude": 18, "unit": "PT"},
                "spaceBelow": {"magnitude": 6, "unit": "PT"},
                "borderLeft": {**_GREY, "width": {"magnitude": 3, "unit": "PT"},
                               "padding": {"magnitude": 8, "unit": "PT"}, "dashStyle": "SOLID"},
            })
            fields += ["indentStart", "indentFirstLine", "spaceBelow", "borderLeft"]
            if p.text:  # whole-quote italics, applied after the paragraph style (which resets text style)
                p.italic = [(0, _u16(p.text))]
        elif p.kind == "rule":
            style["borderBottom"] = {**_GREY, "width": {"magnitude": 1, "unit": "PT"},
                                     "padding": {"magnitude": 6, "unit": "PT"}, "dashStyle": "SOLID"}
            fields.append("borderBottom")
        reqs.append({"updateParagraphStyle": {
            "range": {"startIndex": start, "endIndex": end},
            "paragraphStyle": style, "fields": ",".join(fields)}})
        for (a, b), key in [(r, "bold") for r in p.bold] + [(r, "italic") for r in p.italic]:
            reqs.append({"updateTextStyle": {
                "range": {"startIndex": start + a, "endIndex": start + b},
                "textStyle": {key: True}, "fields": key}})
        for a, b, url in p.links:
            reqs.append({"updateTextStyle": {
                "range": {"startIndex": start + a, "endIndex": start + b},
                "textStyle": {"link": {"url": url}}, "fields": "link"}})
        if p.kind in ("bullet", "numbered"):
            if list_runs and list_runs[-1][0] == p.kind and list_runs[-1][2] == start:
                list_runs[-1] = (p.kind, list_runs[-1][1], end)
            else:
                list_runs.append((p.kind, start, end))
        pos = end

    for kind, a, b in list_runs:
        reqs.append({"createParagraphBullets": {
            "range": {"startIndex": a, "endIndex": b},
            "bulletPreset": "NUMBERED_DECIMAL_ALPHA_ROMAN" if kind == "numbered" else "BULLET_DISC_CIRCLE_SQUARE"}})
    return reqs
