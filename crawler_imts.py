import requests
from bs4 import BeautifulSoup
import time
import csv
import re
from urllib.parse import urljoin
import json

START_URL = "https://directory.imts.com/8_0/explore/exhibitor-gallery.cfm?featured=false"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; IMTS-crawler/1.0; +https://example.com)"
}


def fetch_page(session, url, retries=3, backoff=1.0):
    for attempt in range(1, retries + 1):
        try:  

            
            resp = session.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            return resp.text
        except Exception as e:
            if attempt == retries:
                raise
            time.sleep(backoff * attempt)


def parse_exhibitors(soup, base_url):
    exhibitors = []
    seen = set()

    # Strategy 1: links that contain "exhibitor" in the href
    for a in soup.find_all('a', href=True):
        href = a['href']
        if re.search(r'exhibitor', href, re.I):
            url = urljoin(base_url, href)
            name = a.get_text(strip=True)
            if not name:
                # try headings inside
                heading = a.find(['h1', 'h2', 'h3', 'h4', 'h5'])
                if heading:
                    name = heading.get_text(strip=True)
            if not name:
                # try parent
                name = a.parent.get_text(strip=True)[:100]
            key = (name, url)
            if key not in seen:
                seen.add(key)
                exhibitors.append({"name": name, "url": url})

    # Strategy 2: find cards / elements with class names containing exhibitor/exhibit
    if not exhibitors:
        for c in soup.find_all(class_=re.compile(r'exhibit|exhibitor|card', re.I)):
            # try to find link and name inside
            a = c.find('a', href=True)
            if a:
                href = a['href']
                url = urljoin(base_url, href)
                name = a.get_text(strip=True) or c.get_text(strip=True)[:120]
                key = (name, url)
                if key not in seen:
                    seen.add(key)
                    exhibitors.append({"name": name, "url": url})

    # Strategy 3: fallback - anchors with long text (likely company names)
    if not exhibitors:
        for a in soup.find_all('a', href=True):
            text = a.get_text(strip=True)
            if text and len(text) > 2 and len(text) < 120:
                url = urljoin(base_url, a['href'])
                key = (text, url)
                if key not in seen:
                    seen.add(key)
                    exhibitors.append({"name": text, "url": url})

    return exhibitors


def fetch_exhibitor_details(session, url):
    """Fetch exhibitor detail page and try to extract basic info like name and booth."""
    html = fetch_page(session, url)
    soup = BeautifulSoup(html, 'html.parser')
    data = {"url": url, "name": None, "booth": None}

    # try to get title or h1
    title = soup.find(['h1', 'h2'])
    if title:
        data['name'] = title.get_text(strip=True)

    # look for explicit booth elements
    booth_el = None
    # common class names
    for cls in ['booth', 'booth-number', 'stand', 'stand-number', 'boothNo']:
        booth_el = soup.find(class_=re.compile(cls, re.I))
        if booth_el:
            break

    if booth_el:
        text = booth_el.get_text(' ', strip=True)
        m = re.search(r'\bBooth\b[:#\s]*([\w-]+)', text, re.I)
        if m:
            data['booth'] = m.group(1)
        else:
            data['booth'] = text

    # fallback: search anywhere for 'Booth' text and extract number nearby
    if not data['booth']:
        txt = soup.get_text(separator=' ', strip=True)
        m = re.search(r'Booth[:#\s]*([\w-]+)', txt, re.I)
        if m:
            data['booth'] = m.group(1)

    # try to ensure name exists: use url slug if missing
    if not data['name']:
        # get last part of URL
        data['name'] = url.rstrip('/').split('/')[-1].replace('-', ' ')

    return data


def find_next_page(soup, base_url):
    # rel=next
    a = soup.find('a', attrs={'rel': 'next'})
    if a and a.get('href'):
        return urljoin(base_url, a['href'])

    # links with text Next, next, 다음, '>'
    a = soup.find('a', string=re.compile(r'next|다음|>', re.I))
    if a and a.get('href'):
        return urljoin(base_url, a['href'])

    # look for pagination containers and active -> next sibling
    for nav in soup.find_all(class_=re.compile(r'pagination|pager|paging', re.I)):
        current = nav.find(class_=re.compile(r'active|current', re.I))
        if current:
            nxt = current.find_next('a', href=True)
            if nxt:
                return urljoin(base_url, nxt['href'])

    return None


def find_load_more_endpoint(soup, base_url):
    """Try to find a 'load more' AJAX endpoint URL from the page."""
    # Look for buttons/links with load-more class or text
    btn = soup.find(attrs={'class': re.compile(r'load[-_ ]?more|more[-_ ]?results', re.I)})
    if btn:
        for attr in ['data-url', 'data-href', 'href', 'data-remote', 'data-src', 'data-endpoint']:
            if btn.get(attr):
                return urljoin(base_url, btn.get(attr))

    # Look for an element with text 'Load more' or similar
    a = soup.find('a', string=re.compile(r'load more|more results|load more results', re.I))
    if a and a.get('href'):
        return urljoin(base_url, a['href'])

    # Inspect script tags for potential XHR endpoints
    for script in soup.find_all('script'):
        txt = script.string or script.get_text()
        if not txt:
            continue
        for m in re.finditer(r"\/(8_0\/[^\"'\s>]+)", txt):
            candidate = 'https://directory.imts.com/' + m.group(1)
            return candidate

    return None


