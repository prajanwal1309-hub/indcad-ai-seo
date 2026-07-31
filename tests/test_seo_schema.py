from datetime import datetime, timezone

from app.models.generated_article import GeneratedArticle
from app.services.seo_schema import (
    build_breadcrumb_schema,
    build_faq_schema,
    build_full_schema_graph,
    build_organization_schema,
    build_website_schema,
)


def _make_article(**overrides) -> GeneratedArticle:
    defaults = dict(
        id=1,
        seo_title="Express Entry CRS 500 Guide",
        slug="crs-500",
        meta_description="Everything about a CRS score of 500.",
        introduction="intro",
        body="body",
        category="express_entry",
        faqs=[{"question": "What is CRS?", "answer": "A points system."}],
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    defaults.update(overrides)
    article = GeneratedArticle()
    for key, value in defaults.items():
        setattr(article, key, value)
    return article


def test_build_organization_schema_has_required_fields():
    schema = build_organization_schema()
    assert schema["@type"] == "Organization"
    assert schema["name"] == "INDCAD"
    assert "url" in schema


def test_build_website_schema_has_search_action():
    schema = build_website_schema()
    assert schema["@type"] == "WebSite"
    assert schema["potentialAction"]["@type"] == "SearchAction"


def test_build_breadcrumb_schema_includes_category():
    schema = build_breadcrumb_schema("crs-500", category="express_entry")
    names = [item["name"] for item in schema["itemListElement"]]
    assert "Home" in names
    assert any("Express Entry" in n for n in names)


def test_build_faq_schema_returns_none_for_empty_list():
    assert build_faq_schema([]) is None


def test_build_faq_schema_maps_questions():
    schema = build_faq_schema([{"question": "Q1", "answer": "A1"}])
    assert schema["@type"] == "FAQPage"
    assert schema["mainEntity"][0]["name"] == "Q1"


def test_build_full_schema_graph_includes_all_pieces():
    article = _make_article()
    graph = build_full_schema_graph(article)

    types = [node["@type"] for node in graph["@graph"]]
    assert "Organization" in types
    assert "WebSite" in types
    assert "Article" in types
    assert "BreadcrumbList" in types
    assert "FAQPage" in types
    assert graph["@context"] == "https://schema.org"
