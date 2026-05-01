"""
LMS Automation - Main Flask Application
Manages learning content, attendance, enrollment rules, and AI recommendations
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from datetime import datetime, timedelta
import os
from functools import wraps

# Initialize Flask app
app = Flask(__name__)

# Configuration
app.config['SECRET_KEY'] = 'lms-secret-key-2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///lms_database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['DEBUG'] = True

# Initialize database
from models import db
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Import models after db initialization
from models import User, Course, Student, Enrollment, Attendance, Content, EnrollmentRule, StudentProgress
from enrollment_rules import EnrollmentRulesEngine
from attendance import AttendanceTracker
from ai_engine import AIRecommendationEngine
from content_manager import ContentManager

# Initialize engines
enrollment_engine = EnrollmentRulesEngine(db)
attendance_tracker = AttendanceTracker(db)
ai_engine = AIRecommendationEngine(db)
content_manager = ContentManager(db)

# ==================== Authentication Routes ====================

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role', 'student')
        
        if not username or not email or not password:
            return render_template('register.html', error='All fields are required')
        
        if User.query.filter_by(username=username).first():
            return render_template('register.html', error='Username already exists')
        
        if User.query.filter_by(email=email).first():
            return render_template('register.html', error='Email already registered')
        
        user = User(username=username, email=email, role=role)
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        return render_template('register.html', success='Registration successful! Please login.')
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            return render_template('login.html', error='Username and password required')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('dashboard'))
        
        return render_template('login.html', error='Invalid username or password')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# ==================== Dashboard Routes ====================

@app.route('/')
@app.route('/dashboard')
@login_required
def dashboard():
    user = current_user
    
    if user.role == 'admin':
        total_students = Student.query.count()
        total_courses = Course.query.count()
        total_enrollments = Enrollment.query.count()
        recent_activity = Attendance.query.order_by(Attendance.date.desc()).limit(10).all()
        
        return render_template('admin_dashboard.html', 
                             total_students=total_students,
                             total_courses=total_courses,
                             total_enrollments=total_enrollments,
                             recent_activity=recent_activity)
    
    elif user.role == 'instructor':
        courses = Course.query.filter_by(instructor_id=user.id).all()
        return render_template('instructor_dashboard.html', courses=courses)
    
    else:  # student
        student = Student.query.filter_by(user_id=user.id).first()
        enrollments = Enrollment.query.filter_by(student_id=student.id).all()
        recommendations = ai_engine.get_recommendations(student.id, limit=5)
        
        return render_template('student_dashboard.html', 
                             enrollments=enrollments,
                             recommendations=recommendations)

# ==================== Course Management Routes ====================

@app.route('/courses')
@login_required
def list_courses():
    courses = Course.query.all()
    return render_template('courses.html', courses=courses)

@app.route('/course/<int:course_id>')
@login_required
def view_course(course_id):
    course = Course.query.get_or_404(course_id)
    contents = Content.query.filter_by(course_id=course_id).all()
    students = db.session.query(Student).join(Enrollment).filter(
        Enrollment.course_id == course_id
    ).all()
    
    return render_template('course_detail.html', 
                         course=course, 
                         contents=contents,
                         students=students)

@app.route('/course/create', methods=['GET', 'POST'])
@login_required
def create_course():
    if current_user.role != 'admin' and current_user.role != 'instructor':
        return jsonify({'error': 'Unauthorized'}), 403
    
    if request.method == 'POST':
        course = Course(
            name=request.form.get('name'),
            description=request.form.get('description'),
            instructor_id=current_user.id,
            max_students=int(request.form.get('max_students', 50)),
            difficulty_level=request.form.get('difficulty_level', 'beginner')
        )
        
        db.session.add(course)
        db.session.commit()
        
        return redirect(url_for('view_course', course_id=course.id))
    
    return render_template('create_course.html')

# ==================== Student Management Routes ====================

@app.route('/students')
@login_required
def list_students():
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    students = Student.query.all()
    return render_template('students.html', students=students)

@app.route('/student/<int:student_id>')
@login_required
def view_student(student_id):
    student = Student.query.get_or_404(student_id)
    enrollments = Enrollment.query.filter_by(student_id=student_id).all()
    attendance_records = Attendance.query.filter_by(student_id=student_id).all()
    progress = StudentProgress.query.filter_by(student_id=student_id).all()
    
    return render_template('student_detail.html',
                         student=student,
                         enrollments=enrollments,
                         attendance_records=attendance_records,
                         progress=progress)

# ==================== Enrollment Routes ====================

@app.route('/api/enrollment/request', methods=['POST'])
@login_required
def request_enrollment():
    data = request.get_json()
    course_id = data.get('course_id')
    student_user_id = current_user.id
    
    student = Student.query.filter_by(user_id=student_user_id).first()
    if not student:
        return jsonify({'error': 'Student profile not found'}), 404
    
    # Check if already enrolled
    existing = Enrollment.query.filter_by(
        student_id=student.id, 
        course_id=course_id
    ).first()
    
    if existing:
        return jsonify({'error': 'Already enrolled in this course'}), 400
    
    # Check enrollment rules
    is_eligible = enrollment_engine.check_eligibility(student, course_id)
    
    if not is_eligible:
        return jsonify({'error': 'Student does not meet enrollment requirements'}), 403
    
    enrollment = Enrollment(
        student_id=student.id,
        course_id=course_id,
        status='active'
    )
    
    db.session.add(enrollment)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Enrollment successful'}), 201

@app.route('/api/enrollment/cancel', methods=['POST'])
@login_required
def cancel_enrollment():
    data = request.get_json()
    enrollment_id = data.get('enrollment_id')
    
    enrollment = Enrollment.query.get_or_404(enrollment_id)
    
    # Verify ownership
    if current_user.id != enrollment.student.user_id and current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    enrollment.status = 'cancelled'
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Enrollment cancelled'}), 200

# ==================== Attendance Routes ====================

@app.route('/api/attendance/mark', methods=['POST'])
@login_required
def mark_attendance():
    if current_user.role not in ['instructor', 'admin']:
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.get_json()
    student_id = data.get('student_id')
    course_id = data.get('course_id')
    status = data.get('status', 'present')  # present, absent, late
    
    result = attendance_tracker.mark_attendance(student_id, course_id, status)
    
    if result:
        return jsonify({'success': True, 'message': 'Attendance marked'}), 201
    return jsonify({'error': 'Failed to mark attendance'}), 400

@app.route('/api/attendance/report/<int:student_id>')
@login_required
def get_attendance_report(student_id):
    records = Attendance.query.filter_by(student_id=student_id).all()
    
    total = len(records)
    present = len([r for r in records if r.status == 'present'])
    absent = len([r for r in records if r.status == 'absent'])
    late = len([r for r in records if r.status == 'late'])
    
    percentage = (present / total * 100) if total > 0 else 0
    
    return jsonify({
        'total': total,
        'present': present,
        'absent': absent,
        'late': late,
        'attendance_percentage': round(percentage, 2)
    })

@app.route('/attendance')
@login_required
def attendance_management():
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    courses = Course.query.all()
    return render_template('attendance.html', courses=courses)

# ==================== Content Management Routes ====================

@app.route('/api/content/upload', methods=['POST'])
@login_required
def upload_content():
    if current_user.role not in ['instructor', 'admin']:
        return jsonify({'error': 'Unauthorized'}), 403
    
    course_id = request.form.get('course_id')
    title = request.form.get('title')
    content_type = request.form.get('type')  # video, pdf, article, assignment
    description = request.form.get('description')
    
    content = Content(
        course_id=course_id,
        title=title,
        content_type=content_type,
        description=description,
        uploaded_by=current_user.id
    )
    
    db.session.add(content)
    db.session.commit()
    
    return jsonify({'success': True, 'content_id': content.id}), 201

@app.route('/api/content/<int:content_id>/track')
@login_required
def track_content_progress(content_id):
    student = Student.query.filter_by(user_id=current_user.id).first()
    
    progress = StudentProgress(
        student_id=student.id,
        content_id=content_id,
        status='completed'
    )
    
    db.session.add(progress)
    db.session.commit()
    
    return jsonify({'success': True}), 200

# ==================== AI Recommendations Routes ====================

@app.route('/api/recommendations/<int:student_id>')
@login_required
def get_recommendations(student_id):
    # Verify user can access this data
    if current_user.id != student_id and current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    recommendations = ai_engine.get_recommendations(student_id, limit=10)
    
    return jsonify({
        'recommendations': [
            {
                'course_id': rec['course_id'],
                'course_name': rec['course_name'],
                'reason': rec['reason'],
                'score': rec['score']
            }
            for rec in recommendations
        ]
    })

# ==================== Enrollment Rules Routes ====================

@app.route('/api/rules/check', methods=['POST'])
@login_required
def check_enrollment_rules():
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.get_json()
    student_id = data.get('student_id')
    course_id = data.get('course_id')
    
    student = Student.query.get_or_404(student_id)
    is_eligible = enrollment_engine.check_eligibility(student, course_id)
    
    return jsonify({
        'eligible': is_eligible,
        'student_id': student_id,
        'course_id': course_id
    })

@app.route('/api/rules/create', methods=['POST'])
@login_required
def create_enrollment_rule():
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.get_json()
    
    rule = EnrollmentRule(
        course_id=data.get('course_id'),
        min_gpa=float(data.get('min_gpa', 0)),
        prerequisite_course_id=data.get('prerequisite_course_id'),
        max_enrollments=int(data.get('max_enrollments', 50)),
        min_attendance_percentage=float(data.get('min_attendance_percentage', 0))
    )
    
    db.session.add(rule)
    db.session.commit()
    
    return jsonify({'success': True, 'rule_id': rule.id}), 201

# ==================== Analytics Routes ====================

@app.route('/api/analytics/overview')
@login_required
def get_analytics():
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    total_students = Student.query.count()
    total_courses = Course.query.count()
    total_enrollments = Enrollment.query.count()
    active_enrollments = Enrollment.query.filter_by(status='active').count()
    
    # Attendance stats
    today = datetime.now().date()
    today_attendance = Attendance.query.filter(
        Attendance.date >= today
    ).count()
    
    return jsonify({
        'total_students': total_students,
        'total_courses': total_courses,
        'total_enrollments': total_enrollments,
        'active_enrollments': active_enrollments,
        'today_attendance_records': today_attendance
    })

# ==================== Error Handlers ====================

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(error):
    return render_template('500.html'), 500

# ==================== Context Processors ====================

@app.context_processor
def inject_user():
    return {'current_user': current_user}

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("✓ Database initialized successfully!")
        print("✓ Starting LMS Application...")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
