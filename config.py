"""
Configuration settings for LMS Application
"""

import os
from datetime import timedelta

# Flask Configuration
DEBUG = True
TESTING = False
SECRET_KEY = os.environ.get('SECRET_KEY', 'lms-secret-key-2026-development')

# Database Configuration
SQLALCHEMY_DATABASE_URI = os.environ.get(
    'DATABASE_URL',
    'sqlite:///lms_database.db'
)
SQLALCHEMY_TRACK_MODIFICATIONS = False
SQLALCHEMY_ECHO = False

# Session Configuration
SESSION_COOKIE_SECURE = False  # Set to True in production
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
PERMANENT_SESSION_LIFETIME = timedelta(days=7)

# Pagination
ITEMS_PER_PAGE = 20

# File Upload
MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB max file size
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
ALLOWED_EXTENSIONS = {'pdf', 'mp4', 'avi', 'docx', 'txt', 'ppt', 'pptx', 'xlsx', 'csv', 'jpg', 'png', 'gif'}

# AI Engine Configuration
AI_RECOMMENDATION_LIMIT = 10
AI_SIMILARITY_THRESHOLD = 0.6

# Attendance Configuration
ATTENDANCE_THRESHOLD_WARNING = 75.0  # Percentage
ATTENDANCE_THRESHOLD_CRITICAL = 60.0  # Percentage

# Enrollment Rules
DEFAULT_MAX_ENROLLMENTS = 50
DEFAULT_MIN_GPA = 0.0
DEFAULT_MIN_ATTENDANCE = 0.0

# Email Configuration (if needed)
MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', True)
MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')

# Logging
LOG_LEVEL = 'INFO'
LOG_FILE = 'lms.log'

# Security
PASSWORD_MIN_LENGTH = 8
SESSION_TIMEOUT = 3600  # 1 hour in seconds
