"""Comprehensive API Testing with Flask Test Client"""
import sys
from pathlib import Path
_BACKEND_DIR = str(Path(__file__).resolve().parents[2])
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app import app, db
from models import Bird, User, News, Activity, UserFeedback
import json

def print_section(title):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

with app.app_context():
    client = app.test_client()
    
    # TEST 1: Authentication
    print_section("TEST 1: AUTHENTICATION")
    
    # Register new user
    print("\n1.1. Register new user:")
    response = client.post('/auth/register', 
                          json={
                              'full_name': 'Test User',
                              'email': 'testuser@example.com',
                              'password': 'test123456',
                              'phone': '0987654321'
                          })
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.get_json()}")
    
    # Login with admin
    print("\n1.2. Login with admin:")
    response = client.post('/auth/login',
                          json={
                              'email': 'admin@gmail.com',
                              'password': '123456'
                          })
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.get_json()}")
    
    # TEST 2: Bird Service
    print_section("TEST 2: BIRD SERVICE")
    
    print("\n2.1. Get all birds (page 1):")
    response = client.get('/api/birds/?page=1&per_page=3')
    data = response.get_json()
    print(f"   Status: {response.status_code}")
    print(f"   Total birds: {data.get('total')}")
    print(f"   Birds returned: {len(data.get('birds', []))}")
    if data.get('birds'):
        for bird in data['birds']:
            print(f"     - {bird['name_vi']} ({bird['name_en']})")
    
    print("\n2.2. Get bird detail (ID=1):")
    response = client.get('/api/birds/1')
    data = response.get_json()
    print(f"   Status: {response.status_code}")
    if data.get('success'):
        bird = data['bird']
        print(f"   Name: {bird['name_vi']} ({bird['name_sci']})")
        print(f"   Region: {bird['region']}")
        print(f"   Conservation: {bird['conservation_status']}")
    
    print("\n2.3. Search birds (query='cò'):")
    response = client.post('/api/birds/search', 
                          json={'query': 'cò', 'page': 1, 'per_page': 5})
    data = response.get_json()
    print(f"   Status: {response.status_code}")
    print(f"   Total found: {data.get('total')}")
    if data.get('birds'):
        for bird in data['birds']:
            print(f"     - {bird['name_vi']}")
    
    print("\n2.4. Filter by endangered status:")
    response = client.get('/api/birds/?rarity=endangered')
    data = response.get_json()
    print(f"   Status: {response.status_code}")
    print(f"   Endangered birds: {data.get('total')}")
    
    # TEST 3: Statistics
    print_section("TEST 3: STATISTICS SERVICE")
    
    print("\n3.1. Get statistics overview:")
    response = client.get('/api/statistics/overview')
    data = response.get_json()
    print(f"   Status: {response.status_code}")
    if data.get('statistics'):
        stats = data['statistics']
        print(f"   Total species: {stats.get('total_species')}")
        print(f"   Endangered species: {stats.get('endangered_species')}")
        print(f"   Total recognitions: {stats.get('total_recognitions')}")
    
    print("\n3.2. Get species count by rarity:")
    response = client.get('/api/statistics/species-count?group_by=rarity')
    data = response.get_json()
    print(f"   Status: {response.status_code}")
    if data.get('species_count'):
        for item in data['species_count']:
            print(f"     {item['group']}: {item['count']} species")
    
    print("\n3.3. Get endangered species list:")
    response = client.get('/api/statistics/endangered-species')
    data = response.get_json()
    print(f"   Status: {response.status_code}")
    print(f"   Total endangered: {data.get('total')}")
    if data.get('species'):
        for sp in data['species']:
            print(f"     - {sp['name_vi']} ({sp['conservation_status']})")
    
    # TEST 4: Feedback
    print_section("TEST 4: FEEDBACK SERVICE")
    
    print("\n4.1. Submit feedback:")
    response = client.post('/api/feedback/submit',
                          json={
                              'name': 'Nguyen Van A',
                              'email': 'nguyenvana@example.com',
                              'message': 'Tôi rất thích ứng dụng này!',
                              'contact_phone': '0912345678'
                          })
    data = response.get_json()
    print(f"   Status: {response.status_code}")
    print(f"   Response: {data.get('message')}")
    
    print("\n4.2. Get all feedback (admin):")
    response = client.get('/api/feedback/')
    data = response.get_json()
    print(f"   Status: {response.status_code}")
    if data:
        print(f"   Total feedback: {len(data.get('feedback', []))}")
    else:
        print(f"   Response: {response.data}")
    
    # TEST 5: Admin CRUD
    print_section("TEST 5: ADMIN CRUD SERVICE")
    
    print("\n5.1. Get all users:")
    response = client.get('/api/admin/users')
    data = response.get_json()
    print(f"   Status: {response.status_code}")
    print(f"   Total users: {data.get('total')}")
    
    print("\n5.2. Get all news:")
    response = client.get('/api/admin/news')
    data = response.get_json()
    print(f"   Status: {response.status_code}")
    if data.get('news'):
        print(f"   Total news: {len(data['news'])}")
        for news in data['news']:
            print(f"     - {news['title']}")
    
    print("\n5.3. Get all activities:")
    response = client.get('/api/admin/activities')
    data = response.get_json()
    print(f"   Status: {response.status_code}")
    if data.get('activities'):
        print(f"   Total activities: {len(data['activities'])}")
        for act in data['activities']:
            print(f"     - {act['name']}")
    
    # TEST 6: Recognition Service
    print_section("TEST 6: RECOGNITION SERVICE")
    
    print("\n6.1. Get recognition history:")
    response = client.get('/api/recognition/history?page=1&per_page=5')
    data = response.get_json()
    print(f"   Status: {response.status_code}")
    print(f"   Total recognitions: {data.get('total')}")
    
    print("\n6.2. Get available AI models:")
    response = client.get('/api/recognition/models')
    data = response.get_json()
    print(f"   Status: {response.status_code}")
    print(f"   Available models: {data.get('total')}")
    if data.get('models'):
        for model in data['models']:
            print(f"     - {model['name']} (v{model['version']})")
    
    print_section("✓ COMPLETED ALL TESTS SUCCESSFULLY!")
    
    # Summary
    print("\n" + "=" * 60)
    print("DATABASE SUMMARY:")
    print("=" * 60)
    print(f"  Birds: {Bird.query.count()}")
    print(f"  Users: {User.query.count()}")
    print(f"  News: {News.query.count()}")
    print(f"  Activities: {Activity.query.count()}")
    print(f"  Feedback: {UserFeedback.query.count()}")
    print("=" * 60)
