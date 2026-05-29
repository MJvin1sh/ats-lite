"""
Multi-source job scraper.
HTTP sources: HN Who's Hiring (Algolia), LinkedIn guest API, Greenhouse ATS boards.
Playwright sources: Indeed, Glassdoor (bypass 403 via headless browser).
"""
import httpx
import asyncio
import re
from datetime import datetime, timezone
from typing import Optional

VISA_KEYWORDS = [
    "h1b", "h-1b", "visa sponsor", "will sponsor", "sponsorship available",
    "sponsorship provided", "work authorization", "work visa",
]
LOCATION_TARGETS = {
    "san jose", "san francisco", "sf", "bay area", "silicon valley",
    "new york", "nyc", "chicago", "boston", "seattle", "remote",
}
ROLE_KEYWORDS = [
    "frontend", "front-end", "front end", "angular", "react", "vue",
    "software engineer", "software developer", "web developer", "ui engineer",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}


def _matches_location(text: str) -> bool:
    t = text.lower()
    return any(loc in t for loc in LOCATION_TARGETS)


def _mentions_visa(text: str) -> bool:
    t = text.lower()
    return any(kw in t for kw in VISA_KEYWORDS)


SENIOR_KEYWORDS = ["senior", "sr.", "sr ", "lead ", "principal", "staff ", "manager", "director", "head of"]

def _matches_role(text: str) -> bool:
    t = text.lower()
    if any(kw in t for kw in SENIOR_KEYWORDS):
        return False
    return any(kw in t for kw in ROLE_KEYWORDS)


