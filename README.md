# INDCAD AI SEO Automation Platform

A production-ready AI-powered SEO content automation platform for **INDCAD**, a
Canadian immigration information website. It collects immigration news from
federal and provincial sources, extracts and rewrites it into original,
SEO-optimized articles via OpenAI, generates images, applies internal linking
and JSON-LD schema, publishes to WordPress, submits URLs to Google Search
Console, and generates matching social media / email copy — all on an hourly
schedule, with a full Admin API and dashboard for monitoring and manual
control.

---

## 1. Tech stack

| Layer          | Technology                                   |
|----------------|-----------------------------------------------|
| Backend        | Python 3.13, FastAPI, SQLAlchemy 2.0, Alembic |
| Scheduling     | APScheduler (in-process background scheduler) |
| AI             | OpenAI (chat completions + image generation)  |
| Scraping       | BeautifulSoup4, feedparser, newspaper4k       |
| Database       | PostgreSQL                                    |
| CMS            | WordPress REST API (Application Passwords)    |
| SEO            | RankMath-compatible meta, JSON-LD schema      |
| Google         | Search Console API, GA4 Data API              |
| Logging        | Loguru                                        |
| Hosting        | Render (Docker)                               |

---

## 2. Project structure

```
indcad-ai-seo/
├── app/
│   ├── config/          # settings, news sources, programmatic SEO topics, internal links
│   ├── core/             # logging, security (API key), exception handlers
│   ├── database/         # SQLAlchemy engine/session
│   ├── models/            # ORM models (9 tables) + enums
│   ├── schemas/           # Pydantic request/response models
│   ├── services/          # Modules 1–11: collector, extractor, writer, images, links, WP, GSC, schema, social, email
│   ├── routers/           # Module 13: Admin API endpoints
│   ├── scheduler/         # Module 12: pipeline + APScheduler wiring
│   ├── prompts/           # AI Content Writer prompt templates
│   ├── templates/         # Module 14: HTML dashboard
│   └── utils/              # HTTP client, text utilities
├── alembic/                # DB migrations
├── tests/                  # unit, model, and API tests
├── main.py                 # FastAPI entrypoint
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 3. Database tables

`news_articles`, `generated_articles`, `images`, `social_posts`,
`scheduled_jobs`, `logs`, `keywords`, `internal_links`, `publish_history` —
all defined in `app/models/`, wired into Alembic (`alembic/versions/0001_initial_schema.py`).

---

## 4. How the pipeline works (Module 12)

Runs every `SCHEDULER_INTERVAL_HOURS` (default hourly), or on demand via
`POST /jobs/run`:

```
Fetch News → Extract → Generate Content → Generate Images →
Generate Schema → Internal Linking → Publish → Submit to Search Console →
Generate Social Media → Store Logs
```

Each run is capped at `SCHEDULER_MAX_ARTICLES_PER_RUN` news items so a single
run stays within OpenAI/WordPress rate budgets. Failures on one article are
logged and skipped; they never abort the batch.

---

## 5. Installation

### Prerequisites
- Python 3.13
- PostgreSQL 14+ (or Docker)
- An OpenAI API key
- A WordPress site with an Application Password
- (Optional) A Google Cloud service account JSON key with Search Console / GA4 access

### Local setup (without Docker)

```bash
git clone <your-repo-url> indcad-ai-seo
cd indcad-ai-seo

python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# edit .env with your real API keys, DB URL, WordPress credentials, etc.

# Start PostgreSQL locally, then create the schema:
alembic upgrade head

# Run the API:
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Visit:
- API docs: `http://localhost:8000/docs`
- Dashboard: `http://localhost:8000/dashboard`

### With Docker Compose (recommended for local dev)

```bash
cp .env.example .env
# edit .env — for docker-compose, DATABASE_URL is overridden automatically
# to point at the `db` service, so you mainly need OPENAI_API_KEY, WordPress creds, etc.

docker compose up --build
```

This starts PostgreSQL + the app together, runs migrations automatically on
container start (see `Dockerfile` CMD), and exposes the API on `:8000`.

---

## 6. Connecting each integration

### OpenAI
Set `OPENAI_API_KEY` in `.env`. Model names (`OPENAI_TEXT_MODEL`,
`OPENAI_IMAGE_MODEL`) are configurable if you want to swap models later.

### WordPress
1. In WP Admin → Users → Profile → Application Passwords, generate a new
   password for a user with permission to create/edit posts and media.
2. Set:
   ```
   WORDPRESS_BASE_URL=https://yourdomain.com
   WORDPRESS_USERNAME=your-wp-username
   WORDPRESS_APP_PASSWORD=xxxx xxxx xxxx xxxx xxxx xxxx
   ```
3. `WORDPRESS_DEFAULT_STATUS=draft` is the safe default for the automated
   pipeline; flip to `publish` once you trust the output quality.
4. RankMath fields (`rank_math_title`, `rank_math_description`,
   `rank_math_focus_keyword`) are sent as post meta automatically — make sure
   RankMath's REST API meta exposure is enabled on your WP site (default in
   recent RankMath versions), or swap the payload keys in
   `app/services/wordpress_client.py` for your SEO plugin of choice.

### PostgreSQL
Set `DATABASE_URL` in the SQLAlchemy `postgresql+psycopg2://user:pass@host:port/db`
format. Run `alembic upgrade head` after any schema change.

### Google Search Console + GA4
1. Create a Google Cloud service account, download its JSON key, and place
   it wherever `GOOGLE_APPLICATION_CREDENTIALS` points (default
   `./secrets/google-service-account.json`).
