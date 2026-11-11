# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the app

```bash
# Install dependencies (first time)
pip install flask gunicorn werkzeug psycopg2-binary google-api-python-client google-auth-httplib2 google-auth-oauthlib

# Start local dev server
python app.py

# Production (Railway uses Procfile)
gunicorn app:app --bind 0.0.0.0:$PORT
```

`python app.py` (or `start.cmd`) also starts the Zalo tool in `zalo-tool/` (Node, port 3005, own `.env` and `data/`, never committed, not served publicly). It is skipped on Railway (`DATABASE_URL` set) or with `ZALO_TOOL_AUTOSTART=0`. The old path `Desktop\zalo-tool` is a junction to this folder, so agent scripts keep working.

The app runs at `http://localhost:5000`. Admin panel at `/admin` (login: admin / cnv@2025 by default, overridden by env vars `ADMIN_USERNAME` / `ADMIN_PASSWORD`).

## Architecture

This is a Vietnamese-language personal brand site for a Zalo Marketing consultant. It is a **single Flask app** that serves both static HTML pages and a REST API with no frontend build step.

### Backend — `app.py`
One file (~1900 lines) that handles everything:
- **Static file serving**: Flask sends HTML files directly from the project root (e.g. `GET /` → `index.html`, `GET /admin` → `admin.html`)
- **REST API** at `/api/*`: posts, leads, keywords, traffic, users, images, AI content analysis, audit form submissions
- **Auth**: session-based, two roles — `admin` (full access) and `editor` (read/write posts/leads). Decorators: `@require_admin` and `@require_editor`
- **Database abstraction**: `_Conn`/`_Cur` classes wrap both SQLite (local) and PostgreSQL (Railway). All SQL uses `?` placeholders; the wrapper rewrites them to `%s` for PostgreSQL. `init_db()` runs migrations on startup
- **Google integrations**: Google Search Console (keyword ranking sync) and GA4 (traffic sync), both via OAuth2 refresh tokens stored as env vars

### Database
- **Local**: SQLite at `zalominiapp.db` (auto-created on first run)
- **Production**: PostgreSQL via `DATABASE_URL` env var (Railway)
- Tables: `posts`, `leads`, `audit_leads`, `keywords`, `traffic_daily`, `users`, `ai_analyses`

### Frontend — HTML files
No bundler. All CSS is inline inside each HTML file using CSS custom properties. JS is vanilla, fetching from `/api/*`. CDN dependencies (Chart.js, Google Fonts) are loaded directly in `<script>` tags.

| File | Purpose |
|------|---------|
| `index.html` | Landing page / personal brand (SEO-optimized, Schema.org markup) |
| `admin.html` | Admin dashboard with Chart.js analytics, post editor, lead management |
| `blog.html` | Blog listing (fetches `/api/posts` with filters) |
| `blog-post.html` | Blog post detail (fetches `/api/posts/slug/:slug`, populates OG tags via JS) |
| `audit.html` | Multi-step Zalo OA health check quiz (lead capture → `/api/audit/submit`) |
| `casestudy.html` | Case study page |

### Uploads
Images uploaded via `/api/upload` are stored in `uploads/` (local) or `/data/uploads/` (Railway persistent volume). Served at `/uploads/<filename>`.

## Environment variables

| Variable | Purpose |
|----------|---------|
| `DATABASE_URL` | PostgreSQL connection string (Railway). If absent, uses local SQLite |
| `SECRET_KEY` | Flask session secret |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | Fallback admin credentials |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | OAuth2 for GSC + GA4 |
| `GOOGLE_REFRESH_TOKEN` | Google Search Console refresh token |
| `GA4_REFRESH_TOKEN` | GA4 refresh token |
| `GA4_PROPERTY_ID` | GA4 property ID (default: `541653663`) |
| `GSC_SITE_URL` | GSC property (default: `sc-domain:zalominiapp.com`) |

## Key conventions

- **SQL parameterization**: Always use `?` placeholders (never f-strings in SQL). The `_Cur.execute()` wrapper translates to `%s` for PostgreSQL automatically.
- **Adding a new API endpoint**: Follow the pattern — use `get_db()` to open a connection, close it in a `finally` block or explicitly, `conn.commit()` after writes.
- **Vietnamese content**: The site is in Vietnamese (`lang="vi"`). UI strings, database content, and comments in `app.py` are in Vietnamese.
- **Decorator order**: `@app.route(...)` must be the outermost (top) decorator, `@require_admin` / `@require_editor` / `@require_agent` below it. The other way round registers the unprotected function. `test_auth_required.py` calls every `/api/*` and `/admin*` route anonymously and fails if one outside its PUBLIC list answers.
- **Static files are allowlisted**: the catch-all route only serves `images/*` (image extensions) and `pet-room.js/css`. Any new public asset must go in `images/` or be added to `_PUBLIC_ROOT_FILES`; `test_static_exposure.py` fails if any other tracked file becomes downloadable.
