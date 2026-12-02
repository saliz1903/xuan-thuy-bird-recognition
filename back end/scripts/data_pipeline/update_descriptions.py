"""
Update bird descriptions from Xuân Thủy AJAX API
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
            time.sleep(0.5)  # Be nice to server
            
        except Exception as e:
            print(f"  ⚠ Error crawling page {page}: {str(e)}")
            continue
    
    print(f"\n✓ Total birds mapped: {len(bird_mapping)}\n")
    return bird_mapping


def get_bird_description_from_ajax(bird_id):
    """Get bird description from AJAX API"""
    ajax_url = f"https://www.vuonquocgiaxuanthuy.org.vn/functions/ajax/ajax_showBird.php?bird_id={bird_id}"
    
    try:
        response = requests.get(ajax_url, timeout=10)
        response.encoding = 'utf-8'
        
        if response.status_code != 200:
            return None, None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find all paragraphs
        paragraphs = soup.find_all('p')
        
        descriptions_en = []
        descriptions_vi = []
        
        for p in paragraphs:
            text = p.get_text(strip=True)
            
            # Skip short texts and headers
            if len(text) < 30 or text in ['Description', 'Đặc điểm', 'Phân bố', 'Sinh cảnh']:
                continue
            
            # Detect language by checking for Vietnamese characters
            if any(char in text for char in ['ă', 'â', 'đ', 'ê', 'ô', 'ơ', 'ư', 'à', 'á', 'ả', 'ã', 'ạ']):
                descriptions_vi.append(text)
            else:
                descriptions_en.append(text)
        
        # Combine descriptions
        full_desc_en = ' '.join(descriptions_en) if descriptions_en else None
        full_desc_vi = ' '.join(descriptions_vi) if descriptions_vi else None
        
        return full_desc_en, full_desc_vi
        
    except Exception as e:
        print(f"      ⚠ Error getting description: {str(e)}")
        return None, None


def update_bird_descriptions():
    """Update descriptions for all birds in database"""
    
    # Get bird mapping from website
    bird_mapping = get_bird_mapping_from_listing()
    
    print("\n" + "="*60)
    print("UPDATING BIRD DESCRIPTIONS IN DATABASE")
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
            
            # Get description from AJAX API
            desc_en, desc_vi = get_bird_description_from_ajax(bird_id)
            
            if desc_en or desc_vi:
                # Update database
                if desc_vi:
                    bird.description = desc_vi
                    print(f"  ✓ Updated Vietnamese description ({len(desc_vi)} chars)")
                
                if desc_en:
                    bird.characteristics = desc_en
                    print(f"  ✓ Updated English description ({len(desc_en)} chars)")
                
                updated_count += 1
            else:
                print(f"  ⚠ No description found")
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
    update_bird_descriptions()
