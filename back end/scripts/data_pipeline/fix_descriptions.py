"""
Fix bird descriptions: Separate characteristics from description
Based on the actual website structure:
- First paragraph (with measurements like "28-31 cm") = Characteristics (identification features)
- Rest of content = Description (ecology, habitat, behavior)
"""
import sys
from pathlib import Path
_BACKEND_DIR = str(Path(__file__).resolve().parents[2])
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

import requests
from bs4 import BeautifulSoup
from app import app, db
from models import Bird
import time
import re

def get_bird_mapping_from_listing():
    """Get mapping of bird names to IDs from listing pages"""
    base_url = "https://www.vuonquocgiaxuanthuy.org.vn/he-chim"
    bird_mapping = {}
    
    print("="*60)
    print("GETTING BIRD ID MAPPING FROM LISTING PAGES")
    print("="*60 + "\n")
    
    # Crawl all 24 pages to get bird IDs
    for page in range(1, 25):
        url = f"{base_url}/{page}" if page > 1 else base_url
        print(f"Crawling page {page}/24...")
        
        try:
            response = requests.get(url, timeout=10)
            response.encoding = 'utf-8'
            
            if response.status_code != 200:
                print(f"  ⚠ Failed to load page: {response.status_code}")
                continue
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find all birds with onclick="showBird(event,ID)"
            bird_items = soup.find_all('div', {'onclick': re.compile(r'showBird\(event,\d+\)')})
            
            for item in bird_items:
                # Extract bird ID from onclick
                onclick = item.get('onclick', '')
                match = re.search(r'showBird\(event,(\d+)\)', onclick)
                if not match:
                    continue
                
                bird_id = match.group(1)
                
                # Extract bird name from h4
                h4 = item.find('h4')
                if not h4:
                    continue
                
                bird_name = h4.get_text().strip()
                
                # Extract English and Vietnamese names
                if ' - ' in bird_name:
                    parts = bird_name.split(' - ', 1)
                    name_en = parts[0].strip()
                    name_vi = parts[1].strip()
                    
                    # Use English name as key
                    bird_mapping[name_en] = {
                        'id': bird_id,
                        'name_en': name_en,
                        'name_vi': name_vi
                    }
            
            print(f"  Found {len(bird_items)} birds on page {page}")
            time.sleep(0.5)
            
        except Exception as e:
            print(f"  ⚠ Error crawling page {page}: {str(e)}")
            continue
    
    print(f"\n✓ Total birds mapped: {len(bird_mapping)}\n")
    return bird_mapping


def parse_bird_content_from_ajax(bird_id):
    """
    Parse bird content from AJAX API and separate:
    - Characteristics: First paragraph with measurements, physical description
    - Description: Rest of the content about habitat, behavior, distribution
    """
    ajax_url = f"https://www.vuonquocgiaxuanthuy.org.vn/functions/ajax/ajax_showBird.php?bird_id={bird_id}"
    
    try:
        response = requests.get(ajax_url, timeout=10)
        response.encoding = 'utf-8'
        
        if response.status_code != 200:
            return None, None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find all paragraphs
        paragraphs = soup.find_all('p')
        
        # Filter out headers and short content
        valid_paragraphs = []
        for p in paragraphs:
            text = p.get_text(strip=True)
            # Skip headers and very short text
            if len(text) < 30 or text in ['Description', 'Đặc điểm', 'Phân bố', 'Sinh cảnh', 'Mô tả']:
                continue
            valid_paragraphs.append(text)
        
        if not valid_paragraphs:
            return None, None
        
        # Separate Vietnamese and English paragraphs
        vietnamese_paragraphs = []
        english_paragraphs = []
        
        for text in valid_paragraphs:
            # Check if contains Vietnamese characters
            if any(char in text for char in ['ă', 'â', 'đ', 'ê', 'ô', 'ơ', 'ư', 'à', 'á', 'ả', 'ã', 'ạ', 'ì', 'í', 'ỉ', 'ĩ', 'ị']):
                vietnamese_paragraphs.append(text)
            else:
                english_paragraphs.append(text)
        
        # For Vietnamese:
        # First paragraph (with measurements) = characteristics
        # Rest = description
        characteristics_vi = vietnamese_paragraphs[0] if vietnamese_paragraphs else None
        description_vi = ' '.join(vietnamese_paragraphs[1:]) if len(vietnamese_paragraphs) > 1 else None
        
        # For English (usually mirror structure):
        # First paragraph = characteristics (English version)
        # But we'll use Vietnamese for characteristics and English full text for description
        description_en = ' '.join(english_paragraphs) if english_paragraphs else None
        
        return {
            'characteristics': characteristics_vi,  # First Vietnamese paragraph (size, colors, shape)
            'description': description_vi or description_en  # Rest of content (habitat, behavior)
        }
        
    except Exception as e:
        print(f"      ⚠ Error parsing content: {str(e)}")
        return None


def fix_bird_descriptions():
    """Update descriptions with proper separation"""
    
    # Get bird mapping from website
    bird_mapping = get_bird_mapping_from_listing()
    
    print("\n" + "="*60)
    print("FIXING BIRD DESCRIPTIONS IN DATABASE")
    print("="*60 + "\n")
    
    with app.app_context():
        # Get all birds from database
        birds = Bird.query.all()
        print(f"Found {len(birds)} birds in database\n")
        
        updated_count = 0
        failed_count = 0
        
        for i, bird in enumerate(birds, 1):
            print(f"[{i}/{len(birds)}] Processing: {bird.name_en}")
            
            # Find bird ID in mapping
            bird_data = bird_mapping.get(bird.name_en)
            
            if not bird_data:
                print(f"  ⚠ Not found in website mapping")
                failed_count += 1
                continue
            
            bird_id = bird_data['id']
            print(f"  Bird ID: {bird_id}")
            
            # Get parsed content from AJAX API
            content = parse_bird_content_from_ajax(bird_id)
            
            if content:
                # Update database with proper separation
                if content['characteristics']:
                    bird.characteristics = content['characteristics']
                    print(f"  ✓ Updated characteristics ({len(content['characteristics'])} chars)")
                
                if content['description']:
                    bird.description = content['description']
                    print(f"  ✓ Updated description ({len(content['description'])} chars)")
                
                updated_count += 1
            else:
                print(f"  ⚠ No content found")
                failed_count += 1
            
            # Commit every 20 birds
            if i % 20 == 0:
                try:
                    db.session.commit()
                    print(f"\n  💾 Committed batch of 20 birds\n")
                except Exception as e:
                    db.session.rollback()
                    print(f"\n  ⚠ Error committing: {str(e)}\n")
            
            # Be nice to server
            time.sleep(0.5)
        
        # Final commit
        try:
            db.session.commit()
            print(f"\n💾 Final commit successful")
        except Exception as e:
            db.session.rollback()
            print(f"\n⚠ Error in final commit: {str(e)}")
        
        print("\n" + "="*60)
        print("SUMMARY")
        print("="*60)
        print(f"Total birds: {len(birds)}")
        print(f"Updated: {updated_count}")
        print(f"Failed: {failed_count}")
        print("="*60)


if __name__ == "__main__":
    fix_bird_descriptions()
