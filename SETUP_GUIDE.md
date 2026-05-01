# LMS Automation - Project Structure & Setup Guide

## Directory Structure

```
LMS/
├── backend/
│   ├── config/                          # Configuration files
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   ├── apps/
│   │   ├── users/                       # User management
│   │   │   ├── models.py
│   │   │   ├── views.py
│   │   │   ├── serializers.py
│   │   │   └── urls.py
│   │   ├── courses/                     # Course management
│   │   │   ├── models.py
│   │   │   ├── views.py
│   │   │   └── urls.py
│   │   ├── content/                     # Content management
│   │   │   ├── models.py
│   │   │   ├── views.py
│   │   │   └── urls.py
│   │   ├── enrollment/                  # Enrollment & rules
│   │   │   ├── models.py
│   │   │   ├── views.py
│   │   │   ├── rules_engine.py          # Rules validation logic
│   │   │   └── urls.py
│   │   ├── attendance/                  # Attendance tracking
│   │   │   ├── models.py
│   │   │   ├── views.py
│   │   │   └── urls.py
│   │   ├── grades/                      # Grade management
│   │   │   ├── models.py
│   │   │   ├── views.py
│   │   │   └── urls.py
│   │   ├── analytics/                   # Analytics & tracking
│   │   │   ├── models.py
│   │   │   ├── views.py
│   │   │   └── urls.py
│   │   └── recommendations/             # AI recommendations
│   │       ├── models.py
│   │       ├── views.py
│   │       ├── ml_engine.py             # ML logic
│   │       └── urls.py
│   ├── services/
│   │   ├── ai_service.py                # AI/ML service
│   │   ├── attendance_service.py
│   │   ├── email_service.py
│   │   └── analytics_service.py
│   ├── middleware/
│   │   ├── auth.py
│   │   └── error_handler.py
│   ├── requirements.txt
│   ├── manage.py
│   └── .env.example
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Dashboard/
│   │   │   ├── CourseList/
│   │   │   ├── StudentProgress/
│   │   │   ├── Attendance/
│   │   │   └── Recommendations/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── store/                       # Redux/State management
│   │   └── App.js
│   ├── package.json
│   └── .env.example
├── ml_models/
│   ├── recommendation_model.pkl
│   ├── risk_prediction_model.pkl
│   └── training_scripts/
│       ├── train_recommender.py
│       └── train_risk_predictor.py
├── docs/
│   ├── API_DOCUMENTATION.md
│   ├── INSTALLATION.md
│   └── DATABASE_SCHEMA.md
├── docker-compose.yml
├── Dockerfile
└── README.md
```

---

## Backend Setup Instructions

### 1. Prerequisites
- Python 3.8+
- PostgreSQL 12+
- Redis
- pip/virtualenv

### 2. Installation

```bash
# Navigate to backend
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Start server
python manage.py runserver
```

### 3. Environment Variables (.env)
```
DEBUG=True
SECRET_KEY=your-secret-key-here
DATABASE_URL=postgresql://user:password@localhost:5432/lms_db
REDIS_URL=redis://localhost:6379/0
AI_MODEL_PATH=../ml_models/
ALLOWED_HOSTS=localhost,127.0.0.1
```

---

## Frontend Setup Instructions

### 1. Prerequisites
- Node.js 14+
- npm/yarn

### 2. Installation

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Create .env file
cp .env.example .env

# Start development server
npm start
```

### 3. Environment Variables (.env)
```
REACT_APP_API_URL=http://localhost:8000/api
REACT_APP_VERSION=1.0.0
```

---

## Docker Deployment

### Run with Docker Compose

```bash
# Build and run all services
docker-compose up -d

# Stop all services
docker-compose down

# View logs
docker-compose logs -f
```

The system includes:
- PostgreSQL database container
- Redis cache container
- Django backend container
- React frontend container

---

## Key Backend Models

### User Model
```python
class User(AbstractUser):
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('instructor', 'Instructor'),
        ('admin', 'Administrator'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    department = models.CharField(max_length=100)
    student_id = models.CharField(max_length=20, unique=True, null=True)
    gpa = models.DecimalField(max_digits=3, decimal_places=2, default=0.0)
```

### Course Model
```python
class Course(models.Model):
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=10, unique=True)
    description = models.TextField()
    instructor = models.ForeignKey(User, on_delete=models.CASCADE)
    credits = models.IntegerField()
    capacity = models.IntegerField()
    prerequisites = models.ManyToManyField('self', blank=True, symmetrical=False)
    created_at = models.DateTimeField(auto_now_add=True)
```

### Enrollment Model
```python
class Enrollment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('dropped', 'Dropped'),
    ]
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    enrollment_date = models.DateTimeField(auto_now_add=True)
    grade = models.DecimalField(max_digits=3, decimal_places=2, null=True)
