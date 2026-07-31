from app.utils.text_utils import clean_whitespace, slugify, strip_html_tags, truncate, word_count


def test_slugify_basic():
    assert slugify("What is Express Entry?") == "what-is-express-entry"


def test_slugify_max_length():
    long_title = "A" * 200
    result = slugify(long_title, max_length=20)
    assert len(result) <= 20


def test_clean_whitespace_collapses_spaces_and_blank_lines():
    text = "Hello    world\n\n\n\nSecond paragraph"
    result = clean_whitespace(text)
    assert "    " not in result
    assert "\n\n\n" not in result


def test_clean_whitespace_empty_string():
    assert clean_whitespace("") == ""
    assert clean_whitespace(None) == ""


def test_truncate_short_text_unchanged():
    assert truncate("short", 100) == "short"


def test_truncate_long_text_adds_suffix():
    result = truncate("a b c d e f g h i j", 10)
    assert result.endswith("...")
    assert len(result) <= 10


def test_strip_html_tags():
    html = "<p>Hello <b>world</b></p><script>evil()</script>"
    result = strip_html_tags(html)
    assert "Hello" in result
    assert "<" not in result


def test_word_count():
    assert word_count("one two three") == 3
    assert word_count("") == 0
    assert word_count(None) == 0
