# -*- coding: utf-8 -*-
"""
Find missing birds and add them to database
"""
import requests
from bs4 import BeautifulSoup
import re
from flask import Flask
from models import db, Bird
import os
import sys

# Force UTF-8 encoding for console output
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

_BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

def get_website_birds():
    """Get all birds from website (24 pages)"""
    base_url = "https://www.vuonquocgiaxuanthuy.org.vn/he-chim"
    all_birds = []
    
    print("Fetching birds from website...")
    for page in range(1, 25):
        url = f"{base_url}/{page}" if page > 1 else base_url
        
        try:
            response = requests.get(url, timeout=10)
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.text, 'html.parser')
            
            bird_items = soup.find_all('div', {'onclick': re.compile(r'showBird\(event,\d+\)')})
            
            for item in bird_items:
                onclick = item.get('onclick', '')
                match = re.search(r'showBird\(event,(\d+)\)', onclick)
                if not match:
                    continue
                
                bird_id = int(match.group(1))
                
                h4 = item.find('h4')
                if not h4:
                    continue
                
                bird_name = h4.get_text().strip()
                
                all_birds.append({
                    'website_id': bird_id,
                    'name': bird_name
                })
        except Exception as e:
            print(f"Error on page {page}: {str(e)}")
    
    print(f"Found {len(all_birds)} birds on website")
    return all_birds


def get_database_birds():
    """Get all birds from database"""
    birds = Bird.query.all()
    # Store both name_en and name_vi for matching
    db_birds = {}
    for bird in birds:
        # Create combined name like website format
        combined_name = f"{bird.name_en} - {bird.name_vi}"
        db_birds[combined_name] = bird
        # Also store just English name for flexible matching
        db_birds[bird.name_en] = bird
    print(f"Found {len(birds)} birds in database")
    return db_birds


def parse_bird_content_from_ajax(bird_id):
    """Parse bird details from AJAX API"""
    ajax_url = f"https://www.vuonquocgiaxuanthuy.org.vn/functions/ajax/ajax_showBird.php?bird_id={bird_id}"
    
    try:
        response = requests.get(ajax_url, timeout=10)
        response.encoding = 'utf-8'
        
        if response.status_code != 200:
            return None, None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find all p tags
        p_tags = soup.find_all('p')
        if len(p_tags) < 2:
            return None, None
        
        # First p is Vietnamese (characteristics)
        vietnamese_text = p_tags[0].get_text().strip()
        
        # Remaining p tags are description
        description_parts = []
        for p in p_tags[1:]:
            text = p.get_text().strip()
            if text and not text.startswith('English'):
                description_parts.append(text)
        
        description = ' '.join(description_parts)
        
        return vietnamese_text, description
        
    except Exception as e:
        print(f"  Error parsing bird {bird_id}: {str(e)}")
        return None, None


def extract_rarity_from_description(description, characteristics):
    """Extract rarity level from description"""
    combined = (description or '') + ' ' + (characteristics or '')
    combined_lower = combined.lower()
    
    # Check for rarity keywords
    if any(keyword in combined_lower for keyword in ['nguy cấp', 'rất hiếm', 'critically endangered', 'cực kỳ nguy cấp']):
        return 'endangered'
    elif any(keyword in combined_lower for keyword in ['hiếm', 'không phổ biến', 'rare', 'uncommon']):
        return 'rare'
    else:
        return 'common'


def extract_conservation_status(description, characteristics, rarity_level):
    """Extract conservation status from description"""
    combined = (description or '') + ' ' + (characteristics or '')
    
    # Look for IUCN codes
    iucn_pattern = r'\b(CR|EN|VU|NT|LC|DD)\b'
    match = re.search(iucn_pattern, combined)
    
    if match:
        return match.group(1)
    
    # Fallback based on rarity
    if rarity_level == 'endangered':
        return 'EN'
    elif rarity_level == 'rare':
        return 'NT'
    else:
        return 'LC'


def add_missing_birds(missing_birds):
    """Add missing birds to database"""
    added_count = 0
    failed_count = 0
    
    for bird_info in missing_birds:
        try:
            website_id = bird_info['website_id']
            full_name = bird_info['name']
            
            print(f"\nAdding: {full_name} (ID: {website_id})")
            
            # Parse name (format: "English - VIETNAMESE" or "English- VIETNAMESE")
            if ' - ' in full_name:
                name_en, name_vi = full_name.split(' - ', 1)
            elif '- ' in full_name:
                name_en, name_vi = full_name.split('- ', 1)
            else:
                name_en = full_name
                name_vi = full_name
            
            name_en = name_en.strip()
            name_vi = name_vi.strip()
            
            # Get detailed info from AJAX
            characteristics, description = parse_bird_content_from_ajax(website_id)
            
            if not characteristics and not description:
                print(f"  ⚠️ Could not fetch details, adding basic info only")
                characteristics = ""
                description = ""
            
            # Extract rarity and conservation status
            rarity_level = extract_rarity_from_description(description, characteristics)
            conservation_status = extract_conservation_status(description, characteristics, rarity_level)
            
            # Use website_id in scientific name to ensure uniqueness
            name_sci = f"{name_en.replace(' ', '_').lower()}_{website_id}"
            
            # Create new bird
            new_bird = Bird(
                name_vi=name_vi,
                name_en=name_en,
                name_sci=name_sci,
                description=description or "",
                characteristics=characteristics or "",
                rarity_level=rarity_level,
                conservation_status=conservation_status,
                image=f"https://www.vuonquocgiaxuanthuy.org.vn/upload/hinhanh/chim{website_id}.jpg"
            )
            
            db.session.add(new_bird)
            db.session.commit()
            print(f"  ✓ Added: {full_name}")
            print(f"    Rarity: {rarity_level}")
            print(f"    Conservation: {conservation_status}")
            added_count += 1
            
        except Exception as e:
            db.session.rollback()
            print(f"  ✗ Failed to add {full_name}: {str(e)[:100]}")
            failed_count += 1
    
    print(f"\n{'='*80}")
    print(f"✓ Successfully added {added_count} birds")
    if failed_count > 0:
        print(f"✗ Failed to add {failed_count} birds")
    print("="*80)


def setup_app():
    """Setup Flask app and database"""
    BACKEND_DIR = _BACKEND_DIR
    DATABASE_PATH = os.path.join(BACKEND_DIR, 'instance', 'database.db')
    
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DATABASE_PATH}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    db.init_app(app)
    return app


def main():
    print("="*80)
    print("FINDING AND ADDING MISSING BIRDS")
    print("="*80 + "\n")
    
    # Setup Flask app
    app = setup_app()
    
    with app.app_context():
        # Get birds from both sources
        website_birds = get_website_birds()
        db_birds = get_database_birds()
    
        # Find missing birds by comparing names
        website_names = {bird['name'] for bird in website_birds}
        db_names = set(db_birds.keys())
        
        missing_names = website_names - db_names
        
        print(f"\n{'='*80}")
        print(f"Missing birds: {len(missing_names)}")
        print("="*80)
        
        if not missing_names:
            print("No missing birds! Database is up to date.")
            return
        
        # Get full info for missing birds
        missing_birds = [bird for bird in website_birds if bird['name'] in missing_names]
        missing_birds.sort(key=lambda x: x['website_id'])
        
        print("\nMissing birds list:")
        for i, bird in enumerate(missing_birds, 1):
            print(f"  {i}. {bird['name']} (ID: {bird['website_id']})")
        
        print(f"\n{'='*80}")
        print(f"Adding these {len(missing_birds)} birds to database...")
        add_missing_birds(missing_birds)


if __name__ == "__main__":
    main()