```

### Attendance Model
```python
class Attendance(models.Model):
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('excused', 'Excused'),
    ]
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    recorded_at = models.DateTimeField(auto_now_add=True)
```

### Enrollment Rules Model
```python
class EnrollmentRule(models.Model):
    rule_name = models.CharField(max_length=255)
    condition_type = models.CharField(max_length=50)  # 'gpa', 'prerequisite', 'capacity'
    condition_value = models.JSONField()  # Store rule conditions
    priority = models.IntegerField()  # Higher = checked first
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
```

### Recommendation Model
```python
class Recommendation(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    recommended_course = models.ForeignKey(Course, on_delete=models.CASCADE)
    confidence_score = models.DecimalField(max_digits=3, decimal_places=2)
    reason = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    is_viewed = models.BooleanField(default=False)
```

---

## API Endpoints Overview

### Authentication
- `POST /api/auth/login` - User login
- `POST /api/auth/register` - User registration
- `POST /api/auth/logout` - User logout
- `POST /api/auth/refresh` - Refresh JWT token

### Courses
- `GET /api/courses/` - List all courses
- `POST /api/courses/` - Create course (instructor)
- `GET /api/courses/{id}/` - Get course details
- `PUT /api/courses/{id}/` - Update course
- `DELETE /api/courses/{id}/` - Delete course

### Enrollment
- `GET /api/enrollments/` - List student enrollments
- `POST /api/enrollments/` - Enroll in course (validates rules)
- `GET /api/enrollments/{id}/` - Get enrollment details
- `PUT /api/enrollments/{id}/` - Update enrollment status

### Attendance
- `GET /api/attendance/` - Get attendance records
- `POST /api/attendance/` - Record attendance
- `GET /api/attendance/{student_id}/report` - Generate attendance report
- `POST /api/attendance/check-in` - Mobile check-in

### Grades & Submissions
- `GET /api/grades/` - Get grades
- `POST /api/submissions/` - Submit assignment
- `PUT /api/grades/{id}/` - Record grade

### Recommendations
- `GET /api/recommendations/` - Get recommendations for student
- `GET /api/recommendations/suggest` - Generate AI recommendations
- `PUT /api/recommendations/{id}/viewed` - Mark as viewed

### Analytics
- `GET /api/analytics/student-progress` - Student progress report
- `GET /api/analytics/course-analytics` - Course analytics
- `GET /api/analytics/attendance-stats` - Attendance statistics
- `GET /api/analytics/at-risk-students` - Predict at-risk students

---

## Rules Engine Implementation Example

```python
# apps/enrollment/rules_engine.py

class EnrollmentRulesEngine:
    def validate_enrollment(self, student, course):
        """
        Validates if a student can enroll in a course
        """
        rules = EnrollmentRule.objects.filter(is_active=True).order_by('-priority')
        
        for rule in rules:
            if rule.condition_type == 'gpa':
                if not self.check_gpa_requirement(student, rule):
                    return False, f"GPA too low. Required: {rule.condition_value['min_gpa']}"
            
            elif rule.condition_type == 'prerequisite':
                if not self.check_prerequisites(student, course):
                    return False, "Prerequisites not met"
            
            elif rule.condition_type == 'capacity':
                if not self.check_capacity(course):
                    return False, "Course is full"
            
            elif rule.condition_type == 'attendance':
                if not self.check_attendance(student, rule):
                    return False, "Attendance requirement not met"
        
        return True, "Enrollment approved"
```

---

## AI/ML Engine Overview

### Recommendation System
```python
# services/ai_service.py

class RecommendationEngine:
    def generate_recommendations(self, student):
        """Generate personalized course recommendations"""
        # 1. Get student's learning history
        # 2. Get student's performance metrics
        # 3. Apply collaborative filtering
        # 4. Score courses based on similarity
        # 5. Return top 5 recommendations
```

### Predictive Analytics
```python
class RiskPredictionModel:
    def predict_at_risk_students(self):
        """Predict students at risk of dropping out"""
        # 1. Collect historical data
        # 2. Extract features (attendance, grades, engagement)
        # 3. Apply ML model
        # 4. Generate risk scores
```

---

## Testing Strategy

```bash
# Run unit tests
python manage.py test

# Run specific test module
python manage.py test apps.enrollment.tests

# Run with coverage
coverage run --source='.' manage.py test
coverage report
coverage html
```

---

## Deployment Checklist

- [ ] Set DEBUG=False
- [ ] Configure SECRET_KEY
- [ ] Setup HTTPS
- [ ] Configure ALLOWED_HOSTS
- [ ] Setup database backups
- [ ] Configure logging
- [ ] Setup monitoring
- [ ] Configure email service
- [ ] Run security checks
- [ ] Performance optimization
- [ ] Load testing

---

## Support & Documentation

See:
- `docs/API_DOCUMENTATION.md` - Detailed API docs
- `docs/DATABASE_SCHEMA.md` - Database schema details
- `docs/INSTALLATION.md` - Detailed installation guide