# ---------------------------------------------------------------------------
# HN Who's Hiring — Algolia API (always free, no key)
# ---------------------------------------------------------------------------
async def fetch_hn_jobs(client: httpx.AsyncClient) -> list[dict]:
    # Find the latest "Who is Hiring?" post
    search_url = (
        "https://hn.algolia.com/api/v1/search_by_date"
        "?query=Ask+HN+Who+is+hiring&tags=story,ask_hn&hitsPerPage=1"
    )
    r = await client.get(search_url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    hits = r.json().get("hits", [])
    if not hits:
        return []
    post_id = hits[0]["objectID"]

    # Fetch all comments (job listings) from that post
    comments_url = (
        f"https://hn.algolia.com/api/v1/search"
        f"?tags=comment,story_{post_id}&hitsPerPage=500"
    )
    r2 = await client.get(comments_url, headers=HEADERS, timeout=20)
    r2.raise_for_status()
    comments = r2.json().get("hits", [])

    jobs = []
    for c in comments:
        text = c.get("comment_text", "") or ""
        if not (_matches_role(text) and _matches_location(text)):
            continue

        # Parse "Company | Role | Location | ..." from first line
        first_line = re.sub(r"<[^>]+>", "", text.split("\n")[0]).strip()
        parts = [p.strip() for p in re.split(r"\|", first_line)]
        company = parts[0] if parts else "Unknown"
        title = parts[1] if len(parts) > 1 else "Software Engineer"
        location = parts[2] if len(parts) > 2 else "Remote"

        jobs.append({
            "title": title,
            "company": company,
            "location": location,
            "url": f"https://news.ycombinator.com/item?id={c['objectID']}",
            "source": "HN Who's Hiring",
            "salary": None,
            "description": re.sub(r"<[^>]+>", "", text)[:2000],
            "posted_date": c.get("created_at", "")[:10],
            "visa_sponsor": _mentions_visa(text),
        })
    return jobs



# ---------------------------------------------------------------------------
# USAJobs — free government API (no key needed for basic search)
# ---------------------------------------------------------------------------
async def fetch_usajobs(client: httpx.AsyncClient) -> list[dict]:
    base = "https://data.usajobs.gov/api/search"
    params = {
        "Keyword": "frontend developer angular",
        "LocationName": "San Francisco, CA;New York, NY;Chicago, IL;Boston, MA;Seattle, WA",
        "ResultsPerPage": 50,
        "Fields": "Min",
    }
    headers = {
        **HEADERS,
        "Host": "data.usajobs.gov",
        "User-Agent": "ats-lite-app@example.com",
        "Authorization-Key": "",  # empty key still returns results for public listings
    }
    try:
        r = await client.get(base, params=params, headers=headers, timeout=15)
        r.raise_for_status()
        results = r.json().get("SearchResult", {}).get("SearchResultItems", [])
    except Exception:
        return []

    jobs = []
    for item in results:
        mv = item.get("MatchedObjectDescriptor", {})
        title = mv.get("PositionTitle", "")
        location_list = mv.get("PositionLocation", [{}])
        location = location_list[0].get("LocationName", "") if location_list else ""
        description = mv.get("QualificationSummary", "") or ""
        salary_min = mv.get("PositionRemuneration", [{}])[0].get("MinimumRange", "")
        salary_max = mv.get("PositionRemuneration", [{}])[0].get("MaximumRange", "")
        salary = f"${salary_min}–${salary_max}" if salary_min else None
        url = mv.get("PositionURI", "") or mv.get("ApplyURI", [""])[0]

        jobs.append({
            "title": title,
            "company": mv.get("OrganizationName", "US Government"),
            "location": location,
            "url": url,
            "source": "USAJobs",
            "salary": salary,
            "description": description[:2000],
            "posted_date": mv.get("PublicationStartDate", "")[:10],
            "visa_sponsor": False,  # government jobs don't sponsor
        })
    return jobs


# ---------------------------------------------------------------------------
# LinkedIn public job search (unauthenticated JSON endpoint)
# ---------------------------------------------------------------------------
async def fetch_linkedin_jobs(client: httpx.AsyncClient) -> list[dict]:
    keywords = "frontend+developer+angular"
    locations = [
        "San%20Francisco%2C%20CA", "San%20Jose%2C%20CA",
        "New%20York%2C%20NY", "Chicago%2C%20IL",
        "Boston%2C%20MA", "Seattle%2C%20WA",
    ]
    jobs = []
    for loc in locations:
        url = (
            f"https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
            f"?keywords={keywords}&location={loc}&f_JT=F&start=0"
        )
        try:
            r = await client.get(url, headers=HEADERS, timeout=15)
            if r.status_code != 200:
                continue
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(r.text, "html.parser")
            cards = soup.find_all("li")
            for card in cards[:20]:
                title_el = card.find("h3")
                company_el = card.find("h4")
                location_el = card.find("span", class_=re.compile("job-search-card__location"))
                link_el = card.find("a", href=True)
                if not title_el or not link_el:
                    continue
                title = title_el.get_text(strip=True)
                if not _matches_role(title):
                    continue
                jobs.append({
                    "title": title,
                    "company": company_el.get_text(strip=True) if company_el else "Unknown",
                    "location": location_el.get_text(strip=True) if location_el else loc.replace("%2C%20", ", ").replace("%20", " "),
                    "url": link_el["href"].split("?")[0],
                    "source": "LinkedIn",
                    "salary": None,
                    "description": None,
                    "posted_date": datetime.now(timezone.utc).date().isoformat(),
                    "visa_sponsor": False,  # unknown without reading full description
                })
        except Exception:
            continue
    return jobs


# ---------------------------------------------------------------------------
# Wellfound (AngelList) — public listings via search page JSON
# ---------------------------------------------------------------------------
async def fetch_wellfound_jobs(client: httpx.AsyncClient) -> list[dict]:
    url = "https://wellfound.com/role/l/software-engineer"
    try:
        r = await client.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200:
            return []
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(r.text, "html.parser")
        import json as _json
        # Wellfound embeds __NEXT_DATA__ JSON
        script = soup.find("script", id="__NEXT_DATA__")
        if not script:
            return []
        data = _json.loads(script.string)
        listings = (
            data.get("props", {})
            .get("pageProps", {})
            .get("jobListings", [])
        )
        jobs = []
        for item in listings[:40]:
            title = item.get("title", "")
            description = item.get("description", "") or ""
            location = item.get("locationNames", ["Remote"])[0] if item.get("locationNames") else "Remote"
            if not _matches_role(f"{title} {description}"):
                continue
            if not _matches_location(location):
                continue
            jobs.append({
                "title": title,
                "company": item.get("startupName", "Unknown"),
                "location": location,
                "url": f"https://wellfound.com/jobs/{item.get('id', '')}",
                "source": "Wellfound",
                "salary": item.get("salary"),
                "description": description[:2000],
                "posted_date": item.get("liveStartAt", "")[:10],
                "visa_sponsor": _mentions_visa(description),
            })
        return jobs
    except Exception:
        return []


# ---------------------------------------------------------------------------
# Greenhouse — public job board API, no auth required
# Covers reputable startups/scaleups that use Greenhouse ATS
# ---------------------------------------------------------------------------
GREENHOUSE_COMPANIES = [
    # Fintech / payments
    ("stripe", "Stripe"),
    ("brex", "Brex"),
    ("robinhood", "Robinhood"),
    ("chime", "Chime"),
    ("instacart", "Instacart"),
    # Data / infrastructure
    ("databricks", "Databricks"),
    ("datadog", "Datadog"),
    ("mongodb", "MongoDB"),
    ("cloudflare", "Cloudflare"),
    ("twilio", "Twilio"),
    ("amplitude", "Amplitude"),
    ("mixpanel", "Mixpanel"),
    # Productivity / SaaS
    ("figma", "Figma"),
    ("airtable", "Airtable"),
    ("lattice", "Lattice"),
    ("intercom", "Intercom"),
    ("dropbox", "Dropbox"),
    ("squarespace", "Squarespace"),
    # Consumer tech
    ("duolingo", "Duolingo"),
    ("reddit", "Reddit"),
    ("lyft", "Lyft"),
    # HR / ops
    ("gusto", "Gusto"),
]


async def fetch_greenhouse_jobs(client: httpx.AsyncClient) -> list[dict]:
    jobs = []
    today = datetime.now(timezone.utc).date().isoformat()

    async def _fetch_company(slug: str, display_name: str) -> list[dict]:
        url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"
        try:
            r = await client.get(url, headers=HEADERS, timeout=12)
            if r.status_code != 200:
                return []
            listings = r.json().get("jobs", [])
        except Exception:
            return []

        results = []
        for item in listings:
            title = item.get("title", "")
            if not _matches_role(title):
                continue
            location_list = item.get("offices", []) or item.get("location", {})
            if isinstance(location_list, list) and location_list:
                location = location_list[0].get("name", "")
            elif isinstance(location_list, dict):
                location = location_list.get("name", "")
            else:
                location = ""
            if location and not _matches_location(location):
                continue
            job_url = item.get("absolute_url", "") or f"https://boards.greenhouse.io/{slug}/jobs/{item.get('id', '')}"
            results.append({
                "title": title,
                "company": display_name,
                "location": location or "Unknown",
                "url": job_url,
                "source": "Greenhouse",
                "salary": None,
                "description": None,
                "posted_date": today,
                "visa_sponsor": False,
            })
        return results

    tasks = [_fetch_company(slug, name) for slug, name in GREENHOUSE_COMPANIES]
    company_results = await asyncio.gather(*tasks, return_exceptions=True)
    for r in company_results:
        if isinstance(r, list):
            jobs.extend(r)
    return jobs


# ---------------------------------------------------------------------------
# Indeed — Playwright (bypasses 403, headless Chromium)
# ---------------------------------------------------------------------------
INDEED_SEARCHES = [
    ("frontend developer angular", "San Francisco, CA"),
    ("frontend developer angular", "New York, NY"),
    ("frontend developer angular", "Seattle, WA"),
    ("frontend developer angular", "Chicago, IL"),
    ("frontend developer angular", "Boston, MA"),
    ("frontend engineer react angular", "Remote"),
]


async def fetch_indeed_jobs() -> list[dict]:
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return []

    today = datetime.now(timezone.utc).date().isoformat()
    jobs = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="en-US",
        )
        page = await ctx.new_page()

        seen_jks: set[str] = set()
        for query, location in INDEED_SEARCHES:
            try:
                q = query.replace(" ", "+")
                l = location.replace(" ", "+").replace(",", "%2C")
                url = f"https://www.indeed.com/jobs?q={q}&l={l}&sort=date&fromage=14"
                await page.goto(url, wait_until="domcontentloaded", timeout=20000)
                await page.wait_for_timeout(2500)

                results = await page.evaluate("""() => {
                    const out = [];
                    document.querySelectorAll('.job_seen_beacon, [data-jk]').forEach(card => {
                        const titleEl = card.querySelector('h2 span[title]');
                        const companyEl = card.querySelector('[data-testid=company-name], .companyName');
                        const locationEl = card.querySelector('[data-testid=text-location], .companyLocation');
                        const linkEl = card.querySelector('h2 a[href*="jk="], h2 a[id*="jobTitle"]');
                        const jk = linkEl ? new URLSearchParams(linkEl.search).get('jk') : null;
                        const salary = card.querySelector('[data-testid=attribute_snippet_testid], .salary-snippet')?.innerText || null;
                        if (titleEl && jk) {
                            out.push({
                                title: titleEl.getAttribute('title') || titleEl.innerText,
                                company: companyEl?.innerText?.trim() || '',
                                location: locationEl?.innerText?.trim() || '',
                                jk,
                                salary: salary?.trim() || null,
                            });
                        }
                    });
                    return out;
                }""")

                for r in results:
                    jk = r.get("jk", "")
                    if not jk or jk in seen_jks:
                        continue
                    title = r.get("title", "")
                    if not _matches_role(title):
                        continue
                    seen_jks.add(jk)
                    jobs.append({
                        "title": title,
                        "company": r.get("company") or "Unknown",
                        "location": r.get("location") or location,
                        "url": f"https://www.indeed.com/viewjob?jk={jk}",
                        "source": "Indeed",
                        "salary": r.get("salary"),
                        "description": None,
                        "posted_date": today,
                        "visa_sponsor": False,
                    })
            except Exception as e:
                print(f"[indeed] {location} failed: {e}")
                continue

        await browser.close()
    return jobs


