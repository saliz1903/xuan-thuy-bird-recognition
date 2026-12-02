"""
Update rarity levels based on description content
"""
import sys
from pathlib import Path
_BACKEND_DIR = str(Path(__file__).resolve().parents[2])
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app import app, db
from models import Bird

def update_rarity_based_on_description():
    """Update rarity_level field based on keywords in description and characteristics"""
    
    with app.app_context():
        birds = Bird.query.all()
        
        print("="*80)
        print("UPDATING RARITY LEVELS BASED ON DESCRIPTION")
        print("="*80 + "\n")
        
        updated_count = 0
        
        for bird in birds:
            description = (bird.description or '').lower()
            characteristics = (bird.characteristics or '').lower()
            full_text = description + ' ' + characteristics
            
            original_rarity = bird.rarity_level
            new_rarity = None
            
            # Check for critical/endangered keywords first (highest priority)
            if any(kw in full_text for kw in ['nguy cấp', 'rất hiếm', 'cực kỳ nguy cấp', 'cr (iucn', 'en (iucn']):
                new_rarity = 'endangered'
            
            # Check for rare keywords
            elif any(kw in full_text for kw in ['hiếm gặp', 'hiếm', 'khan hiếm', 'nt (iucn', 'vu (iucn']):
                new_rarity = 'rare'
            
            # Check for "không phổ biến" or "ít gặp" (uncommon/rare)
            elif any(kw in full_text for kw in ['không phổ biến', 'ít gặp', 'ít phổ biến']):
                new_rarity = 'rare'
            
            # Check for common keywords (only if no rare keywords found)
            elif any(kw in full_text for kw in ['phổ biến', 'thường gặp', 'dễ thấy', 'dễ gặp']):
                # Only set to common if not contradicted by rare keywords
                if not any(kw in full_text for kw in ['không phổ biến', 'hiếm', 'ít gặp']):
                    new_rarity = 'common'
            
            # Update if changed
            if new_rarity and new_rarity != original_rarity:
                bird.rarity_level = new_rarity
                updated_count += 1
                print(f"✓ Updated: {bird.name_vi} ({bird.name_en})")
                print(f"  {original_rarity or 'N/A'} → {new_rarity}")
                
                # Show reason
                if 'nguy cấp' in full_text or 'rất hiếm' in full_text:
                    print(f"  Lý do: Mô tả đề cập 'nguy cấp' hoặc 'rất hiếm'")
                elif 'hiếm' in full_text:
                    print(f"  Lý do: Mô tả đề cập 'hiếm'")
                elif 'không phổ biến' in full_text:
                    print(f"  Lý do: Mô tả đề cập 'không phổ biến'")
                print()
        
        # Commit changes
        try:
            db.session.commit()
            print("\n💾 Database updated successfully")
        except Exception as e:
            db.session.rollback()
            print(f"\n⚠ Error updating database: {str(e)}")
        
        print("\n" + "="*80)
        print("SUMMARY")
        print("="*80)
        print(f"Total birds: {len(birds)}")
        print(f"Updated: {updated_count}")
        print("="*80)


if __name__ == "__main__":
    update_rarity_based_on_description()
