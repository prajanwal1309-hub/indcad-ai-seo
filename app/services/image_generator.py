"""
MODULE 6: IMAGE GENERATION

Generates the full image set for a given GeneratedArticle: featured image,
Instagram (square), Pinterest (vertical), Facebook cover (landscape wide),
and Twitter (landscape). Each image is generated via OpenAI's image API,
saved locally, and an `images` row is created with status=GENERATED. The
WordPress publisher (Module 7) later uploads these and flips status to
UPLOADED, storing the resulting media ID/URL.
"""
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.logging_config import logger
from app.models.enums import ImageStatus
from app.models.generated_article import GeneratedArticle
from app.models.image import Image
from app.services.openai_client import generate_image

# OpenAI image API supports a fixed set of sizes; we map each social format
# to the closest supported size and note true target dimensions in the row
# for reference (WordPress-side cropping can refine further if desired).
IMAGE_SPECS = {
    "featured": {"size": "1536x1024", "width": 1536, "height": 1024, "suffix": "featured"},
    "instagram": {"size": "1024x1024", "width": 1024, "height": 1024, "suffix": "instagram"},
    "pinterest": {"size": "1024x1536", "width": 1024, "height": 1536, "suffix": "pinterest"},
    "facebook_cover": {"size": "1536x1024", "width": 1536, "height": 1024, "suffix": "facebook-cover"},
    "twitter": {"size": "1536x1024", "width": 1536, "height": 1024, "suffix": "twitter"},
}

OUTPUT_DIR = Path("generated_images")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


class ImageGenerator:
    def __init__(self, db: Session):
        self.db = db

    def generate_all_for_article(self, article: GeneratedArticle) -> list[Image]:
        base_prompt = article.image_prompt or f"Editorial illustration representing: {article.seo_title}"
        style_suffix = (
            " Professional editorial photography style, warm natural lighting, no text or words "
            "in the image, no watermarks, suitable for a Canadian immigration website."
        )
        full_prompt = base_prompt.strip() + style_suffix

        created: list[Image] = []
        for image_type, spec in IMAGE_SPECS.items():
            image_row = self._generate_one(article, image_type, full_prompt, spec)
            created.append(image_row)

        self.db.commit()
        return created

    def generate_single(self, article: GeneratedArticle, image_type: str) -> Image:
        if image_type not in IMAGE_SPECS:
            raise ValueError(f"Unknown image_type '{image_type}'. Valid: {list(IMAGE_SPECS.keys())}")

        base_prompt = article.image_prompt or f"Editorial illustration representing: {article.seo_title}"
        style_suffix = (
            " Professional editorial photography style, warm natural lighting, no text or words "
            "in the image, no watermarks, suitable for a Canadian immigration website."
        )
        full_prompt = base_prompt.strip() + style_suffix

        image_row = self._generate_one(article, image_type, full_prompt, IMAGE_SPECS[image_type])
        self.db.commit()
        return image_row

    # ------------------------------------------------------------------
    def _generate_one(self, article: GeneratedArticle, image_type: str, prompt: str, spec: dict) -> Image:
        image_row = Image(
            generated_article_id=article.id,
            image_type=image_type,
            prompt=prompt,
            width=spec["width"],
            height=spec["height"],
            alt_text=article.seo_title,
            status=ImageStatus.PENDING,
        )
        self.db.add(image_row)
        self.db.flush()

        try:
            image_bytes = generate_image(prompt=prompt, size=spec["size"])
            file_path = OUTPUT_DIR / f"{article.slug}-{spec['suffix']}.png"
            file_path.write_bytes(image_bytes)

            image_row.local_path = str(file_path)
            image_row.status = ImageStatus.GENERATED
            logger.info(f"[ImageGenerator] Generated {image_type} image for slug={article.slug} -> {file_path}")
        except Exception as exc:  # noqa: BLE001
            image_row.status = ImageStatus.FAILED
            image_row.error_message = str(exc)
            logger.error(f"[ImageGenerator] Failed to generate {image_type} image for slug={article.slug}: {exc}")

        self.db.flush()
        return image_row