# ---------------------------------------------------------------------------
# Glassdoor — Playwright (bypasses 403, headless Chromium)
# ---------------------------------------------------------------------------
GLASSDOOR_SEARCHES = [
    # (keyword, locId for SF Bay Area, NY, Seattle, Chicago, Boston)
    ("frontend developer", "1147401", "San Francisco, CA"),
    ("frontend developer", "1132348", "New York, NY"),
    ("frontend developer", "1150505", "Seattle, WA"),
    ("frontend developer", "1128808", "Chicago, IL"),
    ("frontend developer", "1154532", "Boston, MA"),
]


async def fetch_glassdoor_jobs() -> list[dict]:
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return []

    today = datetime.now(timezone.utc).date().isoformat()
    jobs = []
    seen_ids: set[str] = set()

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="en-US",
        )
        page = await ctx.new_page()

        for keyword, loc_id, loc_label in GLASSDOOR_SEARCHES:
            try:
                kw = keyword.replace(" ", "+")
                url = (
                    f"https://www.glassdoor.com/Job/jobs.htm"
                    f"?sc.keyword={kw}&locT=C&locId={loc_id}&jobType="
                )
                await page.goto(url, wait_until="domcontentloaded", timeout=25000)
                await page.wait_for_timeout(4000)

                results = await page.evaluate("""() => {
                    const out = [];
                    document.querySelectorAll('[data-test=jobListing]').forEach(card => {
                        const jobId = card.getAttribute('data-jobid');
                        const titleEl = card.querySelector('a[data-test=job-title]');
                        const companyEl = card.querySelector('.EmployerProfile_compactEmployerName__9MGcV, [data-test=employer-name]');
                        const locationEl = card.querySelector('[data-test=emp-location]');
                        const salaryEl = card.querySelector('[data-test=detailSalary]');
                        if (titleEl && jobId) {
                            out.push({
                                jobId,
                                title: titleEl.innerText.trim(),
                                company: companyEl?.innerText?.trim() || '',
                                location: locationEl?.innerText?.trim() || '',
                                salary: salaryEl?.innerText?.replace(/\\s+/g,' ').trim() || null,
                                href: titleEl.href,
                            });
                        }
                    });
                    return out;
                }""")

                for r in results:
                    job_id = r.get("jobId", "")
                    if not job_id or job_id in seen_ids:
                        continue
                    title = r.get("title", "")
                    if not _matches_role(title):
                        continue
                    seen_ids.add(job_id)
                    jobs.append({
                        "title": title,
                        "company": r.get("company") or "Unknown",
                        "location": r.get("location") or loc_label,
                        "url": r.get("href") or f"https://www.glassdoor.com/job-listing/?jl={job_id}",
                        "source": "Glassdoor",
                        "salary": r.get("salary"),
                        "description": None,
                        "posted_date": today,
                        "visa_sponsor": False,
                    })
            except Exception as e:
                print(f"[glassdoor] {loc_label} failed: {e}")
                continue

        await browser.close()
    return jobs


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _extract_salary(text: str) -> Optional[str]:
    m = re.search(r"\$[\d,]+(?:\s*[-–]\s*\$[\d,]+)?(?:\s*/\s*(?:yr|year|mo|month|hr|hour))?", text, re.I)
    return m.group(0) if m else None


