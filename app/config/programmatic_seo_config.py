"""
Static data used to enumerate every programmatic-SEO page (MODULE 4).
Each PAGE_TYPE function below returns a list of PageSpec dicts describing
one page to be generated: its slug, human topic, category, and target
keyword. The AI Content Writer is then called once per spec.
"""
from typing import List, TypedDict


class PageSpec(TypedDict):
    slug: str
    topic: str
    category: str
    page_type: str
    target_keyword: str


PROVINCES = [
    ("ontario", "Ontario"),
    ("british-columbia", "British Columbia"),
    ("alberta", "Alberta"),
    ("saskatchewan", "Saskatchewan"),
    ("manitoba", "Manitoba"),
    ("nova-scotia", "Nova Scotia"),
    ("new-brunswick", "New Brunswick"),
    ("prince-edward-island", "Prince Edward Island"),
    ("newfoundland-and-labrador", "Newfoundland and Labrador"),
    ("yukon", "Yukon"),
    ("northwest-territories", "Northwest Territories"),
    ("nunavut", "Nunavut"),
]

# A representative set of common Canadian NOC codes relevant to immigration content.
# Extend freely - this list drives page generation only, no code changes needed elsewhere.
NOC_CODES = [
    ("21231", "Software Engineers and Designers"),
    ("21232", "Software Developers and Programmers"),
    ("20012", "Computer and Information Systems Managers"),
    ("31301", "Registered Nurses"),
    ("32101", "Licensed Practical Nurses"),
    ("72200", "Electricians"),
    ("72310", "Plumbers"),
    ("63200", "Cooks"),
    ("14100", "General Office Support Workers"),
    ("13100", "Financial Auditors and Accountants"),
    ("40020", "Post-Secondary Teaching and Research Assistants"),
    ("32120", "Medical Laboratory Technologists"),
    ("72400", "Heavy-Duty Equipment Mechanics"),
    ("62020", "Retail Sales Supervisors"),
    ("15110", "Administrative Assistants"),
]

CATEGORY_DRAWS = [
    ("french-language-proficiency", "French-language proficiency"),
    ("healthcare-occupations", "Healthcare occupations"),
    ("stem-occupations", "STEM occupations"),
    ("trade-occupations", "Trade occupations"),
    ("transport-occupations", "Transport occupations"),
    ("agriculture-and-agri-food-occupations", "Agriculture and agri-food occupations"),
]


def build_crs_pages() -> List[PageSpec]:
    """Generates /crs-350 through /crs-600 in steps of 5."""
    pages: List[PageSpec] = []
    for score in range(350, 601, 5):
        pages.append(
            {
                "slug": f"crs-{score}",
                "topic": (
                    f"What a CRS score of {score} means for Express Entry, including recent draw "
                    f"cutoffs near {score}, how to interpret this score, and practical ways to improve it"
                ),
                "category": "express_entry",
                "page_type": "crs_score",
                "target_keyword": f"CRS score {score}",
            }
        )
    return pages


def build_noc_pages() -> List[PageSpec]:
    return [
        {
            "slug": f"noc-{code}",
            "topic": (
                f"Canadian immigration pathways for NOC {code} ({title}), including which programs "
                f"accept this occupation, TEER category, and typical CRS/PNP considerations"
            ),
            "category": "occupations",
            "page_type": "noc",
            "target_keyword": f"NOC {code} {title}",
        }
        for code, title in NOC_CODES
    ]


def build_province_pages() -> List[PageSpec]:
    return [
        {
            "slug": f"province-{key}",
            "topic": (
                f"A complete overview of immigrating to {name}, Canada: the provincial nominee "
                f"program streams, eligibility, and how it connects to Express Entry"
            ),
            "category": "provinces",
            "page_type": "province",
            "target_keyword": f"{name} immigration",
        }
        for key, name in PROVINCES
    ]


def build_pnp_pages() -> List[PageSpec]:
    return [
        {
            "slug": f"pnp-{key}",
            "topic": f"How the {name} Provincial Nominee Program works, its streams, and how to apply",
            "category": "pnp",
            "page_type": "pnp",
            "target_keyword": f"{name} PNP",
        }
        for key, name in PROVINCES
    ]


