# UML DIAGRAM - HỆ THỐNG QUẢN LÝ BÁO CÁO VÀ PHẢN HỒI (ADMIN)

## 1. USE CASE DIAGRAM

```plantuml
@startuml
left to right direction
skinparam packageStyle rectangle

actor "Admin" as admin
actor "User" as user

rectangle "Hệ thống Quản lý Báo cáo & Phản hồi" {
    usecase "Xem danh sách báo cáo" as UC1
    usecase "Lọc báo cáo theo trạng thái" as UC2
    usecase "Xem chi tiết báo cáo" as UC3
    usecase "Xử lý báo cáo" as UC4
    usecase "Đánh dấu đã xử lý" as UC5
    usecase "Xóa báo cáo" as UC6
    
    usecase "Xem danh sách phản hồi" as UC7
    usecase "Lọc phản hồi theo loại" as UC8
    usecase "Xem chi tiết phản hồi" as UC9
    usecase "Trả lời phản hồi" as UC10
    usecase "Đánh dấu đã xử lý phản hồi" as UC11
    usecase "Xóa phản hồi" as UC12
    
    usecase "Gửi báo cáo lỗi nhận diện" as UC13
    usecase "Gửi liên hệ/phản hồi" as UC14
    
    usecase "Xuất báo cáo thống kê" as UC15
}

admin --> UC1
admin --> UC2
admin --> UC3
admin --> UC4
admin --> UC5
admin --> UC6
admin --> UC7
admin --> UC8
admin --> UC9
admin --> UC10
admin --> UC11
admin --> UC12
admin --> UC15

user --> UC13
user --> UC14

UC4 .> UC5 : <<include>>
UC10 .> UC11 : <<include>>
UC2 .> UC1 : <<extend>>
UC8 .> UC7 : <<extend>>

@enduml
```

---

## 2. CLASS DIAGRAM

```plantuml
@startuml
skinparam classAttributeIconSize 0

class User {
    - id: Integer
    - username: String
    - email: String
    - role: String
    - created_at: DateTime
    --
    + __repr__(): String
}

class RecognitionResult {
    - id: Integer
    - user_id: Integer
    - bird_id: Integer
    - confidence: Float
    - image_path: String
    - created_at: DateTime
    --
    + __repr__(): String
}

class FeedbackReport {
    - id: Integer
    - user_id: Integer
    - recognition_result_id: Integer
    - report_type: String
    - content: Text
    - status: String
    - admin_note: Text
    - created_at: DateTime
    - resolved_at: DateTime
    --
    + __init__()
    + to_dict(): Dict
    + mark_as_resolved(note: String): void
}

class ContactMessage {
    - id: Integer
    - user_id: Integer
    - name: String
    - email: String
    - phone: String
    - message: Text
    - message_type: String
    - status: String
    - admin_response: Text
    - created_at: DateTime
    - responded_at: DateTime
    --
    + __init__()
    + to_dict(): Dict
    + mark_as_responded(response: String): void
}

class Admin {
    - user: User
    --
    + view_all_reports(): List<FeedbackReport>
    + filter_reports(status: String): List<FeedbackReport>
    + get_report_details(id: Integer): FeedbackReport
    + resolve_report(id: Integer, note: String): Boolean
    + delete_report(id: Integer): Boolean
    + view_all_contacts(): List<ContactMessage>
    + filter_contacts(type: String): List<ContactMessage>
    + respond_to_contact(id: Integer, response: String): Boolean
    + delete_contact(id: Integer): Boolean
    + export_statistics(): Dict
}

class ReportStatistics {
    - total_reports: Integer
    - pending_reports: Integer
    - resolved_reports: Integer
    - total_contacts: Integer
    - pending_contacts: Integer
    - resolved_contacts: Integer
    --
    + calculate(): Dict
    + get_report_by_type(): Dict
    + get_contact_by_type(): Dict
}

User "1" -- "0..*" FeedbackReport : submits
User "1" -- "0..*" ContactMessage : sends
User "1" -- "0..*" RecognitionResult : has
RecognitionResult "1" -- "0..*" FeedbackReport : relates to
Admin "1" -- "1" User : is a
Admin "1" -- "0..*" FeedbackReport : manages
Admin "1" -- "0..*" ContactMessage : handles
Admin "1" -- "1" ReportStatistics : generates

@enduml
```

