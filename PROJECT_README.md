# LMS Automation System - Complete Python Full-Stack Implementation

## 📚 Project Overview

A comprehensive **Learning Management System (LMS)** automation platform built with **Python Flask**, designed for colleges and educational institutions. This system automatically manages learning content, tracks student progress, handles attendance, enforces enrollment rules, and provides AI-powered course recommendations.

---

## 🎯 Key Features

### 1. **Attendance Management System**
- ✅ Mark attendance for individual students or bulk attendance
- ✅ Automatic attendance tracking with date/time stamps
- ✅ Generate attendance reports and analytics
- ✅ Identify students with low attendance (configurable threshold)
- ✅ Export attendance data to CSV/Excel
- ✅ Track attendance trends over time

### 2. **Rules-Based Enrollment System**
- ✅ Define enrollment eligibility rules per course
- ✅ Check GPA requirements
- ✅ Enforce prerequisite course completion
- ✅ Manage course capacity limits
- ✅ Attendance percentage requirements
- ✅ Automatic eligibility verification
- ✅ Get list of ineligible students with reasons

### 3. **AI-Powered Content Recommendations**
- ✅ Personalized course recommendations using ML algorithms
- ✅ Collaborative filtering (similar students analysis)
- ✅ Content-based recommendations
- ✅ Learning pattern matching
- ✅ GPA alignment scoring
- ✅ Prerequisite-based suggestions
- ✅ Trending courses detection
- ✅ Personalized learning paths

### 4. **Learning Content Management**
- ✅ Upload multiple content types (videos, PDFs, articles, assignments, quizzes)
- ✅ Organize content by difficulty level
- ✅ Track student progress on content
- ✅ Calculate course completion statistics
- ✅ Content recommendations for students
- ✅ Publish/unpublish content management
- ✅ Time spent tracking on content

### 5. **Student Progress Tracking**
- ✅ Real-time progress monitoring
- ✅ Content completion tracking
- ✅ Score recording for assignments/quizzes
- ✅ Learning time analytics
- ✅ Course completion status
- ✅ GPA calculation and updates
- ✅ Individual student dashboards

### 6. **Admin Dashboard**
- ✅ System-wide analytics and overview
- ✅ Student and course management
- ✅ Attendance monitoring
- ✅ Recent activity tracking
- ✅ Enrollment rules configuration
- ✅ Content management oversight

### 7. **Student Dashboard**
- ✅ View enrolled courses
- ✅ Track course progress
- ✅ See personalized recommendations
- ✅ One-click enrollment in recommended courses
- ✅ View learning statistics

### 8. **Instructor Dashboard**
- ✅ Manage their courses
- ✅ Upload and organize content
- ✅ Mark student attendance
- ✅ View student progress
- ✅ Monitor course analytics

---

## 🏗️ Technical Architecture

### Backend Stack
- **Framework**: Flask (Python Web Framework)
- **ORM**: SQLAlchemy
- **Database**: SQLite (development) / PostgreSQL (production)
- **Authentication**: Flask-Login with password hashing
- **API**: RESTful API endpoints
- **ML/AI**: NumPy, Pandas, Scikit-learn for recommendations

### Database Schema
```
Users (admin, instructor, student)
├── Students (with profile info, GPA, credits)
├── Courses (with prerequisites, difficulty levels)
├── Enrollments (student-course relationships)
├── Attendance (date-wise tracking)
├── Content (learning materials)
├── StudentProgress (content completion tracking)
├── EnrollmentRules (eligibility criteria)
├── Recommendations (AI suggestions)
└── Analytics (system metrics)
```

### Frontend Stack
- **HTML5** with Bootstrap 5 for responsive design
- **CSS3** with gradient themes
- **JavaScript** for dynamic interactions
- **Responsive Mobile Design**

---

## 📋 Installation & Setup

### Prerequisites
- Python 3.8+
- pip (Python package manager)
- SQLite3 (included with Python)

