"""
Configuration of all news sources the News Collector module polls.
Each entry defines a name, the source "province"/category tag, the feed
type (rss or html), and the URL to poll.

To add a new source, append an entry here - no code changes required
anywhere else in the pipeline.
"""
from typing import List, TypedDict


class NewsSource(TypedDict):
    key: str
    name: str
    category: str
    feed_type: str  # "rss" or "html"
    url: str


NEWS_SOURCES: List[NewsSource] = [
    {
        "key": "ircc_news",
        "name": "IRCC News",
        "category": "federal",
        "feed_type": "rss",
        "url": "https://www.canada.ca/en/immigration-refugees-citizenship/news/feed.xml",
    },
    {
        "key": "canada_ca_news",
        "name": "Canada.ca News",
        "category": "federal",
        "feed_type": "rss",
        "url": "https://www.canada.ca/en/news/advanced-news-search/news-results.html?feed=rss",
    },
    {
        "key": "cic_news",
        "name": "CIC News",
        "category": "federal",
        "feed_type": "rss",
        "url": "https://www.cicnews.com/feed",
    },
    {
        "key": "ontario_immigration",
        "name": "Ontario Immigration (OINP)",
        "category": "ontario",
        "feed_type": "html",
        "url": "https://www.ontario.ca/page/ontario-immigrant-nominee-program-oinp-updates",
    },
    {
        "key": "alberta_immigration",
        "name": "Alberta Immigration (AAIP)",
        "category": "alberta",
        "feed_type": "html",
        "url": "https://www.alberta.ca/aaip-updates.aspx",
    },
    {
        "key": "bc_pnp",
        "name": "BC PNP",
        "category": "british_columbia",
        "feed_type": "html",
        "url": "https://www.welcomebc.ca/news",
    },
    {
        "key": "saskatchewan_immigration",
        "name": "Saskatchewan Immigrant Nominee Program",
        "category": "saskatchewan",
        "feed_type": "html",
        "url": "https://www.saskatchewan.ca/government/news-and-media?type=Government",
    },
    {
        "key": "manitoba_immigration",
        "name": "Manitoba Provincial Nominee Program",
        "category": "manitoba",
        "feed_type": "html",
        "url": "https://immigratemanitoba.com/news/",
    },
    {
        "key": "nova_scotia_immigration",
        "name": "Nova Scotia Nominee Program",
        "category": "nova_scotia",
        "feed_type": "html",
        "url": "https://liveinnovascotia.com/news",
    },
    {
        "key": "pei_immigration",
        "name": "PEI Provincial Nominee Program",
        "category": "pei",
        "feed_type": "html",
        "url": "https://www.princeedwardisland.ca/en/newslist?field_news_topic_target_id=8536",
    },
    {
        "key": "newfoundland_immigration",
        "name": "Newfoundland and Labrador PNP",
        "category": "newfoundland",
        "feed_type": "html",
        "url": "https://www.gov.nl.ca/immigration/news/",
    },
    {
        "key": "yukon_immigration",
        "name": "Yukon Nominee Program",
        "category": "yukon",
        "feed_type": "html",
        "url": "https://yukon.ca/en/news",
    },
    {
        "key": "nwt_immigration",
        "name": "Northwest Territories Nominee Program",
        "category": "northwest_territories",
        "feed_type": "html",
        "url": "https://www.immigratenwt.ca/news",
    },
    {
        "key": "nunavut_immigration",
        "name": "Nunavut Immigration",
        "category": "nunavut",
        "feed_type": "html",
        "url": "https://gov.nu.ca/executive-and-intergovernmental-affairs/news",
    },
]


def get_source_by_key(key: str) -> NewsSource | None:
    for source in NEWS_SOURCES:
        if source["key"] == key:
            return source
    return None
