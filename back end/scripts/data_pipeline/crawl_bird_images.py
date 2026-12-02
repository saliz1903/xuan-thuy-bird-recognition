"""
Script to crawl bird images from iNaturalist for training dataset.
Requirements:
- 70 clear images per species
- Only 1 individual bird per image
- Prefer images near Xuân Thủy National Park (Nam Định, Vietnam)
- Automatic quality validation
"""
import os
import sys
import time
import requests
import sqlite3
import cv2
import numpy as np
from pathlib import Path
from urllib.parse import urlencode
import json
from datetime import datetime
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('crawl_images.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Configuration
IMAGES_PER_SPECIES = 70
MIN_IMAGE_SIZE = 400  # Minimum width/height in pixels
SHARPNESS_THRESHOLD = 100  # Laplacian variance threshold
REQUEST_DELAY = 1.0  # Seconds between API requests
MAX_RETRIES = 3

# Xuân Thủy National Park coordinates
XUAN_THUY_LAT = 20.2333
XUAN_THUY_LON = 106.5167
SEARCH_RADIUS_KM = 200  # Search within 200km of Xuân Thủy

class ImageQualityChecker:
    """Check if image meets quality requirements."""
    
    @staticmethod
    def check_sharpness(image_path):
        """Check if image is sharp using Laplacian variance."""
        try:
            # Read image with imdecode to handle Unicode paths on Windows
            img = cv2.imdecode(np.fromfile(str(image_path), dtype=np.uint8), cv2.IMREAD_COLOR)
            if img is None:
                return False, 0
            
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            
            is_sharp = laplacian_var > SHARPNESS_THRESHOLD
            return is_sharp, laplacian_var
        except Exception as e:
            logger.error(f"Error checking sharpness: {e}")
            return False, 0
    
    @staticmethod
    def check_size(image_path):
        """Check if image meets minimum size requirements."""
        try:
            img = cv2.imdecode(np.fromfile(str(image_path), dtype=np.uint8), cv2.IMREAD_COLOR)
            if img is None:
                return False, 0, 0
            
            height, width = img.shape[:2]
            meets_size = width >= MIN_IMAGE_SIZE and height >= MIN_IMAGE_SIZE
            return meets_size, width, height
        except Exception as e:
            logger.error(f"Error checking size: {e}")
            return False, 0, 0
    
    @staticmethod
    def check_aspect_ratio(image_path):
        """Check if image has reasonable aspect ratio (not too stretched)."""
        try:
            img = cv2.imdecode(np.fromfile(str(image_path), dtype=np.uint8), cv2.IMREAD_COLOR)
            if img is None:
                return False
            
            height, width = img.shape[:2]
            aspect_ratio = max(width, height) / min(width, height)
            # Allow aspect ratios between 1:3 and 3:1
            return aspect_ratio <= 3.0
        except Exception as e:
            logger.error(f"Error checking aspect ratio: {e}")
            return False
    
    @staticmethod
    def validate_image(image_path):
        """Run all quality checks on image."""
        checks = {
            'exists': os.path.exists(image_path),
            'size_ok': False,
            'sharp': False,
            'aspect_ok': False,
            'sharpness_score': 0,
            'width': 0,
            'height': 0
        }
        
        if not checks['exists']:
            return False, checks
        
        # Check size
        checks['size_ok'], checks['width'], checks['height'] = ImageQualityChecker.check_size(image_path)
        if not checks['size_ok']:
            return False, checks
        
        # Check sharpness
        checks['sharp'], checks['sharpness_score'] = ImageQualityChecker.check_sharpness(image_path)
        if not checks['sharp']:
            return False, checks
        
        # Check aspect ratio
        checks['aspect_ok'] = ImageQualityChecker.check_aspect_ratio(image_path)
        if not checks['aspect_ok']:
            return False, checks
        
        return True, checks


class INaturalistCrawler:
    """Crawl bird images from iNaturalist API."""
    
    BASE_URL = "https://api.inaturalist.org/v1"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'BirdTrainingDataset/1.0 (xuanthuy.conservation@example.com)'
        })
    
    def search_observations(self, scientific_name, per_page=30, page=1, use_location=True):
        """Search for bird observations on iNaturalist."""
        params = {
            'taxon_name': scientific_name,
            'quality_grade': 'research',  # High quality observations
            'photos': 'true',
            'per_page': per_page,
            'page': page,
            'order': 'desc',
            'order_by': 'created_at',
            'locale': 'en'
        }
        
        # Add location filter if requested (prefer images near Xuân Thủy)
        if use_location:
            params['lat'] = XUAN_THUY_LAT
            params['lng'] = XUAN_THUY_LON
            params['radius'] = SEARCH_RADIUS_KM
        
        try:
            url = f"{self.BASE_URL}/observations?{urlencode(params)}"
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()
            return data.get('results', [])
        except Exception as e:
            logger.error(f"Error searching observations for {scientific_name}: {e}")
            return []
    
    def download_image(self, url, save_path):
        """Download image from URL."""
        try:
            # Get original URL (not thumbnail)
            original_url = url.replace('square', 'original').replace('medium', 'original').replace('small', 'original')
            
            response = self.session.get(original_url, timeout=30, stream=True)
            response.raise_for_status()
            
            # Write to temporary file first
            temp_path = str(save_path) + '.tmp'
            with open(temp_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            # Verify file size
            if os.path.getsize(temp_path) < 5000:  # Less than 5KB is suspicious
                os.remove(temp_path)
                return False
            
            # Move to final location
            if os.path.exists(save_path):
                os.remove(save_path)
            os.rename(temp_path, save_path)
            
            return True
        except Exception as e:
            if os.path.exists(str(save_path) + '.tmp'):
                try:
                    os.remove(str(save_path) + '.tmp')
                except:
                    pass
            return False


class ImageCrawlManager:
    """Manage the image crawling process."""
    
    def __init__(self):
        backend_dir = Path(__file__).resolve().parents[2]
        self.db_path = backend_dir / 'instance' / 'database.db'
        self.dataset_path = backend_dir.parent / 'dataset'
        self.progress_file = Path(__file__).resolve().parent / 'crawl_progress.json'
        self.crawler = INaturalistCrawler()
        self.quality_checker = ImageQualityChecker()
        self.progress = self.load_progress()
    
    def load_progress(self):
        """Load crawling progress from file."""
        if self.progress_file.exists():
            with open(self.progress_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def save_progress(self):
        """Save crawling progress to file."""
        with open(self.progress_file, 'w', encoding='utf-8') as f:
            json.dump(self.progress, f, indent=2, ensure_ascii=False)
    
    def get_birds_from_db(self):
        """Get all birds from database."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, name_sci, name_vi, name_en
            FROM birds
            ORDER BY id
        """)
        birds = cursor.fetchall()
        conn.close()
        return birds
    
    def get_species_folder(self, bird_id, name_sci):
        """Get the folder path for a species."""
        # Sanitize name
        clean_name = name_sci.replace(' ', '_')
        for char in '<>:"/\\|?*':
            clean_name = clean_name.replace(char, '')
        
        folder_name = f"{bird_id:03d}.{clean_name}"
        return self.dataset_path / folder_name
    
    def count_valid_images(self, folder_path):
        """Count existing valid images in folder."""
        if not folder_path.exists():
            return 0
        
        count = 0
        for file in folder_path.glob('*.jpg'):
            if file.stat().st_size > 10000:  # At least 10KB
                count += 1
        return count
    
    def crawl_species(self, bird_id, name_sci, name_vi):
        """Crawl images for a single species."""
        folder_path = self.get_species_folder(bird_id, name_sci)
        folder_path.mkdir(exist_ok=True)
        
        # Check existing images
        existing_count = self.count_valid_images(folder_path)
        if existing_count >= IMAGES_PER_SPECIES:
            logger.info(f"[{bird_id:03d}] {name_vi} - Already complete ({existing_count} images)")
            return existing_count, existing_count
        
        logger.info(f"[{bird_id:03d}] Starting crawl for {name_vi} ({name_sci})")
        logger.info(f"  Current: {existing_count}/{IMAGES_PER_SPECIES} images")
        
        downloaded = 0
        valid = existing_count
        rejected = 0
        page = 1
        max_pages = 20  # Limit to prevent infinite loops
        
        species_key = f"{bird_id}_{name_sci}"
        if species_key not in self.progress:
            self.progress[species_key] = {
                'bird_id': bird_id,
                'name_sci': name_sci,
                'name_vi': name_vi,
                'downloaded': existing_count,
                'last_updated': datetime.now().isoformat()
            }
        
        # Try with location filter first, then without if not enough results
        use_location = True
        no_location_tried = False
        
        while valid < IMAGES_PER_SPECIES and page <= max_pages:
            logger.info(f"  Fetching page {page}..." + (" (near Xuan Thuy)" if use_location else " (worldwide)"))
            observations = self.crawler.search_observations(name_sci, per_page=30, page=page, use_location=use_location)
            
            if not observations:
                if use_location and not no_location_tried:
                    logger.info(f"  No results with location filter, trying worldwide...")
                    use_location = False
                    no_location_tried = True
                    page = 1  # Restart from page 1
                    continue
                else:
                    logger.warning(f"  No more observations found on page {page}")
                    break
            
            for obs in observations:
                if valid >= IMAGES_PER_SPECIES:
                    break
                
                # Get photos from observation
                photos = obs.get('photos', [])
                if not photos:
                    continue
                
                # Try each photo in the observation
                for photo in photos[:2]:  # Max 2 photos per observation
                    if valid >= IMAGES_PER_SPECIES:
                        break
                    
                    # Get original size photo URL
                    photo_url = photo.get('url', '')
                    if not photo_url:
                        continue
                    
                    # Generate filename
                    obs_id = obs.get('id', 'unknown')
                    photo_id = photo.get('id', 'unknown')
                    filename = f"{name_sci.replace(' ', '_')}_{obs_id}_{photo_id}.jpg"
                    save_path = folder_path / filename
                    
                    # Skip if already exists
                    if save_path.exists():
                        continue
                    
                    # Download image
                    logger.info(f"    Downloading: {filename}")
                    if not self.crawler.download_image(photo_url, save_path):
                        rejected += 1
                        continue
                    
                    downloaded += 1
                    
                    # Validate image quality
                    is_valid, checks = self.quality_checker.validate_image(save_path)
                    
                    if is_valid:
                        valid += 1
                        logger.info(f"    ✓ Valid image ({valid}/{IMAGES_PER_SPECIES}) - "
                                  f"Size: {checks['width']}x{checks['height']}, "
                                  f"Sharpness: {checks['sharpness_score']:.1f}")
                    else:
                        # Remove invalid image
                        os.remove(save_path)
                        rejected += 1
                        reason = []
                        if not checks['size_ok']:
                            reason.append(f"small size ({checks['width']}x{checks['height']})")
                        if not checks['sharp']:
                            reason.append(f"blurry ({checks['sharpness_score']:.1f})")
                        if not checks['aspect_ok']:
                            reason.append("bad aspect ratio")
                        logger.warning(f"    ✗ Rejected: {', '.join(reason)}")
                    
                    # Update progress
                    self.progress[species_key]['downloaded'] = valid
                    self.progress[species_key]['last_updated'] = datetime.now().isoformat()
                    self.save_progress()
                    
                    # Rate limiting
                    time.sleep(REQUEST_DELAY)
            
            page += 1
            time.sleep(REQUEST_DELAY * 2)  # Longer delay between pages
        
        logger.info(f"[{bird_id:03d}] {name_vi} - Completed!")
        logger.info(f"  Final: {valid}/{IMAGES_PER_SPECIES} images")
        logger.info(f"  Downloaded: {downloaded}, Valid: {valid}, Rejected: {rejected}")
        logger.info("")
        
        return valid, downloaded
    
    def run(self):
        """Run the crawling process for all species."""
        birds = self.get_birds_from_db()
        logger.info(f"Starting image crawl for {len(birds)} species")
        logger.info(f"Target: {IMAGES_PER_SPECIES} images per species")
        logger.info(f"Search area: {SEARCH_RADIUS_KM}km from Xuân Thủy National Park")
        logger.info("="*70)
        
        total_valid = 0
        total_downloaded = 0
        completed_species = 0
        
        for bird_id, name_sci, name_vi, name_en in birds:
            try:
                valid, downloaded = self.crawl_species(bird_id, name_sci, name_vi)
                total_valid += valid
                total_downloaded += downloaded
                
                if valid >= IMAGES_PER_SPECIES:
                    completed_species += 1
                
            except KeyboardInterrupt:
                logger.info("\nCrawling interrupted by user")
                break
            except Exception as e:
                logger.error(f"Error crawling {name_vi}: {e}")
                import traceback
                traceback.print_exc()
                continue
        
        logger.info("="*70)
        logger.info("CRAWLING SUMMARY")
        logger.info(f"Completed species: {completed_species}/{len(birds)}")
        logger.info(f"Total valid images: {total_valid}")
        logger.info(f"Total downloaded: {total_downloaded}")
        logger.info("="*70)


if __name__ == '__main__':
    try:
        # Check if opencv and numpy are installed
        import cv2
        import numpy
        
        manager = ImageCrawlManager()
        manager.run()
        
    except ImportError as e:
        print(f"\nError: Missing required package")
        print(f"Please install: pip install opencv-python numpy requests")
        print(f"Details: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