### Step 1: Clone/Download Project
```bash
cd c:\Users\CP LAB\Desktop\LSM
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Initialize Database
```bash
python init_db.py
```

This creates:
- All database tables
- Sample admin, instructor, and student users
- Sample courses and enrollments
- Enrollment rules
- Sample course content

### Step 4: Run the Application
```bash
python app.py
```

The application will start on:
- **URL**: http://localhost:5000
- **Local Network**: http://192.168.x.x:5000

---

## 👤 Default Login Credentials

| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `admin123` |
| Instructor | `prof_john` | `john123` |
| Student | `alice_smith` | `student123` |

---

## 📁 Project Structure

```
LSM/
├── app.py                      # Main Flask application
├── models.py                   # Database models (User, Course, Student, etc.)
├── enrollment_rules.py         # Rules engine for enrollment eligibility
├── attendance.py               # Attendance tracking system
├── ai_engine.py               # AI recommendation engine
├── content_manager.py         # Learning content management
├── config.py                  # Configuration settings
├── init_db.py                 # Database initialization script
├── requirements.txt           # Python dependencies
├── .env                       # Environment variables
│
├── templates/                 # HTML templates
│   ├── login.html
│   ├── register.html
│   ├── student_dashboard.html
│   ├── admin_dashboard.html
│   ├── courses.html
│   └── attendance.html
│
├── instance/                  # Instance folder (created at runtime)
│   └── lms_database.db        # SQLite database file
│
└── uploads/                   # User uploaded files (courses, content)
```

---

## 🔌 API Endpoints

### Authentication
- `POST /register` - User registration
- `POST /login` - User login
- `GET /logout` - User logout

### Dashboard
- `GET /dashboard` - Main dashboard (role-based)
- `GET /` - Home/redirect to dashboard

### Courses
- `GET /courses` - List all courses
- `GET /course/<id>` - View course details
- `POST /course/create` - Create new course (admin/instructor)

### Enrollment
- `POST /api/enrollment/request` - Request course enrollment
- `POST /api/enrollment/cancel` - Cancel enrollment
- `POST /api/rules/check` - Check enrollment eligibility
- `POST /api/rules/create` - Create enrollment rule (admin)

### Attendance
- `POST /api/attendance/mark` - Mark student attendance
- `GET /api/attendance/report/<student_id>` - Get attendance report
- `GET /attendance` - Attendance management page

### Content
- `POST /api/content/upload` - Upload course content
- `GET /api/content/<id>/track` - Track content progress

### Recommendations
- `GET /api/recommendations/<student_id>` - Get AI recommendations
- `GET /api/analytics/overview` - Get system analytics

---

## 🤖 AI Recommendation Algorithm

The system uses a **hybrid recommendation approach** combining:

1. **Collaborative Filtering** (30%): Students with similar GPA taking same courses
2. **Learning Pattern Matching** (30%): Difficulty level alignment
3. **GPA Alignment** (20%): Courses matching student's academic performance
4. **Content Overlap** (10%): Relevance to completed courses
5. **Prerequisite Alignment** (10%): Meeting course requirements

Each recommendation receives a score (0-1) and reasoning explanation.

---

## 📊 Database Models

### Users Table
```python
- id, username, email, password_hash
- role (admin/instructor/student)
- is_active, created_at, updated_at
```

### Students Table
```python
- id, user_id, student_id, gpa
- total_credits, enrollment_year, major
- created_at, updated_at
```

### Courses Table
```python
- id, name, course_code, description
- instructor_id, credits, max_students
- difficulty_level (beginner/intermediate/advanced)
- prerequisites, is_active, created_at
```

### Enrollment Table
```python
- id, student_id, course_id
- status (active/completed/cancelled/pending)
- grade, gpa_points, enrollment_date, completion_date
```

### Attendance Table
```python
- id, student_id, course_id
- date, status (present/absent/late/excused)
- remarks, marked_by, created_at
```

### Content Table
```python
- id, course_id, title, content_type
- description, file_path, duration_minutes
- difficulty_level, points_value, is_published
- uploaded_by, created_at, updated_at
```

---

## 🔒 Security Features

✅ Password hashing with Werkzeug  
✅ Session-based authentication with Flask-Login  
✅ CSRF protection ready  
✅ SQL injection prevention via SQLAlchemy ORM  
✅ Role-based access control (Admin/Instructor/Student)  
✅ User input validation  

---

## 📈 Analytics & Reports

The system provides:
- Student enrollment statistics
- Course popularity metrics
- Attendance patterns and trends
- Progress tracking reports
- Course completion rates
- GPA distribution analysis
- Learning time analytics
- Recommendation accuracy metrics

---

## 🚀 Deployment

### Production Deployment (Gunicorn + Nginx)

```bash
# Using Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app