---

## 3. SEQUENCE DIAGRAM - Xử lý Báo cáo Lỗi

```plantuml
@startuml
actor Admin
participant "Web Interface" as Web
participant "Flask Server" as Flask
participant "Database" as DB
participant "FeedbackReport" as Report

Admin -> Web: Truy cập trang quản lý báo cáo
Web -> Flask: GET /admin (tab="reports")
Flask -> DB: Query all FeedbackReport
DB --> Flask: Return reports list
Flask --> Web: Render admin.html with reports
Web --> Admin: Hiển thị danh sách báo cáo

Admin -> Web: Click xem chi tiết báo cáo
Web -> Flask: GET report details (id)
Flask -> DB: Get report by id
DB --> Flask: Return report data
Flask -> DB: Get related RecognitionResult
DB --> Flask: Return recognition data
Flask --> Web: Return JSON with full details
Web --> Admin: Hiển thị modal chi tiết

Admin -> Web: Nhập ghi chú và đánh dấu đã xử lý
Web -> Flask: POST /api/admin/reports/{id}/resolve
Flask -> Report: mark_as_resolved(note)
Report -> DB: UPDATE status='resolved', admin_note, resolved_at
DB --> Report: Success
Report --> Flask: Return updated report
Flask --> Web: Return success response
Web --> Admin: Hiển thị thông báo thành công

@enduml
```

---

## 4. SEQUENCE DIAGRAM - Xử lý Phản hồi/Liên hệ

```plantuml
@startuml
actor Admin
participant "Web Interface" as Web
participant "Flask Server" as Flask
participant "Database" as DB
participant "ContactMessage" as Contact
participant "Email Service" as Email

Admin -> Web: Truy cập trang quản lý liên hệ
Web -> Flask: GET /admin (tab="contacts")
Flask -> DB: Query all ContactMessage
DB --> Flask: Return contacts list
Flask --> Web: Render admin.html with contacts
Web --> Admin: Hiển thị danh sách liên hệ

Admin -> Web: Click xem chi tiết liên hệ
Web -> Flask: GET contact details (id)
Flask -> DB: Get contact by id
DB --> Flask: Return contact data
Flask --> Web: Return JSON with details
Web --> Admin: Hiển thị modal chi tiết

Admin -> Web: Nhập câu trả lời
Web -> Flask: POST /api/admin/contacts/{id}/respond
Flask -> Contact: mark_as_responded(response)
Contact -> DB: UPDATE status='responded', admin_response, responded_at
DB --> Contact: Success
Contact --> Flask: Return updated contact

alt Email được cung cấp
    Flask -> Email: Send response email to user
    Email --> Flask: Email sent
end

Flask --> Web: Return success response
Web --> Admin: Hiển thị thông báo đã gửi

@enduml
```

---

## 5. STATE DIAGRAM - Trạng thái Báo cáo

```plantuml
@startuml
[*] --> Pending : User gửi báo cáo

Pending --> Reviewing : Admin xem báo cáo
Reviewing --> Pending : Admin chưa xử lý
Reviewing --> Resolved : Admin xử lý xong
Resolved --> [*]

Pending --> Deleted : Admin xóa
Reviewing --> Deleted : Admin xóa
Deleted --> [*]

note right of Pending
  Trạng thái mặc định
  khi user gửi báo cáo
end note

note right of Resolved
  Có admin_note
  Có resolved_at timestamp
end note

@enduml
```

---

## 6. ACTIVITY DIAGRAM - Quy trình xử lý Báo cáo

