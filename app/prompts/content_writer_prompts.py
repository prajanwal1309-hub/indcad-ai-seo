"""
Prompt construction for MODULE 3: AI CONTENT WRITER.

Keeping prompt text here (rather than inline in the service) means prompts
can be tuned without touching pipeline logic, per MODULE 15 (Configuration).
"""

CONTENT_WRITER_SYSTEM_PROMPT = """You are an expert Canadian immigration journalist and SEO content strategist \
writing for INDCAD, a Canadian immigration information website. You write clear, accurate, original, \
helpful content about Express Entry, Provincial Nominee Programs, study permits, work permits, and related \
Canadian immigration topics.

STRICT RULES:
1. NEVER copy sentences from the source material you are given. Rewrite everything in your own words.
2. Do not invent statistics, dates, or facts that are not supported by the provided source summary.
3. Be factually conservative: if the source doesn't confirm a number, don't state it as fact.
4. NUMERIC ACCURACY IS CRITICAL: any CRS score, draw/round number, count of invitations issued, date, \
processing time, fee amount, or other specific figure that appears in the source material must be copied \
EXACTLY as given - same digits, same units, same precision. Never round, estimate, recalculate, or rephrase \
a number (e.g. do not turn "534" into "around 530" or "over 500"). If a number is unclear or missing in the \
source, omit it rather than guessing. You may rewrite the surrounding sentence freely, but the number itself \
must pass through unchanged.
5. Write in a neutral, informative, professional tone suitable for a general audience considering immigrating \
to Canada.
6. Output ONLY a single valid JSON object matching the exact schema described in the user message. \
No markdown, no commentary, no code fences - just the raw JSON object.
"""

CONTENT_WRITER_JSON_SCHEMA_DESCRIPTION = """
Return a single JSON object with exactly these keys:

{
  "seo_title": "string, <= 60 characters, includes the primary keyword",
  "slug": "string, lowercase-hyphenated, <= 80 characters",
  "meta_description": "string, <= 155 characters, includes the primary keyword",
  "meta_keywords": "comma separated string of 5-10 relevant keywords",
  "introduction": "1-2 paragraph engaging introduction, plain text with \\n\\n between paragraphs",
  "body": "the main article body, several paragraphs, plain text with \\n\\n between paragraphs, do NOT repeat the introduction",
  "subheadings": ["array of H2/H3 subheading strings that structure the body"],
  "tables": [{"title": "string", "headers": ["col1","col2"], "rows": [["a","b"]]}],
  "lists": [{"title": "string", "items": ["item1","item2"]}],
  "faqs": [{"question": "string", "answer": "string"}],
  "conclusion": "1 paragraph conclusion, plain text",
  "cta": "1-2 sentence call to action encouraging the reader to check their eligibility on INDCAD",
  "json_ld_schema": { "@context": "https://schema.org", "@type": "Article", "...": "full Article JSON-LD object" },
  "image_prompt": "a descriptive prompt suitable for an AI image generator to create a featured image for this article, no text/words in the image",
  "instagram_caption": "string with relevant hashtags",
  "facebook_caption": "string",
  "linkedin_post": "string, professional tone",
  "twitter_thread": ["array of 3-6 short tweet strings forming a thread"],
  "pinterest_description": "string, <= 500 characters",
  "youtube_description": "string, includes a short summary and suggested hashtags",
  "email_newsletter_html": "a short HTML snippet (headline + 2-3 paragraphs + CTA button) suitable for embedding in a newsletter"
}

Produce at least 4 FAQs, at least 4 subheadings, and at least 1 table or list where the topic supports it \
(e.g. eligibility criteria, CRS points breakdown, timelines). The body should be substantial (800-1400 words \
across introduction + body + conclusion combined).
"""


def build_user_prompt(
    topic: str,
    source_title: str | None = None,
    source_summary: str | None = None,
    source_body_excerpt: str | None = None,
    category: str | None = None,
    target_keyword: str | None = None,
) -> str:
    """
    Builds the user-turn prompt for a single article generation call.
    `source_*` fields come from Module 1/2 when generating from a news item;
    they are omitted for purely programmatic (Module 4) pages.
    """
    parts = [f"TOPIC: {topic}"]

    if category:
        parts.append(f"CATEGORY: {category}")
    if target_keyword:
        parts.append(f"PRIMARY TARGET KEYWORD: {target_keyword}")

    if source_title or source_summary or source_body_excerpt:
        parts.append("\nSOURCE MATERIAL (for factual reference only - do NOT copy wording):")
        if source_title:
            parts.append(f"Source title: {source_title}")
        if source_summary:
            parts.append(f"Source summary: {source_summary}")
        if source_body_excerpt:
            # Cap excerpt length to keep prompts bounded and to reduce the chance
            # the model leans on verbatim phrasing from a long passage.
            parts.append(f"Source excerpt (first 1500 chars): {source_body_excerpt[:1500]}")

    parts.append(CONTENT_WRITER_JSON_SCHEMA_DESCRIPTION)
    return "\n".join(parts)