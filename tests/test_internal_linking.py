from app.services.internal_linking import InternalLinkingEngine, InternalLinkRule


def test_apply_links_inserts_anchor():
    engine = InternalLinkingEngine.__new__(InternalLinkingEngine)
    engine.db = None
    engine.rules = [InternalLinkRule("CRS score", "https://indcad.com/crs-calculator", 1)]

    content, stats = engine.apply_links("Your CRS score determines your Express Entry rank.")

    assert '<a href="https://indcad.com/crs-calculator"' in content
    assert stats.get("CRS score") == 1


def test_apply_links_respects_max_per_article():
    engine = InternalLinkingEngine.__new__(InternalLinkingEngine)
    engine.db = None
    engine.rules = [InternalLinkRule("Ontario", "https://indcad.com/ontario", 1)]

    content, stats = engine.apply_links("Ontario is great. Ontario has many programs. Ontario welcomes newcomers.")

    assert content.count("<a href=") == 1
    assert stats["Ontario"] == 1


def test_apply_links_skips_existing_anchor_text():
    engine = InternalLinkingEngine.__new__(InternalLinkingEngine)
    engine.db = None
    engine.rules = [InternalLinkRule("Express Entry", "https://indcad.com/express-entry", 2)]

    content, stats = engine.apply_links(
        'Learn more about <a href="https://other.com/ee">Express Entry</a> and how Express Entry works.'
    )

    # The already-linked occurrence must not be double-wrapped.
    assert content.count('<a href="https://other.com/ee">Express Entry</a>') == 1
    assert content.count('<a href="https://indcad.com/express-entry"') == 1


def test_apply_links_no_rules_returns_original():
    engine = InternalLinkingEngine.__new__(InternalLinkingEngine)
    engine.db = None
    engine.rules = []

    content, stats = engine.apply_links("Plain text with no matches configured.")
    assert content == "Plain text with no matches configured."
    assert stats == {}


def test_apply_links_empty_content():
    engine = InternalLinkingEngine.__new__(InternalLinkingEngine)
    engine.db = None
    engine.rules = [InternalLinkRule("CRS", "https://indcad.com/crs-calculator", 1)]

    content, stats = engine.apply_links("")
    assert content == ""
    assert stats == {}
