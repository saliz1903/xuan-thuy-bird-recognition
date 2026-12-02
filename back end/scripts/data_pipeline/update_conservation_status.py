"""
Update conservation_status based on IUCN codes mentioned in description
and rarity level
"""
import sys
from pathlib import Path
_BACKEND_DIR = str(Path(__file__).resolve().parents[2])
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app import app, db
from models import Bird
import re

def update_conservation_status():
    """Update conservation_status field based on IUCN codes in description"""
    
    with app.app_context():
        birds = Bird.query.all()
        
        print("="*80)
        print("UPDATING CONSERVATION STATUS")
        print("="*80 + "\n")
        
        updated_count = 0
        
        for bird in birds:
            description = (bird.description or '') + ' ' + (bird.characteristics or '')
            original_status = bird.conservation_status
            new_status = None
            
            # Priority 1: Check for IUCN codes mentioned in description
            # CR = Critically Endangered (Cực kỳ nguy cấp)
            if re.search(r'\bCR\b.*\(IUCN', description, re.IGNORECASE):
                new_status = 'CR'
            
            # EN = Endangered (Nguy cấp)
            elif re.search(r'\bEN\b.*\(IUCN', description, re.IGNORECASE):
                new_status = 'EN'
            
            # VU = Vulnerable (Sắp nguy cấp)
            elif re.search(r'\bVU\b.*\(IUCN', description, re.IGNORECASE):
                new_status = 'VU'
            
            # NT = Near Threatened (Gần bị đe dọa)
            elif re.search(r'\bNT\b.*\(IUCN', description, re.IGNORECASE):
                new_status = 'NT'
            
            # DD = Data Deficient (Thiếu dữ liệu)
            elif re.search(r'\bDD\b.*\(IUCN', description, re.IGNORECASE):
                new_status = 'DD'
            
            # Priority 2: If no IUCN code found, use rarity_level as fallback
            elif bird.rarity_level == 'endangered':
                # If marked as endangered but no IUCN code, set to EN
                new_status = 'EN'
            
            elif bird.rarity_level == 'rare':
                # If marked as rare but no IUCN code, set to NT or VU
                # Check for keywords to decide
                if 'hiếm gặp' in description.lower() or 'khan hiếm' in description.lower():
                    new_status = 'VU'
                else:
                    new_status = 'NT'
            
            # Update if changed and not already LC
            if new_status and new_status != original_status:
                bird.conservation_status = new_status
                updated_count += 1
                print(f"✓ Updated: {bird.name_vi} ({bird.name_en})")
                print(f"  {original_status or 'N/A'} → {new_status}")
                print(f"  Rarity: {bird.rarity_level}")
                
                # Show reason
                if 'CR' in description and 'IUCN' in description:
                    print(f"  Lý do: Mô tả đề cập 'CR (IUCN)' - Cực kỳ nguy cấp")
                elif 'EN' in description and 'IUCN' in description:
                    print(f"  Lý do: Mô tả đề cập 'EN (IUCN)' - Nguy cấp")
                elif 'VU' in description and 'IUCN' in description:
                    print(f"  Lý do: Mô tả đề cập 'VU (IUCN)' - Sắp nguy cấp")
                elif 'NT' in description and 'IUCN' in description:
                    print(f"  Lý do: Mô tả đề cập 'NT (IUCN)' - Gần bị đe dọa")
                elif 'DD' in description and 'IUCN' in description:
                    print(f"  Lý do: Mô tả đề cập 'DD (IUCN)' - Thiếu dữ liệu")
                elif bird.rarity_level == 'endangered':
                    print(f"  Lý do: Độ hiếm là 'endangered'")
                elif bird.rarity_level == 'rare':
                    print(f"  Lý do: Độ hiếm là 'rare'")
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
        
        # Show distribution
        status_counts = {}
        for bird in birds:
            status = bird.conservation_status or 'N/A'
            status_counts[status] = status_counts.get(status, 0) + 1
        
        print("\nDistribution by conservation status:")
        for status, count in sorted(status_counts.items()):
            print(f"  {status}: {count} loài")
        print("="*80)


if __name__ == "__main__":
    update_conservation_status()
