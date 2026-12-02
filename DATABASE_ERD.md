## SƠ ĐỒ ERD - HỆ THỐNG QUẢN LÝ CHIM VƯỜN QUỐC GIA XUÂN THỦY

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          DATABASE SCHEMA (SQLite)                            │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────┐
│         USERS               │
├─────────────────────────────┤
│ 🔑 id (PK)                  │
│ 🔒 username (unique)        │
│ 📧 email (unique)           │
│ 🔐 password (nullable)      │
│ 👤 role                     │
│ 🌐 oauth_provider          │
│ ✓  is_verified             │
│ 📅 created_at              │
└─────────────────────────────┘
        │
        │ 1:N
        ├──────────────────────────────────┐
        │                                  │
        ▼                                  ▼
┌─────────────────────────────┐   ┌─────────────────────────────┐
│   RECOGNITION_RESULTS       │   │ MISIDENTIFICATION_REPORTS   │
├─────────────────────────────┤   ├─────────────────────────────┤
│ 🔑 id (PK)                  │   │ 🔑 id (PK)                  │
│ 🔗 user_id (FK → users)     │◄──┤ 🔗 user_id (FK → users)     │
│ 🖼️ image_path              │   │ 🔗 result_id (FK → recog...)│
│ 🔗 bird_id (FK → birds)     │   │ 📝 report_content           │
│ 📊 confidence               │   │ 🏷️ status                   │
│ 🔗 model_id (FK → models)   │   │ 💬 admin_note               │
│ 📅 created_at              │   │ 📅 created_at              │
└─────────────────────────────┘   └─────────────────────────────┘
        │ N:1                              │
        │                                  │ N:1
        ▼                                  ▼
┌─────────────────────────────┐   ┌─────────────────────────────┐
│          BIRDS              │   │   RECOGNITION_RESULTS       │
├─────────────────────────────┤   │   (self-reference)          │
│ 🔑 id (PK)                  │   └─────────────────────────────┘
│ 🇻🇳 name_vi                 │
│ 🇬🇧 name_en                 │
│ 🔬 name_sci (unique)        │
│ 📝 description              │
│ ✨ characteristics          │
│ 🗺️ region                   │
│ 🌱 season                   │
│ 🔴 rarity_level             │
│ 🛡️ conservation_status      │
│ 🖼️ image                    │
│ 📅 created_at              │
│ 🔄 updated_at              │
└─────────────────────────────┘


┌─────────────────────────────┐
│         AI_MODELS           │
├─────────────────────────────┤
│ 🔑 id (PK)                  │
│ 🏷️ name                     │
│ 📌 version                  │
│ 📊 accuracy                 │
│ 📝 description              │
│ 📁 file_path                │
│ ✓  is_active               │
│ 📅 created_at              │
└─────────────────────────────┘
        │ 1:N
        │
        ▼
┌─────────────────────────────┐
│   RECOGNITION_RESULTS       │
│   (already shown above)     │
└─────────────────────────────┘


┌─────────────────────────────┐
│           NEWS              │
├─────────────────────────────┤
│ 🔑 id (PK)                  │
│ 📰 title                    │
│ 📝 content                  │
│ 🖼️ image                    │
│ 🔗 author_id (FK → users)   │─ ─ ─ ─ ┐
│ 📅 created_at              │         │
│ 🔄 updated_at              │         │ N:1 (optional)
└─────────────────────────────┘         │
                                        ▼
                              ┌─────────────────────────────┐
                              │         USERS               │
                              │     (already shown)         │
                              └─────────────────────────────┘


┌─────────────────────────────┐
│        ACTIVITIES           │
├─────────────────────────────┤
│ 🔑 id (PK)                  │
│ 🏷️ title                    │
│ 📂 category                 │
│ 📝 description              │
│ 🖼️ image                    │
│ 🎨 icon                     │
│ 📅 created_at              │
│ 🔄 updated_at              │
└─────────────────────────────┘


┌─────────────────────────────┐
│      USER_FEEDBACK          │
├─────────────────────────────┤
│ 🔑 id (PK)                  │
│ 👤 name                     │
│ 📧 email                    │
│ 💬 message                  │
│ 🏷️ status                   │
│ 📝 admin_note               │
│ 📅 created_at              │
└─────────────────────────────┘


┌─────────────────────────────┐
│    STATISTICS_REPORTS       │
├─────────────────────────────┤
│ 🔑 id (PK)                  │
│ 📊 report_type              │
│ 📋 data (JSON)              │
│ 🔗 created_by (FK → users)  │─ ─ ─ ─ ┐
│ 📅 created_at              │         │
└─────────────────────────────┘         │ N:1 (optional)
                                        ▼
                              ┌─────────────────────────────┐
                              │         USERS               │
                              │     (already shown)         │
                              └─────────────────────────────┘