```plantuml
@startuml
start

:User phát hiện lỗi nhận diện;
:User gửi báo cáo với nội dung mô tả;
:Hệ thống lưu báo cáo vào DB;
:Đặt status = "pending";

fork
    :Gửi thông báo đến Admin;
fork again
    :Lưu log hệ thống;
end fork

:Admin vào trang quản lý;
:Xem danh sách báo cáo pending;

if (Có báo cáo mới?) then (yes)
    :Chọn báo cáo cần xử lý;
    :Xem chi tiết báo cáo;
    :Xem kết quả nhận diện liên quan;
    
    if (Báo cáo hợp lệ?) then (yes)
        :Phân tích lỗi;
        :Ghi chú nguyên nhân;
        
        if (Cần cập nhật model?) then (yes)
            :Thêm vào danh sách cải thiện;
        endif
        
        :Đánh dấu "resolved";
        :Lưu ghi chú xử lý;
        :Cập nhật resolved_at;
    else (no/spam)
        :Xóa báo cáo;
    endif
else (no)
    :Không có báo cáo cần xử lý;
endif

:Cập nhật thống kê;
stop

@enduml
```

---

## 7. COMPONENT DIAGRAM - Kiến trúc Module

```plantuml
@startuml
package "Backend" {
    [Flask App] as app
    [Feedback Service] as feedback
    [Contact Service] as contact
    [Admin Service] as admin
    [Database ORM] as orm
}

package "Frontend" {
    [Admin Dashboard] as dashboard
    [Report Modal] as reportModal
    [Contact Modal] as contactModal
    [Statistics View] as stats
}

package "Database" {
    database "SQLite" {
        [feedback_reports] as feedbackTable
        [contact_messages] as contactTable
        [users] as usersTable
        [recognition_results] as resultsTable
    }
}

dashboard --> app : HTTP/JSON
reportModal --> app : HTTP/JSON
contactModal --> app : HTTP/JSON
stats --> app : HTTP/JSON

app --> feedback
app --> contact
app --> admin

feedback --> orm
contact --> orm
admin --> orm

orm --> feedbackTable
orm --> contactTable
orm --> usersTable
orm --> resultsTable

@enduml
```

---

## 8. ER DIAGRAM - Database Schema

```plantuml
@startuml
entity "users" {
    * id : INTEGER <<PK>>
    --
    username : VARCHAR(80)
    email : VARCHAR(120)
    password_hash : VARCHAR(255)
    role : VARCHAR(20)
    created_at : DATETIME
}

entity "recognition_results" {
    * id : INTEGER <<PK>>
    --
    user_id : INTEGER <<FK>>
    bird_id : INTEGER <<FK>>
    image_path : VARCHAR(255)
    confidence : FLOAT
    created_at : DATETIME
}

entity "feedback_reports" {
    * id : INTEGER <<PK>>
    --
    user_id : INTEGER <<FK>>
    recognition_result_id : INTEGER <<FK>>
    report_type : VARCHAR(50)
    content : TEXT
    status : VARCHAR(20)
    admin_note : TEXT
    created_at : DATETIME
    resolved_at : DATETIME
}

entity "contact_messages" {
    * id : INTEGER <<PK>>
    --
    user_id : INTEGER <<FK>>
    name : VARCHAR(100)
    email : VARCHAR(120)
    phone : VARCHAR(20)
    message : TEXT
    message_type : VARCHAR(50)
    status : VARCHAR(20)
    admin_response : TEXT
    created_at : DATETIME
    responded_at : DATETIME
}

users ||--o{ recognition_results : "creates"
users ||--o{ feedback_reports : "submits"
users ||--o{ contact_messages : "sends"
recognition_results ||--o{ feedback_reports : "relates to"

@enduml
```

---

## 9. DEPLOYMENT DIAGRAM

```plantuml
@startuml
node "Client Browser" {
    [Web Interface]
}

node "Web Server" {
    [Flask Application]
    [Static Files]
}

node "Database Server" {
    database "SQLite DB" {
        [feedback_reports]
        [contact_messages]
    }
}

node "File Server" {
    folder "uploads/" {
        [Recognition Images]
    }
}

[Web Interface] --> [Flask Application] : HTTP/HTTPS
[Flask Application] --> [SQLite DB] : SQL
[Flask Application] --> [Recognition Images] : File I/O
[Flask Application] --> [Static Files] : Serve

@enduml
```

---

## 10. MÔ TẢ CHỨC NĂNG CHI TIẾT

### 10.1. Quản lý Báo cáo (Feedback Reports)