def fetch_more_via_endpoint(session, endpoint, base_url, delay=1.0, max_calls=50):
    """Call an AJAX-like endpoint repeatedly trying common parameters until no new results."""
    results = []
    seen_urls = set()

    # parameter strategies
    params_list = []
    # try query parameter increments
    for key in ['start', 'offset', 'page', 'p']:
        params_list.append((key, 0, 24))

    for key, start, step in params_list:
        current = start
        calls = 0
        while calls < max_calls:
            calls += 1
            params = {key: current}
            try:
                resp = session.get(endpoint, params=params, headers=HEADERS, timeout=15)
                if resp.status_code != 200:
                    break
                # server may return JSON or HTML
                ct = resp.headers.get('Content-Type', '')
                if 'json' in ct:
                    payload = resp.json()
                    html = ''
                    # try to extract html field
                    if isinstance(payload, dict):
                        for v in payload.values():
                            if isinstance(v, str) and '<' in v:
                                html = v
                                break
                    if not html:
                        # cannot parse
                        break
                else:
                    html = resp.text

                soup = BeautifulSoup(html, 'html.parser')
                items = parse_exhibitors(soup, base_url)
                new_found = 0
                for it in items:
                    if it['url'] not in seen_urls:
                        seen_urls.add(it['url'])
                        results.append(it)
                        new_found += 1

                if new_found == 0:
                    break

                current += step
                time.sleep(delay)
            except Exception:
                break

        if results:
            break

    return results


def scrape(start_url=START_URL, delay=1.0, max_pages=50):
    session = requests.Session()
    url = start_url
    all_exhibitors = []
    page_count = 0

    while url and page_count < max_pages:
        print(f"Fetching: {url}")
        html = fetch_page(session, url)
        soup = BeautifulSoup(html, 'html.parser')
        exhibitors = parse_exhibitors(soup, url)
        if exhibitors:
            all_exhibitors.extend(exhibitors)
        else:
            print("No exhibitors found on this page (parser fallback may be needed).")

        # try load-more AJAX endpoint
        load_more = find_load_more_endpoint(soup, url)
        if load_more:
            print(f"Found load-more endpoint: {load_more}")
            more = fetch_more_via_endpoint(session, load_more, url, delay=delay)
            if more:
                all_exhibitors.extend(more)

        next_url = find_next_page(soup, url)
        if not next_url or next_url == url:
            break

        url = next_url
        page_count += 1
        time.sleep(delay)

    # deduplicate by url
    seen = set()
    uniq = []
    for e in all_exhibitors:
        if e['url'] not in seen:
            seen.add(e['url'])
            uniq.append(e)

    return uniq


def save_csv(items, path='imts_exhibitors.csv'):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['name', 'url'])
        writer.writeheader()
        for it in items:
            writer.writerow(it)


def save_excel(items, path='imts_exhibitors.xlsx'):
    try:
        import pandas as pd
    except Exception:
        raise RuntimeError('pandas is required to save Excel files. Install with pip install pandas openpyxl')
    df = pd.DataFrame(items)
    df.to_excel(path, index=False)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='IMTS exhibitor gallery scraper (BeautifulSoup)')
    parser.add_argument('--start', default=START_URL, help='Start URL')
    parser.add_argument('--out', default='imts_exhibitors.csv', help='Output filename (csv or xlsx)')
    parser.add_argument('--delay', type=float, default=1.0, help='Delay between page requests')
    parser.add_argument('--max-pages', type=int, default=50, help='Max pages to follow')
    parser.add_argument('--excel', action='store_true', help='Save to Excel instead of CSV')
    parser.add_argument('--details', action='store_true', help='Fetch exhibitor detail pages for booth info')
    args = parser.parse_args()

    results = scrape(start_url=args.start, delay=args.delay, max_pages=args.max_pages)
    print(f"Found {len(results)} unique exhibitors")

    if args.details:
        session = requests.Session()
        detailed = []
        for r in results:
            try:
                d = fetch_exhibitor_details(session, r['url'])
            except Exception as e:
                print(f"detail fetch failed for {r['url']}: {e}")
                d = {'url': r['url'], 'name': r.get('name'), 'booth': None}
            merged = {'name': d.get('name') or r.get('name'), 'url': r['url'], 'booth': d.get('booth')}
            detailed.append(merged)
        results = detailed

    if args.excel:
        out = args.out if args.out.lower().endswith('.xlsx') else (args.out.rsplit('.',1)[0] + '.xlsx')
        save_excel(results, path=out)
    else:
        out = args.out if args.out.lower().endswith('.csv') else (args.out.rsplit('.',1)[0] + '.csv')
        save_csv(results, path=out)
    print(f"Saved to {out}")