═══════════════════════════════════════════════════════════════════════════════
                            QUAN HỆ (RELATIONSHIPS)
═══════════════════════════════════════════════════════════════════════════════

┌─────────────────┬────────────────────────────────┬───────────────────────────┐
│  Parent Table   │        Relationship            │      Child Table          │
├─────────────────┼────────────────────────────────┼───────────────────────────┤
│ USERS           │ 1:N (cascade delete)           │ RECOGNITION_RESULTS       │
│ USERS           │ 1:N (cascade delete)           │ MISIDENTIFICATION_REPORTS │
│ USERS           │ 1:N (optional)                 │ NEWS                      │
│ USERS           │ 1:N (optional)                 │ STATISTICS_REPORTS        │
│ BIRDS           │ 1:N                            │ RECOGNITION_RESULTS       │
│ AI_MODELS       │ 1:N                            │ RECOGNITION_RESULTS       │
│ RECOGNITION_    │ 1:N (cascade delete)           │ MISIDENTIFICATION_REPORTS │
│   RESULTS       │                                │                           │
└─────────────────┴────────────────────────────────┴───────────────────────────┘


═══════════════════════════════════════════════════════════════════════════════
                        THỐNG KÊ SỐ LƯỢNG (CURRENT)
═══════════════════════════════════════════════════════════════════════════════

📊 USERS: ~2 records (demo, admin)
🐦 BIRDS: 234 species
📰 NEWS: 4 articles
🎯 ACTIVITIES: 10 activities
🤖 AI_MODELS: 0 (chưa có model)
🔍 RECOGNITION_RESULTS: 0 (chưa nhận diện)
⚠️  MISIDENTIFICATION_REPORTS: 0
💬 USER_FEEDBACK: 0
📈 STATISTICS_REPORTS: 0


═══════════════════════════════════════════════════════════════════════════════
                        INDEXES & CONSTRAINTS
═══════════════════════════════════════════════════════════════════════════════

UNIQUE CONSTRAINTS:
  • users.username
  • users.email
  • birds.name_sci

FOREIGN KEY CONSTRAINTS:
  • recognition_results.user_id → users.id (CASCADE DELETE)
  • recognition_results.bird_id → birds.id
  • recognition_results.model_id → ai_models.id
  • misidentification_reports.user_id → users.id (CASCADE DELETE)
  • misidentification_reports.result_id → recognition_results.id (CASCADE DELETE)
  • news.author_id → users.id (optional)
  • statistics_reports.created_by → users.id (optional)

DEFAULT VALUES:
  • users.role = 'user'
  • users.is_verified = False
  • ai_models.is_active = True
  • misidentification_reports.status = 'pending'
  • user_feedback.status = 'pending'
  • All created_at = current timestamp
  • All updated_at = current timestamp (auto-update)


═══════════════════════════════════════════════════════════════════════════════
                        BUSINESS LOGIC NOTES
═══════════════════════════════════════════════════════════════════════════════

1. AUTHENTICATION:
   - Hỗ trợ cả local login (username/password) và OAuth (gmail, facebook)
   - OAuth users có password = NULL
   - Role-based access: 'user', 'admin'

2. BIRD RECOGNITION WORKFLOW:
   User → Upload Image → AI Model → Recognition Result → Bird Info
   └─> If incorrect → Misidentification Report → Admin Review

3. CONSERVATION STATUS CODES:
   LC (Least Concern), NT (Near Threatened), VU (Vulnerable),
   EN (Endangered), CR (Critically Endangered)

4. RARITY LEVELS:
   common, rare, endangered

5. ACTIVITY CATEGORIES:
   research, conservation, environment, tourism

6. CASCADE DELETE PROTECTION:
   - Deleting User → Deletes all RecognitionResults & Reports
   - Deleting RecognitionResult → Deletes all related Reports
   - Deleting Bird → Keep RecognitionResults (bird_id becomes NULL)
   - Deleting AIModel → Keep RecognitionResults (model_id becomes NULL)


═══════════════════════════════════════════════════════════════════════════════
                        FUTURE ENHANCEMENTS
═══════════════════════════════════════════════════════════════════════════════

Potential additions:
□ BirdObservation table (user sightings with location/date)
□ BirdImages table (multiple images per bird)
□ ObservationComments table (community discussion)
□ BirdTags table (many-to-many for characteristics)
□ TrainingDataset table (manage training images)
□ ModelPerformance table (track accuracy over time)
```