2. Add that service account's email as a **full user** on the target Search
   Console property, and grant it **Viewer** access on the GA4 property
   (Admin → Property Access Management).
3. Set `GSC_SITE_URL` (must match the property's URL-prefix or
   domain-property format exactly) and `GA4_PROPERTY_ID` (format:
   `properties/123456789`).

---

## 7. Deploying to Render

1. Push this repository to GitHub/GitLab.
2. In Render, create a **PostgreSQL** instance first; copy its *Internal
   Database URL*.
3. Create a new **Web Service** from your repo:
   - Environment: **Docker** (Render will use the included `Dockerfile`)
   - Add every variable from `.env.example` under Environment → Environment
     Variables, using the Internal Database URL for `DATABASE_URL`.
   - If using Google APIs, upload the service-account JSON as a **Secret
     File** at `/app/secrets/google-service-account.json` and keep
     `GOOGLE_APPLICATION_CREDENTIALS` pointed at that path.
4. Render sets `$PORT` automatically; the Dockerfile's `CMD` already binds to
   it and runs `alembic upgrade head` before starting Uvicorn.
5. Once deployed, visit `https://<your-service>.onrender.com/dashboard`.

---

## 8. Admin API (Module 13)

All endpoints below (except `/`, `/health`, and `/dashboard`) require an
`X-API-Key` header matching `ADMIN_API_KEY`.

| Endpoint | Methods | Purpose |
|---|---|---|
| `/news` | GET, POST `/collect` | List collected news, trigger the collector |
| `/articles` | GET, POST `/generate`, DELETE | List/generate/delete generated articles |
| `/images` | GET, POST `/generate/{article_id}` | List images, trigger image generation |
| `/social` | GET, POST `/generate/{article_id}` | List/generate social posts, GET `/newsletter/digest` |
| `/logs` | GET | Query structured pipeline logs |
| `/publish` | POST, GET `/history`, DELETE `/{id}` | Publish/update/delete a WordPress post |
| `/keywords` | GET, POST, PUT, DELETE | Manage target keywords |
| `/internal-links` | GET, POST, PUT, DELETE | Manage the internal linking map |
| `/status` | GET | Platform health snapshot (used by the dashboard) |
| `/programmatic-seo` | GET `/page-types`, POST `/generate/{type}`, POST `/generate-all` | Module 4 bulk page generation |
| `/jobs` | GET, POST `/run` | Scheduled job history, manual pipeline trigger |
| `/dashboard` | GET | HTML dashboard (Module 14) |

Interactive docs are always available at `/docs` (Swagger UI) and `/redoc`.

---

## 9. Programmatic SEO (Module 4)

Trigger bulk page generation via the API:

```bash
curl -X POST "http://localhost:8000/programmatic-seo/generate-all" \
  -H "X-API-Key: $ADMIN_API_KEY"
```

Page types are defined in `app/config/programmatic_seo_config.py`:
CRS score pages (`/crs-350` … `/crs-600`), NOC pages, province pages, PNP
pages, Express Entry pages, category-draw pages, occupation pages, IELTS
pages, French-level pages, and static topic pages (visitor visa, study
permit, work permit, LMIA, PR pathways, PGWP). Add more by appending a
builder function and registering it in `PAGE_TYPE_BUILDERS` — no other code
changes required.

---

## 10. Internal linking (Module 5)

Configurable two ways:
1. **`app/config/internal_links.json`** — static, file-based, ships with
   sensible INDCAD defaults.
2. **`internal_links` DB table** (via the `/internal-links` API) — takes
   precedence whenever it has active rows, so you can update the map without
   redeploying.

---

## 11. Tuning HTML-only news sources

Provinces without RSS feeds are scraped via `_parse_html_listing` in
`app/services/news_collector.py`, using a generic heuristic (any long-enough
link inside `main`/`article`/`.content`). If a specific province's page
needs tighter selectors, add a per-source CSS selector map there without
touching the rest of the collector.

---

## 12. Running tests

```bash
pip install -r requirements.txt
pytest -v
```

Tests run against an in-memory SQLite database (no external services
required) and cover: text utilities, internal linking, SEO schema
generation, ORM models/relationships/constraints, and the Admin API
(auth, CRUD flows, dashboard rendering).

---

## 13. Error handling & reliability (Module 16)

- All outbound HTTP (news sources, WordPress, Google) goes through
  `app/utils/http_client.py`, which retries with exponential backoff via
  `tenacity` and enforces `HTTP_REQUEST_TIMEOUT_SECONDS`.
- OpenAI calls (`app/services/openai_client.py`) retry on failure and
  validate/parse JSON output, falling back to safe defaults
  (`AIContentWriter._coerce_content`) rather than crashing the pipeline.
- FastAPI-level errors are normalized by `app/core/exceptions.py` into a
  consistent `{"error": ..., "detail": ...}` JSON body and logged via
  Loguru (`app/core/logging_config.py`), which writes rotated daily logs to
  `LOG_DIR` plus a dedicated `errors_*.log`.
- The scheduler pipeline (`app/scheduler/pipeline.py`) isolates each news
  item in its own try/except so one bad source or one bad OpenAI response
  never aborts the rest of the run, and always records the outcome in both
  the `logs` and `scheduled_jobs` tables.

---

## 14. License / usage

Internal automation tool built for INDCAD. Configure your own API keys —
none are bundled — and review generated content before enabling
`WORDPRESS_DEFAULT_STATUS=publish` for fully unattended publishing.
