"""
IMTS Exhibitor Gallery Scraper with Selenium for JavaScript rendering.
Handles 'Load more results' button by simulating clicks.
"""

import requests
from bs4 import BeautifulSoup
import time
import csv
import re
import json
from urllib.parse import urljoin
import argparse

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import TimeoutException, NoSuchElementException
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

START_URL = "https://directory.imts.com/8_0/explore/exhibitor-gallery.cfm?featured=false"

def get_driver():
    """Create a headless Chrome WebDriver."""
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    return webdriver.Chrome(options=options)


def scrape_with_selenium(url, max_loads=50, wait_time=10):
    """
    Scrape exhibitor gallery using Selenium.
    Clicks 'Load more results' button repeatedly to load all exhibitors.
    """
    if not SELENIUM_AVAILABLE:
        raise RuntimeError("Selenium is not installed. Install with: pip install selenium")
    
    driver = None
    try:
        driver = get_driver()
        driver.get(url)
        time.sleep(3)  # Initial page load
        
        exhibitors = []
        load_count = 0
        
        while load_count < max_loads:
            # Wait for content to load
            try:
                WebDriverWait(driver, wait_time).until(
                    EC.presence_of_all_elements_located((By.TAG_NAME, "a"))
                )
            except TimeoutException:
                print(f"Timeout waiting for content after {load_count} loads")
                break
            
            # Parse current page content
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            items = parse_exhibitors_from_rendered_page(soup)
            if items:
                for item in items:
                    if item['url'] not in [e['url'] for e in exhibitors]:
                        exhibitors.append(item)
                print(f"Load #{load_count}: Found {len(items)} items (Total: {len(exhibitors)})")
            
            # Try to find and click 'Load more results' button
            try:
                load_more_btn = driver.find_element(By.XPATH, 
                    "//button[contains(text(), 'Load more')] | //button[contains(text(), 'load more')] | //a[contains(text(), 'Load more')] | //a[contains(text(), 'load more')]")
                driver.execute_script("arguments[0].scrollIntoView(true);", load_more_btn)
                time.sleep(1)
                load_more_btn.click()
                print(f"  -> Clicked 'Load more' button")
                time.sleep(2)  # Wait for new content to load
                load_count += 1
            except NoSuchElementException:
                print("No more 'Load more' button found - reached end")
                break
        
        return exhibitors
    
    finally:
        if driver:
            driver.quit()


def parse_exhibitors_from_rendered_page(soup):
    """Extract exhibitor links from rendered page."""
    exhibitors = []
    seen_urls = set()
    
    # Look for links with /exhibitor/ in href
    for a in soup.find_all('a', href=True):
        href = a['href']
        if '/exhibitor/' in href:
            name = a.get_text(strip=True)
            if name and len(name) > 1:  # Skip empty names
                url = urljoin(START_URL, href)
                if url not in seen_urls:
                    seen_urls.add(url)
                    exhibitors.append({'name': name, 'url': url})
    
    return exhibitors


def save_excel(items, path='imts_exhibitors.xlsx'):
    """Save results to Excel file."""
    try:
        import pandas as pd
    except ImportError:
        raise RuntimeError('pandas is required. Install with: pip install pandas openpyxl')
    df = pd.DataFrame(items)
    df.to_excel(path, index=False)


def save_csv(items, path='imts_exhibitors.csv'):
    """Save results to CSV file."""
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['name', 'url'])
        writer.writeheader()
        for it in items:
            writer.writerow(it)


def main():
    parser = argparse.ArgumentParser(
        description='IMTS Exhibitor Gallery Scraper (Selenium-based for JavaScript rendering)'
    )
    parser.add_argument('--url', default=START_URL, help='Gallery URL to scrape')
    parser.add_argument('--out', default='imts_exhibitors', help='Output filename (without extension)')
    parser.add_argument('--excel', action='store_true', help='Save to Excel (default: CSV)')
    parser.add_argument('--max-loads', type=int, default=50, help='Max "Load more" clicks')
    parser.add_argument('--wait-time', type=int, default=10, help='Wait time for elements (seconds)')
    args = parser.parse_args()
    
    print("=== IMTS Exhibitor Gallery Scraper (Selenium) ===\n")
    
    try:
        results = scrape_with_selenium(args.url, max_loads=args.max_loads, wait_time=args.wait_time)
        print(f"\nTotal exhibitors found: {len(results)}\n")
        
        # Determine output format
        if args.excel:
            out_file = args.out if args.out.endswith('.xlsx') else (args.out + '.xlsx')
            save_excel(results, out_file)
        else:
            out_file = args.out if args.out.endswith('.csv') else (args.out + '.csv')
            save_csv(results, out_file)
        
        print(f"Results saved to: {out_file}\n")
        
        # Show sample
        print("Sample data (first 5):")
        for i, r in enumerate(results[:5], 1):
            print(f"{i}. {r['name'][:50]}")
            print(f"   {r['url'][:70]}")
        
    except Exception as e:
        print(f"Error: {e}")
        if "Selenium" in str(e):
            print("\nTo use Selenium scraper, install:")
            print("  pip install selenium")
            print("\nAlso install chromedriver (auto-install):")
            print("  pip install webdriver-manager")


if __name__ == '__main__':
    main()
