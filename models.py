"""
Database Models for LMS Application
Defines all data structures for courses, students, enrollment, attendance, content, etc.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import enum

# This will be initialized by app.py
db = SQLAlchemy()

# ==================== Enums ====================

class UserRole(enum.Enum):
    ADMIN = 'admin'
    INSTRUCTOR = 'instructor'
    STUDENT = 'student'

class EnrollmentStatus(enum.Enum):
    ACTIVE = 'active'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'
    PENDING = 'pending'

class ContentType(enum.Enum):
    VIDEO = 'video'
    PDF = 'pdf'
    ARTICLE = 'article'
    ASSIGNMENT = 'assignment'
    QUIZ = 'quiz'

# ==================== User Model ====================

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='student', nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    courses_taught = db.relationship('Course', backref='instructor', foreign_keys='Course.instructor_id')
    contents_uploaded = db.relationship('Content', backref='uploader', foreign_keys='Content.uploaded_by')
    student_profile = db.relationship('Student', backref='user', uselist=False)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

# ==================== Student Model ====================

class Student(db.Model):
    __tablename__ = 'students'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    student_id = db.Column(db.String(20), unique=True, nullable=False, index=True)
    gpa = db.Column(db.Float, default=0.0)
    total_credits = db.Column(db.Integer, default=0)
    enrollment_year = db.Column(db.Integer, default=datetime.utcnow().year)
    major = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    enrollments = db.relationship('Enrollment', backref='student', cascade='all, delete-orphan')
    attendance_records = db.relationship('Attendance', backref='student', cascade='all, delete-orphan')
    progress = db.relationship('StudentProgress', backref='student', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Student {self.student_id}>'

# ==================== Course Model ====================

class Course(db.Model):
    __tablename__ = 'courses'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False, index=True)
    description = db.Column(db.Text)
    course_code = db.Column(db.String(20), unique=True, index=True)
    instructor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    credits = db.Column(db.Integer, default=3)
    max_students = db.Column(db.Integer, default=50)
    difficulty_level = db.Column(db.String(20), default='beginner')  # beginner, intermediate, advanced
    prerequisites = db.Column(db.String(500))  # comma-separated course IDs
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    enrollments = db.relationship('Enrollment', backref='course', cascade='all, delete-orphan', foreign_keys='Enrollment.course_id')
    contents = db.relationship('Content', backref='course', cascade='all, delete-orphan')
    attendance_records = db.relationship('Attendance', backref='course', cascade='all, delete-orphan', foreign_keys='Attendance.course_id')
    enrollment_rules = db.relationship('EnrollmentRule', backref='course', cascade='all, delete-orphan', foreign_keys='EnrollmentRule.course_id')
    
    def __repr__(self):
        return f'<Course {self.name}>'

# ==================== Enrollment Model ====================

class Enrollment(db.Model):
    __tablename__ = 'enrollments'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False, index=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False, index=True)
    status = db.Column(db.String(20), default='active')  # active, completed, cancelled, pending
    grade = db.Column(db.String(2))  # A, B, C, D, F
    gpa_points = db.Column(db.Float, default=0.0)
    enrollment_date = db.Column(db.DateTime, default=datetime.utcnow)
    completion_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('student_id', 'course_id', name='unique_enrollment'),)
    
    def __repr__(self):
        return f'<Enrollment Student:{self.student_id} Course:{self.course_id}>'

# ==================== Attendance Model ====================

class Attendance(db.Model):
    __tablename__ = 'attendance'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False, index=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False, index=True)
    date = db.Column(db.Date, default=datetime.utcnow, index=True)
    status = db.Column(db.String(20), nullable=False)  # present, absent, late, excused
    remarks = db.Column(db.Text)
    marked_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('student_id', 'course_id', 'date', name='unique_attendance_record'),)
    
    def __repr__(self):
        return f'<Attendance Student:{self.student_id} {self.date} {self.status}>'

# ==================== Content Model ====================

class Content(db.Model):
    __tablename__ = 'content'
    
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text)
    content_type = db.Column(db.String(20), nullable=False)  # video, pdf, article, assignment, quiz
    file_path = db.Column(db.String(500))
    duration_minutes = db.Column(db.Integer)  # for videos
    content_url = db.Column(db.String(500))
    difficulty_level = db.Column(db.String(20), default='beginner')
    points_value = db.Column(db.Integer, default=0)  # for assignments/quizzes
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    is_published = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    progress_records = db.relationship('StudentProgress', backref='content', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Content {self.title}>'

# ==================== Student Progress Model ====================

class StudentProgress(db.Model):
    __tablename__ = 'student_progress'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False, index=True)
    content_id = db.Column(db.Integer, db.ForeignKey('content.id'), nullable=False, index=True)
    status = db.Column(db.String(20), default='started')  # started, in_progress, completed
    progress_percentage = db.Column(db.Integer, default=0)
    score = db.Column(db.Integer)  # for assignments/quizzes
    time_spent_minutes = db.Column(db.Integer, default=0)
    last_accessed = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('student_id', 'content_id', name='unique_progress'),)
    
    def __repr__(self):
        return f'<StudentProgress Student:{self.student_id} Content:{self.content_id}>'

# ==================== Enrollment Rules Model ====================

class EnrollmentRule(db.Model):
    __tablename__ = 'enrollment_rules'
    
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False, unique=True)
    min_gpa = db.Column(db.Float, default=0.0)
    prerequisite_course_id = db.Column(db.Integer, db.ForeignKey('courses.id'))
    max_enrollments = db.Column(db.Integer, default=50)
    min_attendance_percentage = db.Column(db.Float, default=0.0)
    requires_instructor_approval = db.Column(db.Boolean, default=False)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<EnrollmentRule Course:{self.course_id}>'

# ==================== Recommendation Model ====================

class Recommendation(db.Model):
    __tablename__ = 'recommendations'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False, index=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    score = db.Column(db.Float)  # 0-1 recommendation score
    reason = db.Column(db.String(500))
    status = db.Column(db.String(20), default='pending')  # pending, accepted, rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('student_id', 'course_id', name='unique_recommendation'),)
    
    def __repr__(self):
        return f'<Recommendation Student:{self.student_id} Course:{self.course_id}>'

# ==================== Analytics Model ====================

class Analytics(db.Model):
    __tablename__ = 'analytics'
    
    id = db.Column(db.Integer, primary_key=True)
    metric_type = db.Column(db.String(50), nullable=False)  # enrollment, attendance, progress, etc.
    entity_id = db.Column(db.Integer)  # course_id or student_id
    entity_type = db.Column(db.String(50))  # course or student
    metric_value = db.Column(db.Float)
    metric_data = db.Column(db.JSON)  # for complex data structures
    date = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Analytics {self.metric_type}>'
