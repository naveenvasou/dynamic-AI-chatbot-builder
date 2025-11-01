"""
Web scraper for business website content.
Crawls all pages, extracts content, and indexes into vector database.

Usage: python backend/scraper.py
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
from collections import deque
from typing import Set, List, Dict, Any
import time
from config import BUSINESS_WEBSITE_URL
from vector_store import index_documents


def is_same_domain(url: str, base_url: str) -> bool:
    """Check if URL belongs to the same domain as base_url."""
    return urlparse(url).netloc == urlparse(base_url).netloc


def can_fetch(url: str, user_agent: str = "*") -> bool:
    """Check if URL can be fetched according to robots.txt."""
    try:
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        rp = RobotFileParser()
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch(user_agent, url)
    except Exception as e:
        print(f"Error checking robots.txt: {e}")
        return True  # If robots.txt check fails, proceed anyway


def extract_links(soup: BeautifulSoup, base_url: str, current_url: str) -> Set[str]:
    """Extract all internal links from a page."""
    links = set()
    for a_tag in soup.find_all('a', href=True):
        href = a_tag['href']
        # Convert relative URLs to absolute
        absolute_url = urljoin(current_url, href)
        # Remove fragment identifiers
        absolute_url = absolute_url.split('#')[0]
        # Only include same-domain links
        if is_same_domain(absolute_url, base_url):
            links.add(absolute_url)
    return links


def extract_content(soup: BeautifulSoup, url: str) -> Dict[str, str]:
    """
    Extract main content from a page.

    Returns:
        Dictionary with 'title' and 'content' keys
    """
    # Extract title
    title = ""
    if soup.title:
        title = soup.title.string or ""
    title = title.strip()

    # Remove unwanted tags
    for tag in soup(['script', 'style', 'nav', 'header', 'footer', 'aside']):
        tag.decompose()

    # Try to find main content area
    content_candidates = [
        soup.find('main'),
        soup.find('article'),
        soup.find('div', class_='content'),
        soup.find('div', id='content'),
        soup.find('body')
    ]

    content_element = None
    for candidate in content_candidates:
        if candidate:
            content_element = candidate
            break

    # Extract text
    if content_element:
        text = content_element.get_text(separator=' ', strip=True)
    else:
        text = soup.get_text(separator=' ', strip=True)

    # Clean up whitespace
    text = ' '.join(text.split())

    return {
        'title': title,
        'content': text
    }


def chunk_document(text: str, max_chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """
    Split text into chunks with overlap, preserving sentence boundaries.

    Args:
        text: The text to chunk
        max_chunk_size: Maximum characters per chunk
        overlap: Number of characters to overlap between chunks

    Returns:
        List of text chunks
    """
    if not text:
        return []

    # Split into sentences (simple approach)
    sentences = text.replace('! ', '!|').replace('? ', '?|').replace('. ', '.|').split('|')

    chunks = []
    current_chunk = ""

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        # If adding this sentence would exceed max size
        if len(current_chunk) + len(sentence) > max_chunk_size:
            if current_chunk:
                chunks.append(current_chunk.strip())
                # Start new chunk with overlap from previous chunk
                overlap_text = current_chunk[-overlap:] if len(current_chunk) > overlap else current_chunk
                current_chunk = overlap_text + " " + sentence
            else:
                # Single sentence is too long, split it anyway
                chunks.append(sentence[:max_chunk_size])
                current_chunk = sentence[max_chunk_size:]
        else:
            current_chunk += " " + sentence if current_chunk else sentence

    # Add the last chunk
    if current_chunk:
        chunks.append(current_chunk.strip())

    return chunks


def scrape_website(
    base_url: str,
    max_depth: int = 5,
    max_pages: int = 100,
    timeout: int = 10
) -> List[Dict[str, Any]]:
    """
    Crawl website and extract content.

    Args:
        base_url: Starting URL to crawl
        max_depth: Maximum depth to crawl (default 5)
        max_pages: Maximum number of pages to crawl (default 100)
        timeout: Request timeout in seconds (default 10)

    Returns:
        List of chunk dictionaries: {text, url, page_title, chunk_index}
    """
    print(f"Starting to scrape {base_url}")

    visited: Set[str] = set()
    to_visit = deque([(base_url, 0)])  # (url, depth)
    all_chunks = []
    pages_scraped = 0

    while to_visit and pages_scraped < max_pages:
        url, depth = to_visit.popleft()

        # Skip if already visited or depth exceeded
        if url in visited or depth > max_depth:
            continue

        # Check robots.txt
        if not can_fetch(url):
            print(f"Skipping {url} (blocked by robots.txt)")
            continue

        print(f"Scraping [{depth}]: {url}")
        visited.add(url)

        try:
            # Fetch page
            response = requests.get(url, timeout=timeout, headers={
                'User-Agent': 'Mozilla/5.0 (compatible; ChatbotScraper/1.0)'
            })

            # Skip non-200 responses
            if response.status_code != 200:
                print(f"  Skipped (status {response.status_code})")
                continue

            # Skip non-HTML content
            content_type = response.headers.get('Content-Type', '')
            if 'text/html' not in content_type.lower():
                print(f"  Skipped (not HTML: {content_type})")
                continue

            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')

            # Extract content
            extracted = extract_content(soup, url)
            page_title = extracted['title']
            page_content = extracted['content']

            if not page_content:
                print(f"  No content found")
                continue

            # Chunk the content
            chunks = chunk_document(page_content)
            print(f"  Extracted {len(chunks)} chunks")

            # Store chunks with metadata
            for i, chunk_text in enumerate(chunks):
                all_chunks.append({
                    'text': chunk_text,
                    'url': url,
                    'page_title': page_title,
                    'chunk_index': i
                })

            pages_scraped += 1

            # Extract links for further crawling (if not at max depth)
            if depth < max_depth:
                links = extract_links(soup, base_url, url)
                for link in links:
                    if link not in visited:
                        to_visit.append((link, depth + 1))

            # Be polite - add a small delay
            #time.sleep(0.5)

        except requests.Timeout:
            print(f"  Timeout after {timeout}s")
        except requests.RequestException as e:
            print(f"  Request error: {e}")
        except Exception as e:
            print(f"  Error: {e}")

    print(f"\nScraping complete!")
    print(f"Pages scraped: {pages_scraped}")
    print(f"Total chunks: {len(all_chunks)}")

    return all_chunks


def main():
    """Main function to run the scraper."""
    print("=" * 60)
    print("Web Scraper for AI Chatbot")
    print("=" * 60)

    if BUSINESS_WEBSITE_URL == "https://example.com":
        print("\nWARNING: Please update BUSINESS_WEBSITE_URL in backend/config.py")
        print("Current value is the placeholder: https://example.com")
        response = input("\nDo you want to continue anyway? (y/n): ")
        if response.lower() != 'y':
            print("Exiting. Please update config.py and run again.")
            return

    print(f"\nTarget website: {BUSINESS_WEBSITE_URL}")
    print("This may take several minutes depending on site size...\n")

    # Scrape website
    chunks = scrape_website(BUSINESS_WEBSITE_URL, max_depth = 1,
    max_pages = 10)

    if not chunks:
        print("\nNo content was scraped. Please check:")
        print("1. The website URL is correct")
        print("2. The website is accessible")
        print("3. The website doesn't block scrapers")
        return

    # Index into vector database
    print("\nIndexing chunks into vector database...")
    index_documents(chunks)

    print("\n" + "=" * 60)
    print("Scraping and indexing complete!")
    print("=" * 60)
    print("\nYou can now start the backend server:")
    print("  uvicorn backend.main:app --reload --host 0.0.0.0 --port 3000")


if __name__ == "__main__":
    main()
