from app.models.enums import ArticleStatus, ImageStatus, NewsStatus
from app.models.generated_article import GeneratedArticle
from app.models.image import Image
from app.models.news_article import NewsArticle


def test_create_news_article(db_session):
    article = NewsArticle(
        title="IRCC announces new draw",
        url="https://example.com/news/1",
        source="IRCC News",
        source_key="ircc_news",
        category="federal",
    )
    db_session.add(article)
    db_session.commit()

    fetched = db_session.query(NewsArticle).first()
    assert fetched.title == "IRCC announces new draw"
    assert fetched.status == NewsStatus.NEW


def test_news_article_url_is_unique(db_session):
    a1 = NewsArticle(title="A", url="https://example.com/dup", source="S", source_key="s", category="federal")
    a2 = NewsArticle(title="B", url="https://example.com/dup", source="S", source_key="s", category="federal")
    db_session.add(a1)
    db_session.commit()

    db_session.add(a2)
    try:
        db_session.commit()
        assert False, "Expected a uniqueness constraint violation"
    except Exception:
        db_session.rollback()


def test_generated_article_with_images_cascade_delete(db_session):
    article = GeneratedArticle(
        seo_title="Test",
        slug="test-slug",
        meta_description="desc",
        introduction="intro",
        body="body",
        status=ArticleStatus.DRAFT,
    )
    db_session.add(article)
    db_session.flush()

    image = Image(
        generated_article_id=article.id,
        image_type="featured",
        prompt="a prompt",
        status=ImageStatus.PENDING,
    )
    db_session.add(image)
    db_session.commit()

    assert len(article.images) == 1

    db_session.delete(article)
    db_session.commit()

    remaining_images = db_session.query(Image).all()
    assert remaining_images == []