# With environment variables
export FLASK_ENV=production
export DATABASE_URL=postgresql://user:password@localhost/lms_db
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Docker Deployment
```bash
# Build image
docker build -t lms-app .

# Run container
docker run -p 5000:5000 lms-app
```

---

## 📝 Configuration

Edit `config.py` to customize:

```python
# Security
SECRET_KEY = 'your-secret-key'
PASSWORD_MIN_LENGTH = 8

# Database
SQLALCHEMY_DATABASE_URI = 'sqlite:///lms_database.db'

# Attendance
ATTENDANCE_THRESHOLD_WARNING = 75.0  # %
ATTENDANCE_THRESHOLD_CRITICAL = 60.0  # %

# Enrollment
DEFAULT_MAX_ENROLLMENTS = 50
DEFAULT_MIN_GPA = 0.0

# File Upload
MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB
```

---

## 🧪 Testing

```bash
# Run tests
pytest

# With coverage
pytest --cov=.
```

---

## 📚 Learning Content Types Supported

1. **Videos** - Duration tracking, playback progress
2. **PDFs** - Document viewing, notes
3. **Articles** - Reading material, interactive content
4. **Assignments** - Submission tracking, scoring
5. **Quizzes** - Assessment, instant feedback

---

## 🔄 Workflow Example

### Student Enrollment Workflow
1. Student logs in → Views available courses
2. System calculates AI recommendations
3. Student clicks "Enroll" on recommended course
4. System checks enrollment rules (GPA, prerequisites, capacity)
5. If eligible → Automatic enrollment
6. Student can now access course content

### Attendance Workflow
1. Instructor logs in → Views course
2. Marks attendance for students
3. System automatically calculates attendance percentage
4. Low attendance students flagged
5. Reports generated automatically

### Content Management Workflow
1. Instructor uploads content (videos, PDFs, etc.)
2. Content organized by module/difficulty
3. Students access content
4. System tracks progress automatically
5. AI recommends next content based on performance

---

## 🐛 Troubleshooting

### Database Connection Error
```bash
# Delete old database and reinitialize
del instance/lms_database.db
python init_db.py
```

### Port Already in Use
```bash
# Change port in app.py
app.run(debug=True, host='0.0.0.0', port=5001)
```

### Module Import Error
```bash
# Reinstall dependencies
pip install --force-reinstall -r requirements.txt
```

---

## 📞 Support & Documentation

- **GitHub Repository**: [Your repo URL]
- **Issues**: Submit via GitHub Issues
- **Documentation**: See docs/ folder
- **Email**: support@lms.com

---

## 📄 License

This project is licensed under the MIT License - see LICENSE file for details.

---

## 👥 Team Credits

- **Developer**: LMS Automation Team
- **Date**: May 2026
- **Version**: 1.0.0

---

## 🎓 Features Roadmap

- [ ] Video streaming optimization
- [ ] Mobile app (React Native)
- [ ] Advanced analytics dashboard
- [ ] Automated grading system
- [ ] Email notifications
- [ ] Calendar integration
- [ ] Discussion forums
- [ ] Peer review system
- [ ] Certificate generation
- [ ] Integration with payment gateways

---

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open Pull Request

---

**Happy Learning! 🚀**