# ---------------------------------------------------------------------------
# Main entry — run all scrapers concurrently
# ---------------------------------------------------------------------------
async def fetch_all_jobs() -> list[dict]:
    # HTTP-based scrapers run concurrently
    async with httpx.AsyncClient(follow_redirects=True) as client:
        http_results = await asyncio.gather(
            fetch_hn_jobs(client),
            fetch_linkedin_jobs(client),
            fetch_greenhouse_jobs(client),
            return_exceptions=True,
        )

    # Playwright scrapers each run in their own thread with a fresh ProactorEventLoop.
    # On Windows, Playwright requires ProactorEventLoop for subprocess transport;
    # threads default to SelectorEventLoop which raises NotImplementedError.
    def _run_pw(coro_fn):
        import sys
        loop = asyncio.ProactorEventLoop() if sys.platform == "win32" else asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(coro_fn())
        finally:
            loop.close()

    pw_results = []
    running_loop = asyncio.get_event_loop()
    for coro_fn, name in [(fetch_indeed_jobs, "Indeed"), (fetch_glassdoor_jobs, "Glassdoor")]:
        try:
            result = await running_loop.run_in_executor(None, _run_pw, coro_fn)
            print(f"[scraper] {name}: {len(result)} jobs")
            pw_results.append(result)
        except Exception as e:
            print(f"[scraper] {name} failed: {e}")
            pw_results.append([])

    jobs = []
    for r in list(http_results) + pw_results:
        if isinstance(r, Exception):
            print(f"[scraper] source failed: {r}")
            continue
        jobs.extend(r)

    # Deduplicate by URL
    seen = set()
    unique = []
    for job in jobs:
        key = job["url"].rstrip("/").lower()
        if key not in seen:
            seen.add(key)
            unique.append(job)

    return unique


