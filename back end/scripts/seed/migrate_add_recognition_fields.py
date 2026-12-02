"""
Script to add ready_for_recognition and training_images_count columns to birds table.
"""
import sqlite3
from pathlib import Path

def migrate_database():
    """Add new columns to birds table."""
    backend_dir = Path(__file__).resolve().parents[2]
    db_path = backend_dir / 'instance' / 'database.db'
    
    if not db_path.exists():
        print(f"Error: Database not found at {db_path}")
        return
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    try:
        # Check if columns already exist
        cursor.execute("PRAGMA table_info(birds)")
        columns = [col[1] for col in cursor.fetchall()]
        
        # Add ready_for_recognition column if not exists
        if 'ready_for_recognition' not in columns:
            print("Adding ready_for_recognition column...")
            cursor.execute("""
                ALTER TABLE birds 
                ADD COLUMN ready_for_recognition BOOLEAN DEFAULT 0
            """)
            print("✓ Added ready_for_recognition column")
        else:
            print("✓ ready_for_recognition column already exists")
        
        # Add training_images_count column if not exists
        if 'training_images_count' not in columns:
            print("Adding training_images_count column...")
            cursor.execute("""
                ALTER TABLE birds 
                ADD COLUMN training_images_count INTEGER DEFAULT 0
            """)
            print("✓ Added training_images_count column")
        else:
            print("✓ training_images_count column already exists")
        
        conn.commit()
        print("\n✅ Database migration completed successfully!")
        
    except Exception as e:
        conn.rollback()
        print(f"❌ Error during migration: {e}")
        import traceback
        traceback.print_exc()
    finally:
        conn.close()

if __name__ == '__main__':
    migrate_database()
