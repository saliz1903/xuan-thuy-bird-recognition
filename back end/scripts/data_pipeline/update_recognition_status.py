"""
Script to update bird recognition readiness based on training images count.
Checks dataset folders and updates database accordingly.
"""
import os
import sqlite3
from pathlib import Path

def update_recognition_status():
    """Update ready_for_recognition status based on actual training images."""
    
    backend_dir = Path(__file__).resolve().parents[2]
    db_path = backend_dir / 'instance' / 'database.db'
    dataset_path = backend_dir.parent / 'dataset'
    
    if not db_path.exists():
        print(f"Error: Database not found at {db_path}")
        return
    
    if not dataset_path.exists():
        print(f"Error: Dataset folder not found at {dataset_path}")
        return
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # Get all birds
    cursor.execute("SELECT id, name_sci, name_vi FROM birds ORDER BY id")
    birds = cursor.fetchall()
    
    TARGET_IMAGES = 70
    MIN_IMAGES_FOR_RECOGNITION = 50  # Minimum images to be ready for recognition
    
    updated_count = 0
    ready_count = 0
    total_images = 0
    
    print("=" * 80)
    print("UPDATING BIRD RECOGNITION STATUS")
    print("=" * 80)
    print(f"Minimum images for recognition: {MIN_IMAGES_FOR_RECOGNITION}")
    print()
    
    for bird_id, name_sci, name_vi in birds:
        # Find corresponding folder
        clean_name = name_sci.replace(' ', '_')
        for char in '<>:"/\\|?*':
            clean_name = clean_name.replace(char, '')
        
        folder_name = f"{bird_id:03d}.{clean_name}"
        folder_path = dataset_path / folder_name
        
        # Count valid images
        image_count = 0
        if folder_path.exists():
            for img_file in folder_path.glob('*.jpg'):
                if img_file.stat().st_size > 10000:  # At least 10KB
                    image_count += 1
        
        # Determine if ready for recognition
        is_ready = image_count >= MIN_IMAGES_FOR_RECOGNITION
        
        # Update database
        cursor.execute("""
            UPDATE birds 
            SET ready_for_recognition = ?,
                training_images_count = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (1 if is_ready else 0, image_count, bird_id))
        
        updated_count += 1
        total_images += image_count
        
        if is_ready:
            ready_count += 1
            status = "✅ READY"
        elif image_count > 0:
            status = f"⚠️  {image_count}/{MIN_IMAGES_FOR_RECOGNITION}"
        else:
            status = "❌ NO DATA"
        
        # Print detailed info for incomplete or missing species
        if image_count < TARGET_IMAGES:
            print(f"[{bird_id:03d}] {name_vi:30s} {status:20s} ({image_count} images)")
    
    conn.commit()
    
    print()
    print("=" * 80)
    print("UPDATE SUMMARY")
    print("=" * 80)
    print(f"Total species: {len(birds)}")
    print(f"Updated: {updated_count}")
    print(f"Ready for recognition: {ready_count} ({ready_count/len(birds)*100:.1f}%)")
    print(f"Not ready: {len(birds) - ready_count}")
    print(f"Total training images: {total_images:,}")
    print("=" * 80)
    
    # Show SQL query to check results
    print()
    print("Verify with SQL query:")
    print("  SELECT id, name_vi, training_images_count, ready_for_recognition")
    print("  FROM birds")
    print("  WHERE ready_for_recognition = 1")
    print("  ORDER BY training_images_count DESC;")
    
    conn.close()

if __name__ == '__main__':
    update_recognition_status()
