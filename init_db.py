"""
Database initialization script
Creates tables and seeds initial data
"""

from app import app, db
from models import User, Student, Course, Enrollment, Content, EnrollmentRule
from datetime import datetime

def init_database():
    """Initialize database with tables and sample data"""
    
    with app.app_context():
        # Create all tables
        print("Creating database tables...")
        db.create_all()
        print("✓ Database tables created!")
        
        # Create admin user
        admin = User(
            username='admin',
            email='admin@lms.com',
            role='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        
        # Create instructor users
        instructor1 = User(
            username='prof_john',
            email='john@lms.com',
            role='instructor'
        )
        instructor1.set_password('john123')
        db.session.add(instructor1)
        
        instructor2 = User(
            username='prof_jane',
            email='jane@lms.com',
            role='instructor'
        )
        instructor2.set_password('jane123')
        db.session.add(instructor2)
        
        db.session.commit()
        print("✓ Users created!")
        
        # Create student users
        students_data = [
            ('alice_smith', 'alice@lms.com'),
            ('bob_jones', 'bob@lms.com'),
            ('carol_white', 'carol@lms.com'),
            ('david_brown', 'david@lms.com'),
            ('emma_davis', 'emma@lms.com'),
        ]
        
        students = []
        for username, email in students_data:
            student_user = User(
                username=username,
                email=email,
                role='student'
            )
            student_user.set_password('student123')
            db.session.add(student_user)
        
        db.session.commit()
        
        # Create student profiles
        for username, email in students_data:
            student_user = User.query.filter_by(username=username).first()
            if student_user:
                student = Student(
                    user_id=student_user.id,
                    student_id=f"STU{student_user.id:04d}",
                    gpa=3.5,
                    enrollment_year=2024,
                    major='Computer Science'
                )
                db.session.add(student)
                students.append(student)
        
        db.session.commit()
        print("✓ Student profiles created!")
        
        # Get instructors for course creation
        instructor1 = User.query.filter_by(username='prof_john').first()
        instructor2 = User.query.filter_by(username='prof_jane').first()
        
        # Create courses
        courses_data = [
            ('Introduction to Python', 'Learn Python basics', instructor1, 'beginner', None),
            ('Advanced Python', 'Master Python advanced concepts', instructor1, 'advanced', '1'),
            ('Web Development with Flask', 'Build web apps with Flask', instructor2, 'intermediate', None),
            ('Database Design', 'SQL and database concepts', instructor2, 'intermediate', None),
            ('Machine Learning Basics', 'Introduction to ML', instructor1, 'intermediate', None),
        ]
        
        courses = []
        for i, (name, desc, instructor, level, prereq) in enumerate(courses_data, 1):
            course = Course(
                name=name,
                description=desc,
                course_code=f'CS10{i}',
                instructor_id=instructor.id,
                credits=3,
                difficulty_level=level,
                prerequisites=prereq
            )
            db.session.add(course)
            courses.append(course)
        
        db.session.commit()
        print("✓ Courses created!")
        
        # Refresh courses list
        courses = Course.query.all()
        students = Student.query.all()
        
        # Create enrollments
        for student in students:
            for course in courses[:3]:
                enrollment = Enrollment(
                    student_id=student.id,
                    course_id=course.id,
                    status='active'
                )
                db.session.add(enrollment)
        
        db.session.commit()
        print("✓ Enrollments created!")
        
        # Create enrollment rules
        for course in courses:
            rule = EnrollmentRule(
                course_id=course.id,
                min_gpa=2.0,
                max_enrollments=50,
                min_attendance_percentage=75.0
            )
            db.session.add(rule)
        
        db.session.commit()
        print("✓ Enrollment rules created!")
        
        # Create sample content
        for course in courses:
            for i in range(3):
                content = Content(
                    course_id=course.id,
                    title=f'{course.name} - Module {i+1}',
                    content_type='video' if i == 0 else ('pdf' if i == 1 else 'article'),
                    description=f'Content for {course.name}',
                    uploaded_by=course.instructor_id,
                    difficulty_level='beginner',
                    points_value=10,
                    is_published=True
                )
                db.session.add(content)
        
        db.session.commit()
        print("✓ Course content created!")
        
        print("\n" + "="*50)
        print("✓ Database initialization complete!")
        print("="*50)
        print("\nDefault Credentials:")
        print("  Admin:      admin / admin123")
        print("  Instructor: prof_john / john123")
        print("  Student:    alice_smith / student123")
        print("="*50)

if __name__ == '__main__':
    init_database()