def build_express_entry_pages() -> List[PageSpec]:
    topics = [
        ("express-entry-overview", "A complete beginner's guide to the Express Entry system"),
        ("express-entry-federal-skilled-worker", "The Federal Skilled Worker Program under Express Entry"),
        ("express-entry-canadian-experience-class", "The Canadian Experience Class under Express Entry"),
        ("express-entry-federal-skilled-trades", "The Federal Skilled Trades Program under Express Entry"),
        ("express-entry-draws-explained", "How Express Entry draws work and how invitations are issued"),
    ]
    return [
        {
            "slug": slug,
            "topic": topic,
            "category": "express_entry",
            "page_type": "express_entry",
            "target_keyword": slug.replace("-", " "),
        }
        for slug, topic in topics
    ]


def build_category_draw_pages() -> List[PageSpec]:
    return [
        {
            "slug": f"category-draw-{key}",
            "topic": f"Everything about Express Entry category-based selection draws for {name}",
            "category": "category_draws",
            "page_type": "category_draw",
            "target_keyword": f"{name} category draw",
        }
        for key, name in CATEGORY_DRAWS
    ]


def build_occupation_pages() -> List[PageSpec]:
    return [
        {
            "slug": f"occupation-{code}",
            "topic": f"Canadian immigration options for workers in {title} (NOC {code})",
            "category": "occupations",
            "page_type": "occupation",
            "target_keyword": f"{title} Canada immigration",
        }
        for code, title in NOC_CODES
    ]


def build_ielts_pages() -> List[PageSpec]:
    bands = ["6.0", "6.5", "7.0", "7.5", "8.0", "8.5", "9.0"]
    return [
        {
            "slug": f"ielts-{band.replace('.', '')}",
            "topic": f"What an IELTS General Training band score of {band} means for CRS points and Canadian immigration",
            "category": "language",
            "page_type": "ielts",
            "target_keyword": f"IELTS {band} CRS points",
        }
        for band in bands
    ]


def build_french_pages() -> List[PageSpec]:
    levels = ["A1", "A2", "B1", "B2", "C1", "C2"]
    return [
        {
            "slug": f"french-{level.lower()}",
            "topic": f"How a French CLB/NCLC level equivalent to {level} affects Express Entry CRS points and category draws",
            "category": "language",
            "page_type": "french",
            "target_keyword": f"French {level} Express Entry",
        }
        for level in levels
    ]


def build_static_topic_pages() -> List[PageSpec]:
    """Single-topic programmatic pages: visitor visa, study permit, work permit, LMIA, PR pathways."""
    topics = [
        ("visitor-visa", "How to apply for a Canadian visitor visa (Temporary Resident Visa)", "temporary_residence", "visitor_visa"),
        ("study-permit", "How to apply for a Canadian study permit, requirements and processing", "temporary_residence", "study_permit"),
        ("work-permit", "How to apply for a Canadian work permit, LMIA-based and exempt streams", "temporary_residence", "work_permit"),
        ("lmia", "What a Labour Market Impact Assessment (LMIA) is and how it affects a work permit application", "temporary_residence", "lmia"),
        ("pr-pathways", "A complete overview of permanent residence pathways to Canada", "pr_pathways", "pr_pathway"),
        ("pgwp", "The Post-Graduation Work Permit: eligibility, duration, and how to apply", "temporary_residence", "pgwp"),
    ]
    return [
        {
            "slug": slug,
            "topic": topic,
            "category": category,
            "page_type": page_type,
            "target_keyword": slug.replace("-", " "),
        }
        for slug, topic, category, page_type in topics
    ]


# Master registry: page_type key -> generator function.
PAGE_TYPE_BUILDERS = {
    "crs_score": build_crs_pages,
    "noc": build_noc_pages,
    "province": build_province_pages,
    "pnp": build_pnp_pages,
    "express_entry": build_express_entry_pages,
    "category_draw": build_category_draw_pages,
    "occupation": build_occupation_pages,
    "ielts": build_ielts_pages,
    "french": build_french_pages,
    "static_topic": build_static_topic_pages,
}


def build_all_pages() -> List[PageSpec]:
    pages: List[PageSpec] = []
    for builder in PAGE_TYPE_BUILDERS.values():
        pages.extend(builder())
    return pages