# ---------------------------------------------------------------------------
# On-demand description fetcher
# ---------------------------------------------------------------------------
async def _fetch_description_http(url: str) -> Optional[str]:
    """Fetch description via httpx + BeautifulSoup (Greenhouse, LinkedIn, HN)."""
    try:
        from bs4 import BeautifulSoup
        async with httpx.AsyncClient(follow_redirects=True) as client:
            r = await client.get(url, headers=HEADERS, timeout=15)
            if r.status_code != 200:
                return None
            soup = BeautifulSoup(r.text, "html.parser")
            # Greenhouse
            for sel in ["#content", ".job__description", "[class*='job-description']", "article", "main"]:
                el = soup.select_one(sel)
                if el and len(el.get_text(strip=True)) > 100:
                    return el.get_text(separator="\n", strip=True)[:4000]
            return soup.get_text(separator="\n", strip=True)[:4000]
    except Exception:
        return None


async def _fetch_description_playwright(url: str) -> Optional[str]:
    """Fetch description via Playwright (Indeed, Glassdoor)."""
    try:
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            ctx = await browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                ),
                locale="en-US",
            )
            page = await ctx.new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=25000)
            await page.wait_for_timeout(2500)

            text = await page.evaluate("""() => {
                const selectors = [
                    '[class*="jobDescriptionContent"]',
                    '[class*="JobDescription"]',
                    '[data-test="description"]',
                    '[class*="desc"]',
                    '#JobDescriptionContainer',
                    '.jobsearch-jobDescriptionText',
                    'section[class*="description"]',
                ];
                for (const sel of selectors) {
                    const el = document.querySelector(sel);
                    if (el && el.innerText.trim().length > 100)
                        return el.innerText.trim();
                }
                return document.body.innerText.trim().slice(0, 4000);
            }""")
            await browser.close()
            return (text or "")[:4000] or None
    except Exception:
        return None


def fetch_description(url: str, source: str) -> Optional[str]:
    """Synchronous wrapper — runs the right fetcher in its own event loop."""
    import sys
    loop = asyncio.ProactorEventLoop() if sys.platform == "win32" else asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        if source in ("Indeed", "Glassdoor"):
            return loop.run_until_complete(_fetch_description_playwright(url))
        else:
            return loop.run_until_complete(_fetch_description_http(url))
    finally:
        loop.close()
