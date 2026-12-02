"""
Script to crawl news from Xuan Thuy website
"""
import sys
from pathlib import Path
_BACKEND_DIR = str(Path(__file__).resolve().parents[2])
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

import requests
from bs4 import BeautifulSoup
from models import db, News
from app import app
import time

def crawl_news():
    """Crawl news from Xuan Thuy website"""
    base_url = "https://www.vuonquocgiaxuanthuy.org.vn/tin-tuc"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    all_news_items = []
    
    # Try to crawl multiple pages
    for page in range(1, 4):  # Try first 3 pages
        if page == 1:
            url = base_url
        else:
            url = f"{base_url}?page={page}"
        
        try:
            print(f"[INFO] Fetching news from: {url}")
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            response.encoding = 'utf-8'
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find news items - adjust selectors based on actual HTML structure
            # Common patterns: .news-item, .post, .article-item, etc.
            news_items = soup.find_all(['div', 'article'], class_=lambda x: x and any(
                keyword in str(x).lower() for keyword in ['news', 'post', 'article', 'item', 'tin']
            ))
            
            if not news_items:
                # Try alternative structure
                news_items = soup.select('.news-list > div, .post-list > div, .article-list > div')
            
            print(f"[INFO] Found {len(news_items)} potential news items on page {page}")
            
            if len(news_items) == 0:
                print(f"[INFO] No more news items found, stopping at page {page}")
                break
            
            all_news_items.extend(news_items)
            time.sleep(1)  # Be polite to the server
            
        except requests.exceptions.RequestException as e:
            print(f"[WARNING] Failed to fetch page {page}: {e}")
            break
    
    print(f"[INFO] Total news items collected: {len(all_news_items)}")
    
    added_count = 0
    
    with app.app_context():
        for item in all_news_items:  # Process all items found
            try:
                # Extract title
                title_elem = item.find(['h2', 'h3', 'h4', 'a'], class_=lambda x: x and 'title' in str(x).lower())
                if not title_elem:
                    title_elem = item.find(['h2', 'h3', 'h4'])
                
                title = title_elem.get_text(strip=True) if title_elem else None
                
                if not title or len(title) < 10:
                    continue
                
                # Extract detail link
                link_elem = item.find('a', href=True)
                detail_url = None
                if link_elem:
                    detail_url = link_elem['href']
                    if detail_url and not detail_url.startswith('http'):
                        if detail_url.startswith('//'):
                            detail_url = 'https:' + detail_url
                        elif detail_url.startswith('/'):
                            detail_url = 'https://www.vuonquocgiaxuanthuy.org.vn' + detail_url
                
                # Check if news already exists
                existing = News.query.filter_by(title=title).first()
                if existing:
                    print(f"[SKIP] News already exists: {title[:50]}...")
                    continue
                
                # Fetch full content from detail page
                full_content = title
                image_url = None
                
                if detail_url:
                    try:
                        print(f"  → Fetching detail from: {detail_url}")
                        detail_response = requests.get(detail_url, headers=headers, timeout=10)
                        detail_response.encoding = 'utf-8'
                        detail_soup = BeautifulSoup(detail_response.text, 'html.parser')
                        
                        # Extract main content
                        content_area = detail_soup.find(['article', 'div'], class_=lambda x: x and any(
                            keyword in str(x).lower() for keyword in ['content', 'article', 'post', 'detail', 'body']
                        ))
                        
                        if content_area:
                            # Get all paragraphs
                            paragraphs = content_area.find_all('p')
                            if paragraphs:
                                content_parts = []
                                for p in paragraphs:
                                    text = p.get_text(strip=True)
                                    # Stop at image gallery, statistics, or data sections
                                    if any(keyword in text.lower() for keyword in [
                                        'một số hình ảnh', 'hình ảnh của', 'gallery', 'album ảnh',
                                        'vqg xuân thủy', 'tổng diện tích', 'loài động vật', 'loài thực vật', 'loài chim',
                                        '15.110 ha', '1.583+', '330+', '222+'
                                    ]):
                                        break
                                    # Skip very short lines that might be captions or stats
                                    if len(text) < 20:
                                        continue
                                    if text:
                                        content_parts.append(text)
                                full_content = '\n\n'.join(content_parts)
                        
                        # Extract featured image from content area
                        # First try to find image in content area with specific class
                        img_elem = None
                        if content_area:
                            img_elem = content_area.find('img', class_=lambda x: x and 'aspect-img' in str(x))
                        
                        # If not found, try to find any image in content area
                        if not img_elem and content_area:
                            img_elem = content_area.find('img')
                        
                        # Only use the image if it's not a logo or icon
                        if img_elem:
                            image_url = img_elem.get('src') or img_elem.get('data-src')
                            # Skip logos, icons, and empty images
                            if image_url and 'logo' not in image_url.lower() and 'icon' not in image_url.lower() and len(image_url) > 10:
                                if not image_url.startswith('http'):
                                    if image_url.startswith('//'):
                                        image_url = 'https:' + image_url
                                    elif image_url.startswith('/'):
                                        image_url = 'https://www.vuonquocgiaxuanthuy.org.vn' + image_url
                            else:
                                image_url = None
                        
                        time.sleep(0.5)  # Be polite
                        
                    except Exception as e:
                        print(f"  [WARNING] Failed to fetch detail: {e}")
                        # Fallback to excerpt from list page
                        content_elem = item.find('p')
                        if content_elem:
                            full_content = content_elem.get_text(strip=True)
                else:
                    # No detail link, use excerpt
                    content_elem = item.find('p')
                    if content_elem:
                        full_content = content_elem.get_text(strip=True)
                    
                    # Get image from list
                    img_elem = item.find('img')
                    if img_elem:
                        image_url = img_elem.get('src') or img_elem.get('data-src')
                        if image_url and not image_url.startswith('http'):
                            if image_url.startswith('//'):
                                image_url = 'https:' + image_url
                            elif image_url.startswith('/'):
                                image_url = 'https://www.vuonquocgiaxuanthuy.org.vn' + image_url
                
                # Create new news entry
                news = News(
                    title=title,
                    content=full_content,
                    image=image_url
                )
                
                db.session.add(news)
                added_count += 1
                print(f"[+] Added: {title[:60]}...")
                    
            except Exception as e:
                print(f"[ERROR] Failed to process item: {e}")
                continue
        
        if added_count > 0:
            db.session.commit()
            print(f"\n[SUCCESS] Added {added_count} news articles to database")
        else:
            print("[INFO] No new articles to add")


if __name__ == "__main__":
    crawl_news()
