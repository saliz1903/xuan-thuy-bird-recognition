"""
Crawl birds data from Xuân Thủy website and add to database
"""
import sys
from pathlib import Path
BACKEND_DIR = str(Path(__file__).resolve().parents[2])
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import requests
from bs4 import BeautifulSoup
from app import app, db
from models import Bird
import time
import os
from urllib.parse import urlparse, unquote

def get_scientific_name_from_wikipedia(bird_name_en):
    """Get scientific name from Wikipedia"""
    try:
        search_url = "https://en.wikipedia.org/w/api.php"
        
        # Search for the bird article
        search_params = {
            'action': 'query',
            'format': 'json',
            'list': 'search',
            'srsearch': bird_name_en + ' bird',
            'srlimit': 1
        }
        
        response = requests.get(search_url, params=search_params, timeout=10)
        if response.status_code != 200:
            return None
        
        data = response.json()
        if not data.get('query', {}).get('search'):
            return None
        
        page_title = data['query']['search'][0]['title']
        
        # Get page content to extract scientific name
        content_params = {
            'action': 'query',
            'format': 'json',
            'titles': page_title,
            'prop': 'revisions',
            'rvprop': 'content',
            'rvslots': 'main'
        }
        
        response = requests.get(search_url, params=content_params, timeout=10)
        if response.status_code != 200:
            return None
        
        data = response.json()
        pages = data.get('query', {}).get('pages', {})
        
        for page_id, page_data in pages.items():
            if 'revisions' in page_data:
                content = page_data['revisions'][0]['slots']['main']['*']
                
                # Extract scientific name from infobox
                # Pattern: |binomial = Scientific name or |genus = Genus |species = species
                import re
                
                # Try binomial pattern
                binomial_match = re.search(r'\|\s*binomial\s*=\s*\'\'([^\']+)\'\'', content)
                if binomial_match:
                    return binomial_match.group(1).strip()
                
                # Try taxon pattern
                taxon_match = re.search(r'\|\s*taxon\s*=\s*([A-Z][a-z]+\s+[a-z]+)', content)
                if taxon_match:
                    return taxon_match.group(1).strip()
                
                # Try species pattern
                genus_match = re.search(r'\|\s*genus\s*=\s*([A-Z][a-z]+)', content)
                species_match = re.search(r'\|\s*species\s*=\s*([a-z]+)', content)
                if genus_match and species_match:
                    return f"{genus_match.group(1)} {species_match.group(1)}"
        
        return None
        
    except Exception as e:
        print(f"    ⚠ Error getting scientific name: {str(e)}")
        return None


def search_bird_image_from_flickr(scientific_name):
    """Search bird image from Flickr using scientific name"""
    try:
        # Flickr search URL (no API key needed for public search)
        # We'll use Wikimedia Commons instead which has better bird photos
        search_url = "https://commons.wikimedia.org/w/api.php"
        
        search_params = {
            'action': 'query',
            'format': 'json',
            'list': 'search',
            'srsearch': scientific_name,
            'srnamespace': 6,  # File namespace
            'srlimit': 3
        }
        
        response = requests.get(search_url, params=search_params, timeout=10)
        if response.status_code != 200:
            return None
        
        data = response.json()
        search_results = data.get('query', {}).get('search', [])
        
        if not search_results:
            return None
        
        # Get first image file
        for result in search_results:
            filename = result['title']
            
            # Get image URL
            image_params = {
                'action': 'query',
                'format': 'json',
                'titles': filename,
                'prop': 'imageinfo',
                'iiprop': 'url',
                'iiurlwidth': 800
            }
            
            response = requests.get(search_url, params=image_params, timeout=10)
            if response.status_code != 200:
                continue
            
            data = response.json()
            pages = data.get('query', {}).get('pages', {})
            
            for page_id, page_data in pages.items():
                if 'imageinfo' in page_data and page_data['imageinfo']:
                    image_url = page_data['imageinfo'][0].get('url') or page_data['imageinfo'][0].get('thumburl')
                    if image_url:
                        return image_url
        
        return None
        
    except Exception as e:
        print(f"    ⚠ Flickr search error: {str(e)}")
        return None


