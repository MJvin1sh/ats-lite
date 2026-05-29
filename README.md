# ATS — Personal Job Tracker

A personal Applicant Tracking System to scrape job postings from multiple sources, track applications, and monitor your job search pipeline.

---

## Stack

| Layer | Tech |
|---|---|
| Frontend | Angular 21, Tailwind CSS v4, PrimeNG (icons only) |
| Backend | FastAPI, Python 3.x, SQLite (aiosqlite) |
| Scraping | httpx (HTTP sources), Playwright (browser sources) |
| Font | JetBrains Mono (Google Fonts) |

---

## Project Structure

```
ATS/
├── backend/
│   ├── main.py                  # FastAPI app, CORS, startup
│   ├── ats.db                   # SQLite database (gitignore this)
│   ├── requirements.txt
│   ├── models/
│   │   ├── database.py          # DB connection, init_db(), table schemas
│   │   └── schemas.py           # Pydantic models (Job, Application, etc.)
│   ├── routes/
│   │   ├── jobs.py              # Job endpoints
│   │   └── applications.py      # Application endpoints
│   └── scrapers/
│       └── jobs.py              # All scraper logic
│
└── frontend/
    ├── src/
    │   ├── index.html           # App shell, favicon, font import
    │   ├── styles.css           # Global styles, Tailwind, custom classes
    │   └── app/
    │       ├── app.ts           # Root component (sidebar + topbar + router-outlet)
    │       ├── app.routes.ts    # Route definitions
    │       ├── services/
    │       │   ├── api.ts       # All HTTP calls to backend, applicationsChanged$ subject
    │       │   └── theme.ts     # ThemeService — dark/light toggle, accent color signals
    │       ├── layout/
    │       │   ├── sidebar/     # Nav links, Sync Jobs button
    │       │   └── topbar/      # Page title, theme toggle, accent picker, profile pic
    │       └── pages/
    │           ├── dashboard/       # Stats, pipeline kanban, recent activity
    │           ├── job-postings/    # Job list (table + kanban), filters, track modal
    │           ├── applications/    # Application tracker with inline status update
    │           └── resume-builder/  # Placeholder (locked)
    ├── public/
    │   └── favicon.svg          # Indigo gradient ATS favicon
    └── angular.json
```

---

## Database Tables

### `jobs`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| title | TEXT | |
| company | TEXT | |
| location | TEXT | |
| url | TEXT UNIQUE | dedup key |
| source | TEXT | LinkedIn, Greenhouse, Indeed, Glassdoor, HN |
| salary | TEXT | |
| description | TEXT | fetched on demand (Greenhouse only reliable) |
| posted_date | TEXT | ISO date |
| visa_sponsor | INTEGER | 0/1 |
| fetched_at | TEXT | datetime |
| is_new | INTEGER | 1 = new, cleared when user opens job |

### `applications`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| job_id | INTEGER FK | references jobs(id), nullable |
| company | TEXT | |
| title | TEXT | |
| location | TEXT | |
| url | TEXT | |
| status | TEXT | Interested / Applied / Interview / Offer / Rejected |
| resume_version | TEXT | |
| notes | TEXT | |
| applied_date | TEXT | |
| last_updated | TEXT | auto-updated on PATCH |

---

## API Endpoints

### Jobs
| Method | Path | Description |
|---|---|---|
| GET | `/jobs/` | List jobs (filters: source, location, visa_only, search, limit) |
| POST | `/jobs/sync` | Scrape all sources and upsert into DB |
| GET | `/jobs/new-count` | Count of jobs with is_new=1 |
| GET | `/jobs/{id}` | Single job |
| GET | `/jobs/{id}/description` | Fetch description on demand (cached after first fetch) |
| PATCH | `/jobs/{id}/seen` | Mark job as not new |

### Applications
| Method | Path | Description |
|---|---|---|
| GET | `/applications/` | List all applications |
| POST | `/applications/` | Create application |
| PATCH | `/applications/{id}` | Update status/notes/etc |
| DELETE | `/applications/{id}` | Delete application |
| GET | `/applications/stats/summary` | Stats for dashboard |

