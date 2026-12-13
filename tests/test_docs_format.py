from google_workspace_mcp.docs_format import parse, to_requests


def _by(reqs, key):
    return [r[key] for r in reqs if key in r]


def test_parse_kinds_and_strips_markers():
    paras = parse("# Title\n\n## Sub\n- **A**: x\n1. one\n> \"q\"\n---\nplain *it*")
    assert [p.kind for p in paras] == ["h1", "h2", "bullet", "numbered", "quote", "rule", "normal"]
    assert paras[2].text == "A: x" and paras[2].bold == [(0, 1)]
    assert paras[6].text == "plain it" and paras[6].italic == [(6, 8)]


def test_insert_text_has_no_markdown_and_offsets_line_up():
    reqs = to_requests("# T\n- **B** c\n1. d", 1)
    text = reqs[0]["insertText"]["text"]
    assert text == "T\nB c\nd\n" and "#" not in text and "**" not in text
    styles = _by(reqs, "updateParagraphStyle")
    assert styles[0]["range"] == {"startIndex": 1, "endIndex": 3}
    assert styles[0]["paragraphStyle"]["namedStyleType"] == "HEADING_1"
    bold = [r for r in _by(reqs, "updateTextStyle") if r["textStyle"].get("bold")]
    assert bold[0]["range"] == {"startIndex": 3, "endIndex": 4}
    presets = [b["bulletPreset"] for b in _by(reqs, "createParagraphBullets")]
    assert presets == ["BULLET_DISC_CIRCLE_SQUARE", "NUMBERED_DECIMAL_ALPHA_ROMAN"]


def test_consecutive_items_form_one_list():
    bullets = _by(to_requests("1. a\n2. b\n3. c", 1), "createParagraphBullets")
    assert len(bullets) == 1 and bullets[0]["range"] == {"startIndex": 1, "endIndex": 7}


def test_utf16_offsets_for_non_bmp_characters():
    # "😀" is 2 UTF-16 code units; the next paragraph must start after it.
    styles = _by(to_requests("😀\n# H", 1), "updateParagraphStyle")
    assert styles[1]["range"] == {"startIndex": 4, "endIndex": 6}


def test_quote_and_rule_styles():
    styles = _by(to_requests("> q\n---", 1), "updateParagraphStyle")
    assert "borderLeft" in styles[0]["paragraphStyle"]
    assert "borderBottom" in styles[1]["paragraphStyle"]


def test_empty_input_makes_no_requests():
    assert to_requests("\n\n", 1) == []


def test_links_become_docs_links():
    reqs = to_requests("See → [the dashboard](https://example.com/?week=2026-W50)", 1)
    assert reqs[0]["insertText"]["text"] == "See → the dashboard\n"
    link = [r["updateTextStyle"] for r in reqs if "updateTextStyle" in r and "link" in r["updateTextStyle"]["textStyle"]]
    assert link[0]["textStyle"]["link"]["url"] == "https://example.com/?week=2026-W50"
    assert link[0]["range"] == {"startIndex": 7, "endIndex": 20}


def test_quote_italic_comes_after_its_paragraph_style():
    reqs = to_requests("> q", 1)
    kinds = [next(iter(r)) for r in reqs]
    para = kinds.index("updateParagraphStyle")
    italic = [i for i, r in enumerate(reqs) if "updateTextStyle" in r and r["updateTextStyle"]["textStyle"].get("italic")]
    assert italic and italic[0] > para
    style = reqs[para]["updateParagraphStyle"]["paragraphStyle"]
    assert style["indentFirstLine"] == style["indentStart"]
