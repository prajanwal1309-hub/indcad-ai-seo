"""
MODULE 13: ADMIN API - /programmatic-seo

Triggers Module 4 (Programmatic SEO) page generation, either for a single
page type (crs_score, noc, province, pnp, express_entry, category_draw,
occupation, ielts, french, static_topic) or for all of them.
"""
from fastapi import APIRouter, Depends

from app.config.programmatic_seo_config import PAGE_TYPE_BUILDERS
from app.core.exceptions import IndcadError
from app.core.security import require_api_key
from app.database.session import get_db
from sqlalchemy.orm import Session

from app.services.programmatic_seo import ProgrammaticSEOGenerator

router = APIRouter(prefix="/programmatic-seo", tags=["Programmatic SEO"], dependencies=[Depends(require_api_key)])


@router.get("/page-types")
def list_page_types():
    generator_totals = {key: len(builder()) for key, builder in PAGE_TYPE_BUILDERS.items()}
    return {"page_types": generator_totals, "total_pages": sum(generator_totals.values())}


@router.post("/generate/{page_type}")
def generate_page_type(page_type: str, limit: int | None = None, db: Session = Depends(get_db)):
    if page_type not in PAGE_TYPE_BUILDERS:
        raise IndcadError(
            f"Unknown page type '{page_type}'. Valid: {list(PAGE_TYPE_BUILDERS.keys())}", status_code=422
        )
    generator = ProgrammaticSEOGenerator(db)
    return generator.generate_page_type(page_type, limit=limit)


@router.post("/generate-all")
def generate_all_page_types(limit_per_type: int | None = None, db: Session = Depends(get_db)):
    generator = ProgrammaticSEOGenerator(db)
    return generator.generate_all(limit_per_type=limit_per_type)
