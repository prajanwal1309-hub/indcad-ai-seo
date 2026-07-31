"""
MODULE 8: SEO SCHEMA GENERATOR

Builds JSON-LD structured data for every schema type the platform needs:
Article, FAQPage, BreadcrumbList, Organization, Person, WebSite, and
SearchAction. The AI Content Writer already produces a base Article schema
per-article; this module supplements/overrides it with deterministic,
always-correct schema (breadcrumbs, organization, website) that shouldn't
be left to the LLM, and merges everything into one @graph document.
"""
from app.config.settings import settings
from app.models.generated_article import GeneratedArticle

ORGANIZATION_NAME = "INDCAD"
ORGANIZATION_LOGO = f"{settings.SITE_BASE_URL.rstrip('/')}/wp-content/uploads/indcad-logo.png"


def build_organization_schema() -> dict:
    return {
        "@type": "Organization",
        "@id": f"{settings.SITE_BASE_URL.rstrip('/')}/#organization",
        "name": ORGANIZATION_NAME,
        "url": settings.SITE_BASE_URL,
        "logo": {
            "@type": "ImageObject",
            "url": ORGANIZATION_LOGO,
        },
    }


def build_website_schema() -> dict:
    base = settings.SITE_BASE_URL.rstrip("/")
    return {
        "@type": "WebSite",
        "@id": f"{base}/#website",
        "url": base,
        "name": ORGANIZATION_NAME,
        "publisher": {"@id": f"{base}/#organization"},
        "potentialAction": {
            "@type": "SearchAction",
            "target": {
                "@type": "EntryPoint",
                "urlTemplate": f"{base}/?s={{search_term_string}}",
            },
            "query-input": "required name=search_term_string",
        },
    }


def build_person_schema(name: str, job_title: str | None = None) -> dict:
    schema = {
        "@type": "Person",
        "name": name,
    }
    if job_title:
        schema["jobTitle"] = job_title
    return schema


def build_breadcrumb_schema(slug: str, category: str | None = None) -> dict:
    base = settings.SITE_BASE_URL.rstrip("/")
    items = [{"@type": "ListItem", "position": 1, "name": "Home", "item": base}]

    position = 2
    if category:
        items.append(
            {
                "@type": "ListItem",
                "position": position,
                "name": category.replace("_", " ").title(),
                "item": f"{base}/category/{category}",
            }
        )
        position += 1

    items.append(
        {
            "@type": "ListItem",
            "position": position,
            "name": slug.replace("-", " ").title(),
            "item": f"{base}/{slug}",
        }
    )
    return {"@type": "BreadcrumbList", "itemListElement": items}


def build_faq_schema(faqs: list[dict]) -> dict | None:
    if not faqs:
        return None
    return {
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": faq.get("question", ""),
                "acceptedAnswer": {"@type": "Answer", "text": faq.get("answer", "")},
            }
            for faq in faqs
        ],
    }


def build_article_schema(article: GeneratedArticle) -> dict:
    base = settings.SITE_BASE_URL.rstrip("/")
    return {
        "@type": "Article",
        "headline": article.seo_title,
        "description": article.meta_description,
        "url": f"{base}/{article.slug}",
        "mainEntityOfPage": {"@type": "WebPage", "@id": f"{base}/{article.slug}"},
        "datePublished": article.created_at.isoformat() if article.created_at else None,
        "dateModified": article.updated_at.isoformat() if article.updated_at else None,
        "publisher": {"@id": f"{base}/#organization"},
        "author": {"@id": f"{base}/#organization"},
    }


def build_full_schema_graph(article: GeneratedArticle) -> dict:
    """
    Combines Article + FAQPage + BreadcrumbList + Organization + WebSite
    into a single JSON-LD @graph, ready to embed in the page <head> or body.
    """
    graph = [
        build_organization_schema(),
        build_website_schema(),
        build_article_schema(article),
        build_breadcrumb_schema(article.slug, article.category),
    ]

    faq_schema = build_faq_schema(article.faqs or [])
    if faq_schema:
        graph.append(faq_schema)

    return {"@context": "https://schema.org", "@graph": graph}
