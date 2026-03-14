import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, urldefrag
from collections import deque
import database


HEADERS = {"User-Agent": "WikiScraper/1.0 (educational project)"}

# File extensions to skip (not HTML pages)
SKIP_EXTENSIONS = {
    ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp",
    ".zip", ".tar", ".gz", ".rar", ".exe", ".dmg",
    ".mp3", ".mp4", ".avi", ".mov", ".wav",
    ".css", ".js", ".xml", ".json", ".rss", ".atom"
}

# URL path segments that indicate non-content pages
SKIP_SEGMENTS = {
    "login", "logout", "register", "signup", "wp-login", "wp-admin",
    "admin", "account", "cart", "checkout", "search", "tag", "feed",
    "wp-content", "wp-includes", "wp-json", "xmlrpc"
}


def get_page_html(url):
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return response.text


def is_valid_internal_link(href, base_netloc):
    """Return True if this href is a scrapeable internal page link."""
    if not href or href.startswith(("javascript:", "mailto:", "tel:", "#")):
        return False

    parsed = urlparse(href)

    # Must be same domain
    if parsed.netloc and parsed.netloc != base_netloc:
        return False

    path = parsed.path.lower()

    # Skip known non-HTML extensions
    for ext in SKIP_EXTENSIONS:
        if path.endswith(ext):
            return False

    # Skip known admin/utility segments
    segments = set(path.strip("/").split("/"))
    if segments & SKIP_SEGMENTS:
        return False

    return True


def extract_internal_links(html, page_url):
    """Return unique internal links from any website (not just MediaWiki)."""
    soup = BeautifulSoup(html, "html.parser")
    parsed_base = urlparse(page_url)
    base_netloc = parsed_base.netloc
    base_root = f"{parsed_base.scheme}://{parsed_base.netloc}"

    links = set()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()

        # Resolve relative URLs
        if href.startswith("/"):
            href = base_root + href
        elif not href.startswith("http"):
            href = urljoin(page_url, href)

        # Strip fragment
        href, _ = urldefrag(href)

        if is_valid_internal_link(href, base_netloc):
            links.add(href)

    return list(links)


def extract_title(html):
    soup = BeautifulSoup(html, "html.parser")
    # Try MediaWiki heading first, then standard h1
    tag = (
        soup.find("h1", {"id": "firstHeading"})
        or soup.find("h1")
    )
    if tag:
        return tag.get_text(strip=True)
    if soup.title:
        return soup.title.get_text(strip=True)
    return "Sin titulo"


def extract_content(html):
    soup = BeautifulSoup(html, "html.parser")

    # Remove noise tags
    for tag in soup(["script", "style", "nav", "header", "footer",
                     "aside", "form", "iframe", "noscript"]):
        tag.decompose()

    # Try common wiki/article content containers
    content = (
        soup.find("div", {"id": "mw-content-text"})       # MediaWiki
        or soup.find("div", {"id": "bodyContent"})          # MediaWiki alt
        or soup.find("article")                             # HTML5 article
        or soup.find("div", {"id": "content"})              # generic
        or soup.find("div", {"class": "content"})           # generic
        or soup.find("main")                                # HTML5 main
        or soup.find("body")                                # fallback
    )

    if content:
        return content.get_text(separator=" ", strip=True)[:50000]
    return ""


def extract_categories(html):
    soup = BeautifulSoup(html, "html.parser")
    categories = []

    # MediaWiki categories
    cat_div = soup.find("div", {"id": "mw-normal-catlinks"})
    if cat_div:
        for a in cat_div.find_all("a"):
            text = a.get_text(strip=True)
            if text and text.lower() != "categories":
                categories.append(text)
        return categories

    # Breadcrumbs as fallback category
    breadcrumb = (
        soup.find(attrs={"aria-label": "breadcrumb"})
        or soup.find(class_=lambda c: c and "breadcrumb" in c)
    )
    if breadcrumb:
        for a in breadcrumb.find_all("a"):
            text = a.get_text(strip=True)
            if text:
                categories.append(text)

    return categories


def scrape_wiki(start_url, max_pages=50, session_id=None):
    """
    Two-phase scraper for any website:
      Phase 1 - BFS to discover ALL available internal links.
      Phase 2 - Scrape the content of each discovered URL.
    """

    # ── Phase 1: BFS link discovery ─────────────────────────────────────────
    _progress(session_id, {
        "status": "discovering",
        "current_page": "Descubriendo todos los enlaces disponibles...",
        "current_url": start_url,
        "percentage": 0,
        "total_pages": 0,
        "scraped_pages": 0,
        "translated_pages": 0,
        "links_found": 0
    })

    discovered = []
    visited = set()
    queued = set([start_url])
    queue = deque([start_url])

    while queue and len(discovered) < max_pages:
        url = queue.popleft()
        if url in visited:
            continue
        visited.add(url)

        html = None
        try:
            html = get_page_html(url)
        except Exception as e:
            _log(f"Discovery fetch error: {e}")
            continue

        links = []
        try:
            links = extract_internal_links(html, url)
        except Exception as e:
            _log(f"Link extraction error: {e}")

        discovered.append(url)

        # Enqueue new links — always, regardless of what comes after
        for link in links:
            if link not in queued:
                queued.add(link)
                queue.append(link)

        _progress(session_id, {
            "status": "discovering",
            "current_page": f"Explorando... ({len(discovered)} enlaces encontrados)",
            "current_url": url,
            "links_found": len(discovered),
            "percentage": 0
        })

    total = len(discovered)

    _progress(session_id, {
        "status": "scraping",
        "total_pages": total,
        "links_found": total,
        "current_page": f"{total} paginas descubiertas. Extrayendo contenido...",
        "current_url": start_url,
        "percentage": 0
    })

    # ── Phase 2: Scrape content of each discovered URL ───────────────────────
    pages = []

    for i, url in enumerate(discovered):
        try:
            html = get_page_html(url)
            title = extract_title(html)
            content = extract_content(html)
            categories = extract_categories(html)
            links = extract_internal_links(html, url)

            page_data = {
                "url": url,
                "title": title,
                "content": content,
                "links": links[:50],
                "categories": categories,
                "translated": False
            }

            database.insert_page(page_data)
            pages.append(page_data)

            for cat in categories:
                database.insert_category({"name": cat})

        except Exception as e:
            _log(f"Scrape error on {url}: {e}")
            continue

        _progress(session_id, {
            "status": "scraping",
            "scraped_pages": len(pages),
            "current_page": pages[-1]["title"],
            "current_url": url,
            "percentage": round((len(pages) / total) * 50, 1)
        })

    return pages


# ── Helpers ──────────────────────────────────────────────────────────────────

def _progress(session_id, data):
    try:
        if session_id:
            database.update_progress(session_id, data)
    except Exception:
        pass


def _log(msg):
    try:
        print(msg)
    except Exception:
        pass
