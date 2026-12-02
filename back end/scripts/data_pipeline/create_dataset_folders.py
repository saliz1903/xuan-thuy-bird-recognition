"""
Script to create dataset folder structure for bird species training.
Creates folders in format: 001.Scientific_Name, 002.Scientific_Name, etc.
"""
import os
import sys
import sqlite3
from pathlib import Path

def sanitize_folder_name(name):
    """Remove or replace characters that are invalid in folder names."""
    # Replace spaces with underscores
    name = name.replace(' ', '_')
    # Remove invalid characters for Windows folders
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        name = name.replace(char, '')
    return name

def create_dataset_folders():
    """Create dataset folder structure based on birds in database."""
    # Get database connection
    backend_dir = Path(__file__).resolve().parents[2]
    db_path = backend_dir / 'instance' / 'database.db'
    if not db_path.exists():
        print(f"Error: Database not found at {db_path}")
        return
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # Fetch all birds ordered by ID
    cursor.execute("""
        SELECT id, name_sci, name_vi 
        FROM birds 
        ORDER BY id
    """)
    birds = cursor.fetchall()
    
    if not birds:
        print("No birds found in database!")
        return
    
    print(f"Found {len(birds)} bird species in database.")
    
    # Create dataset root folder
    project_root = backend_dir.parent
    dataset_path = project_root / 'dataset'
    
    if dataset_path.exists():
        print(f"\nWarning: Dataset folder already exists at: {dataset_path}")
        response = input("Do you want to continue and create missing folders? (y/n): ")
        if response.lower() != 'y':
            print("Operation cancelled.")
            return
    else:
        dataset_path.mkdir(exist_ok=True)
        print(f"\nCreated dataset root folder: {dataset_path}")
    
    # Create folders for each bird species
    created_count = 0
    skipped_count = 0
    
    for idx, (bird_id, name_sci, name_vi) in enumerate(birds, start=1):
        # Format: 001.Scientific_Name
        folder_name = f"{idx:03d}.{sanitize_folder_name(name_sci)}"
        folder_path = dataset_path / folder_name
        
        if folder_path.exists():
            print(f"  [SKIP] {folder_name} (already exists)")
            skipped_count += 1
        else:
            folder_path.mkdir(exist_ok=True)
            print(f"  [OK] {folder_name} - {name_vi}")
            created_count += 1
    
    print(f"\n{'='*60}")
    print(f"Summary:")
    print(f"  Total species: {len(birds)}")
    print(f"  Created: {created_count} folders")
    print(f"  Skipped: {skipped_count} folders (already existed)")
    print(f"  Dataset location: {dataset_path}")
    print(f"{'='*60}")
    
    conn.close()

if __name__ == '__main__':
    try:
        create_dataset_folders()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