**Các chức năng chính:**

1. **Xem danh sách báo cáo**
   - Hiển thị tất cả báo cáo từ users
   - Thông tin: User, loại báo cáo, nội dung, trạng thái, thời gian
   - Sắp xếp theo thời gian mới nhất

2. **Lọc và tìm kiếm**
   - Lọc theo trạng thái: Pending, Resolved
   - Lọc theo loại báo cáo
   - Tìm kiếm theo user, nội dung

3. **Xem chi tiết báo cáo**
   - Thông tin user gửi báo cáo
   - Kết quả nhận diện liên quan
   - Hình ảnh đã upload
   - Độ tin cậy của kết quả
   - Nội dung báo cáo chi tiết

4. **Xử lý báo cáo**
   - Thêm ghi chú của admin
   - Đánh dấu đã xử lý (resolved)
   - Lưu thời gian xử lý
   - Cập nhật trạng thái

5. **Xóa báo cáo**
   - Xóa báo cáo spam hoặc không hợp lệ
   - Xác nhận trước khi xóa

### 10.2. Quản lý Liên hệ/Phản hồi (Contact Messages)

**Các chức năng chính:**

1. **Xem danh sách liên hệ**
   - Hiển thị tất cả tin nhắn liên hệ
   - Thông tin: Tên, email, phone, loại tin nhắn, trạng thái
   - Sắp xếp theo thời gian

2. **Lọc và tìm kiếm**
   - Lọc theo trạng thái: Pending, Responded
   - Lọc theo loại tin nhắn: Feedback, Question, Suggestion, Other
   - Tìm kiếm theo tên, email, nội dung

3. **Xem chi tiết liên hệ**
   - Thông tin người gửi đầy đủ
   - Nội dung tin nhắn
   - Lịch sử phản hồi (nếu có)

4. **Trả lời liên hệ**
   - Nhập câu trả lời
   - Lưu phản hồi vào database
   - Gửi email (tùy chọn)
   - Đánh dấu đã trả lời

5. **Thống kê**
   - Tổng số báo cáo/liên hệ
   - Số pending/resolved
   - Thống kê theo loại
   - Xu hướng theo thời gian

---

## 11. API ENDPOINTS

### Báo cáo (Reports)
- `GET /api/admin/reports` - Lấy danh sách báo cáo
- `GET /api/admin/reports/:id` - Chi tiết báo cáo
- `POST /api/admin/reports/:id/resolve` - Xử lý báo cáo
- `DELETE /api/admin/reports/:id` - Xóa báo cáo

### Liên hệ (Contacts)
- `GET /api/admin/contacts` - Lấy danh sách liên hệ
- `GET /api/admin/contacts/:id` - Chi tiết liên hệ
- `POST /api/admin/contacts/:id/respond` - Trả lời liên hệ
- `DELETE /api/admin/contacts/:id` - Xóa liên hệ

### Thống kê (Statistics)
- `GET /api/admin/statistics/reports` - Thống kê báo cáo
- `GET /api/admin/statistics/contacts` - Thống kê liên hệ

---

## 12. DATABASE CONSTRAINTS

```sql
-- Feedback Reports Constraints
ALTER TABLE feedback_reports 
    ADD CONSTRAINT fk_report_user 
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;

ALTER TABLE feedback_reports 
    ADD CONSTRAINT fk_report_result 
    FOREIGN KEY (recognition_result_id) REFERENCES recognition_results(id) ON DELETE CASCADE;

ALTER TABLE feedback_reports 
    ADD CONSTRAINT chk_report_status 
    CHECK (status IN ('pending', 'resolved'));

-- Contact Messages Constraints
ALTER TABLE contact_messages 
    ADD CONSTRAINT fk_contact_user 
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL;

ALTER TABLE contact_messages 
    ADD CONSTRAINT chk_contact_status 
    CHECK (status IN ('pending', 'responded'));

ALTER TABLE contact_messages 
    ADD CONSTRAINT chk_message_type 
    CHECK (message_type IN ('feedback', 'question', 'suggestion', 'other'));
```

---

*Tài liệu UML được tạo ngày: 2025-12-20*