def download_image(image_url, bird_name_en, bird_name_vi):
    """Download bird image and save to local folder"""
    if not image_url:
        return None
    
    try:
        # Create images folder if not exists
        BASE_DIR = BACKEND_DIR
        PARENT_DIR = os.path.dirname(BASE_DIR)
        images_dir = os.path.join(PARENT_DIR, 'front end', 'static', 'images', 'birds')
        os.makedirs(images_dir, exist_ok=True)
        
        # Generate filename from bird name
        # Remove special characters and spaces
        safe_name = bird_name_en.lower().replace(' ', '_').replace('-', '_')
        safe_name = ''.join(c for c in safe_name if c.isalnum() or c == '_')
        
        # Get image extension from URL
        parsed_url = urlparse(image_url)
        ext = os.path.splitext(parsed_url.path)[1]
        if not ext or ext not in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
            ext = '.jpg'
        
        filename = f"{safe_name}{ext}"
        filepath = os.path.join(images_dir, filename)
        
        # Download image
        headers = {'User-Agent': 'BirdRecognitionApp/1.0'}
        response = requests.get(image_url, timeout=15, stream=True, headers=headers)
        if response.status_code == 200:
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            # Return relative path for web access
            return f'/static/images/birds/{filename}'
        else:
            print(f"    ⚠ Failed to download image: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"    ⚠ Error downloading image: {str(e)}")
        return None


def crawl_birds_from_xuanthuy():
    """Crawl all birds from Xuân Thủy website"""
    base_url = "https://www.vuonquocgiaxuanthuy.org.vn/he-chim"
    all_birds = []
    
    # Website có 24 trang
    for page in range(1, 25):
        url = f"{base_url}/{page}" if page > 1 else base_url
        print(f"\n🔍 Crawling page {page}/24: {url}")
        
        try:
            response = requests.get(url, timeout=10)
            response.encoding = 'utf-8'
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Get all images first - ảnh có alt text = tên bird
                all_images = soup.find_all('img')
                image_map = {}  # Map bird name to image URL
                
                for img in all_images:
                    alt = img.get('alt', '').strip()
                    src = img.get('src', '').strip()
                    # Only process bird images (have " - " pattern and /images/[number].jpg)
                    if ' - ' in alt and '/images/' in src and any(c.isdigit() for c in src):
                        # Normalize alt text (lowercase for matching)
                        image_map[alt.lower()] = src
                
                # Tìm tất cả các bird items
                # Format: <h4>BIRD NAME EN - TÊN VIỆT</h4>
                bird_headers = soup.find_all('h4')
                
                for header in bird_headers:
                    text = header.get_text().strip()
                    
                    # Skip nếu không phải bird name format
                    if ' - ' not in text:
                        continue
                    
                    # Parse tên
                    parts = text.split(' - ', 1)
                    if len(parts) != 2:
                        continue
                    
                    name_en = parts[0].strip()
                    name_vi = parts[1].strip()
                    
                    # Tìm ảnh từ image_map bằng cách match tên
                    image_url = ''
                    bird_name_lower = text.lower()
                    if bird_name_lower in image_map:
                        image_url = image_map[bird_name_lower]
                        if not image_url.startswith('http'):
                            image_url = 'https://www.vuonquocgiaxuanthuy.org.vn' + image_url
                    
                    print(f"  ✓ {name_vi} ({name_en})")
                    
                    # Get scientific name from Wikipedia
                    print(f"    🔍 Getting info from Wikipedia...")
                    scientific_name = get_scientific_name_from_wikipedia(name_en)
                    
                    # Generate description
                    if scientific_name:
                        print(f"    ✓ Scientific: {scientific_name}")
                        description = f"Loài {name_vi} ({scientific_name}) là một loài chim được ghi nhận tại Vườn Quốc Gia Xuân Thủy, Ninh Bình."
                    else:
                        # Fallback: generate from English name
                        scientific_name = generate_scientific_name(name_en)
                        print(f"    ⚠ Using generated: {scientific_name}")
                        description = f"Loài chim {name_vi} ({name_en}) được ghi nhận tại Vườn Quốc Gia Xuân Thủy."
                    
                    # Download image
                    local_image_path = None
                    
                    # Try Xuân Thủy image first
                    if image_url:
                        print(f"    📥 Downloading from Xuân Thủy...")
                        local_image_path = download_image(image_url, name_en, name_vi)
                    
                    # If no image, search using scientific name
                    if not local_image_path and scientific_name:
                        print(f"    🔍 Searching Wikimedia Commons...")
                        wikimedia_image_url = search_bird_image_from_flickr(scientific_name)
                        if wikimedia_image_url:
                            print(f"    📥 Downloading from Wikimedia...")
                            local_image_path = download_image(wikimedia_image_url, name_en, name_vi)
                    
                    if local_image_path:
                        print(f"    ✓ Saved: {local_image_path}")
                    else:
                        print(f"    ⚠ No image found")
                    
                    bird_data = {
                        'name_en': name_en,
                        'name_vi': name_vi,
                        'scientific_name': scientific_name,
                        'description': description,
                        'image_url': image_url,
                        'local_image': local_image_path
                    }
                    
                    all_birds.append(bird_data)
                
                # Delay để không spam server
                time.sleep(0.5)
            else:
                print(f"  ✗ Failed to load page {page}: Status {response.status_code}")
                
        except Exception as e:
            print(f"  ✗ Error on page {page}: {str(e)}")
            continue
    
    return all_birds


def generate_scientific_name(name_en):
    """Generate a placeholder scientific name from English name"""
    # Simple conversion: "Common Kingfisher" -> "Alcedo atthis" (example)
    # For now, use English name as basis
    words = name_en.lower().split()
    if len(words) >= 2:
        return f"{words[0].capitalize()} {words[1]}"
    return f"{name_en.lower().replace(' ', '_')}_sp"


def determine_rarity(name_vi, name_en):
    """Determine rarity based on name keywords"""
    rare_keywords = ['hiếm', 'quý', 'rare', 'endangered']
    endangered_keywords = ['nguy cấp', 'cực hiếm', 'sắp tuyệt chủng']
    
    text = (name_vi + ' ' + name_en).lower()
    
    for keyword in endangered_keywords:
        if keyword in text:
            return 'endangered'
    
    for keyword in rare_keywords:
        if keyword in text:
            return 'rare'
    
    return 'common'


def determine_conservation_status(rarity):
    """Map rarity to conservation status"""
    mapping = {
        'endangered': 'EN',
        'rare': 'VU',
        'common': 'LC'
    }
    return mapping.get(rarity, 'LC')


def add_birds_to_database(birds_data):
    """Add crawled birds to database"""
    with app.app_context():
        added_count = 0
        skipped_count = 0
        
        print("\n" + "="*60)
        print("ADDING BIRDS TO DATABASE")
        print("="*60)
        
        for bird_data in birds_data:
            try:
                # Check if bird already exists
                existing = Bird.query.filter_by(name_en=bird_data['name_en']).first()
                
                if existing:
                    print(f"⊘ Skip (exists): {bird_data['name_vi']}")
                    skipped_count += 1
                    continue
                
                # Use scientific name from crawl data
                sci_name = bird_data.get('scientific_name') or generate_scientific_name(bird_data['name_en'])
                
                # Make scientific name unique by adding species number if duplicate
                base_sci_name = sci_name
                counter = 1
                while Bird.query.filter_by(name_sci=sci_name).first():
                    sci_name = f"{base_sci_name}_{counter}"
                    counter += 1
                
                # Determine rarity and conservation
                rarity = determine_rarity(bird_data['name_vi'], bird_data['name_en'])
                conservation = determine_conservation_status(rarity)
                
                # Create bird - use local image path if available, otherwise use URL
                image_path = bird_data.get('local_image') or bird_data.get('image_url') or '/static/images/birds/default.jpg'
                
                new_bird = Bird(
                    name_vi=bird_data['name_vi'],
                    name_en=bird_data['name_en'],
                    name_sci=sci_name,
                    description=bird_data.get('description', f"Loài chim {bird_data['name_vi']} được ghi nhận tại Vườn Quốc Gia Xuân Thủy."),
                    characteristics=f"Loài {bird_data['name_vi']} có đặc điểm nhận dạng riêng biệt. Thông tin chi tiết cần được cập nhật.",
                    region="Vườn Quốc Gia Xuân Thủy",
                    season="Theo mùa",
                    rarity_level=rarity,
                    conservation_status=conservation,
                    image=image_path
                )
                
                db.session.add(new_bird)
                added_count += 1
                
                print(f"✓ Added: {bird_data['name_vi']} ({bird_data['name_en']}) - {conservation}")
                
                # Commit every 20 birds to avoid large transactions
                if added_count % 20 == 0:
                    db.session.commit()
                    print(f"  💾 Committed {added_count} birds...")
                
            except Exception as e:
                print(f"✗ Error adding {bird_data['name_vi']}: {str(e)}")
                db.session.rollback()
                continue
        
        # Final commit
        try:
            db.session.commit()
            print("\n" + "="*60)
            print(f"✅ COMPLETED!")
            print(f"   Added: {added_count} birds")
            print(f"   Skipped: {skipped_count} birds")
            print(f"   Total in DB: {Bird.query.count()} birds")
            print("="*60)
        except Exception as e:
            print(f"\n✗ Error committing final changes: {str(e)}")
            db.session.rollback()


if __name__ == "__main__":
    print("\n🐦 XUÂN THỦY BIRD CRAWLER")
    print("="*60)
    
    # Step 1: Crawl birds
    print("\n📡 Step 1: Crawling birds from website...")
    birds = crawl_birds_from_xuanthuy()
    print(f"\n✓ Crawled {len(birds)} birds from website")
    
    # Step 2: Add to database
    print("\n💾 Step 2: Adding birds to database...")
    add_birds_to_database(birds)
    
    print("\n🎉 All done!")