---

## Job Sources

| Source | Method | Notes |
|---|---|---|
| LinkedIn | httpx | Guest API, no auth |
| Greenhouse | httpx | Public board API per company. List in `GREENHOUSE_COMPANIES` in scrapers/jobs.py |
| HN Who's Hiring | httpx | Algolia API, monthly thread |
| Indeed | Playwright | Headless Chromium, bypasses 403 |
| Glassdoor | Playwright | Headless Chromium, bypasses 403 |

**Scraper filters** (in `scrapers/jobs.py`):
- `ROLE_KEYWORDS` — only fetches frontend/Angular/React roles
- `SENIOR_KEYWORDS` — excludes senior/lead/principal/staff roles
- `LOCATION_TARGETS` — SF, NYC, Seattle, Chicago, Boston, Remote

### Windows Event Loop Fix
Playwright requires `ProactorEventLoop` on Windows. The `_run_pw()` helper in `fetch_all_jobs()` runs Playwright scrapers in a thread with an explicit `ProactorEventLoop` to avoid `NotImplementedError` from uvicorn's default `SelectorEventLoop`.

---

## Running the App

### Backend
```bash
cd backend
venv\Scripts\uvicorn main:app --reload
# Runs on http://localhost:8000
```

### Frontend
```bash
cd frontend
ng serve
# Runs on http://localhost:4200
```

### First time setup
```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\pip install -r requirements.txt
venv\Scripts\playwright install chromium

# Frontend
cd frontend
npm install
```

---

## Key Frontend Patterns

- **`applicationsChanged$`** — Subject in `ApiService` that fires on any create/update/delete. Dashboard and Applications page subscribe to it to refresh live without a page reload.
- **`hideTracked`** signal in job-postings — hides already-tracked jobs from the list by default. Toggle "Hide tracked" checkbox to show them.
- **Profile pic** — stored as base64 in `localStorage` under key `profile_pic`. Click avatar in topbar to change.
- **Topbar** — reads current route and sets both the displayed page title and the browser tab title via Angular's `Title` service.
- **Source grouping in table view** — jobs are grouped by source (LinkedIn, Glassdoor, etc.) with brand logo + color header rows. Group rows are collapsible. Source tabs at the top let you scope to one source without hiding other tab counts.
- **Multi-select source filter** — source filter is a multi-select checkbox set; selecting multiple sources ANDs them as an OR filter (show jobs from any selected source).
- **`trackAndAdd`** — clicking a status in the job detail popup auto-creates an application and marks the job as tracked in one step.

---

## Theming

The app supports **dark mode** (default) and **light mode**, toggled via the sun/moon button in the topbar.

In light mode, five **accent color themes** are available via a dropdown in the topbar:

| Name | Color |
|---|---|
| Midnight | Indigo `#4f46e5` |
| Blossom | Pink `#ec4899` |
| Sunrise | Yellow `#ca8a04` |
| Ember | Orange `#f97316` |
| Forest | Green `#16a34a` |

**How it works:**
- `ThemeService` (`services/theme.ts`) holds `isDark` and `accent` as Angular signals.
- On change, it sets `data-theme="dark|light"` on `<html>` and writes `--brand` as a CSS custom property.
- All tinted UI elements use `color-mix(in srgb, var(--brand) X%, transparent)` so they respond to accent changes automatically.
- Tailwind utilities (`text-indigo-*`, `border-indigo-500`, etc.) are remapped to `var(--brand)` inside the `[data-theme="light"]` block in `styles.css`.
- Preferences persist to `localStorage` keys `theme` and `accent`.
- Accent themes are **light-mode only**; dark mode always uses indigo.

---

## DB File Location
`d:\ATS\backend\ats.db` — open with [DB Browser for SQLite](https://sqlitebrowser.org/) to inspect data directly.
