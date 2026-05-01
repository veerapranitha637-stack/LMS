"""
Enrollment Rules Engine
Manages and enforces enrollment eligibility rules based on student profile and course requirements
"""

from models import Enrollment, EnrollmentRule, Course, Student
from datetime import datetime

class EnrollmentRulesEngine:
    """
    Handles all enrollment eligibility checks based on predefined rules
    """
    
    def __init__(self, db):
        self.db = db
    
    def check_eligibility(self, student, course_id):
        """
        Comprehensive eligibility check for student enrollment in a course
        Returns: boolean - True if student is eligible, False otherwise
        """
        # Get the enrollment rule for this course
        rule = EnrollmentRule.query.filter_by(course_id=course_id).first()
        
        if not rule:
            # No rules defined, allow enrollment
            return True
        
        # Check if course is already full
        if not self._check_capacity(course_id, rule.max_enrollments):
            return False
        
        # Check GPA requirement
        if not self._check_gpa_requirement(student, rule.min_gpa):
            return False
        
        # Check prerequisite courses
        if rule.prerequisite_course_id:
            if not self._check_prerequisite(student, rule.prerequisite_course_id):
                return False
        
        # Check attendance requirement for current courses
        if not self._check_attendance_requirement(student, rule.min_attendance_percentage):
            return False
        
        return True
    
    def _check_capacity(self, course_id, max_enrollments):
        """
        Check if course has available spots
        """
        active_enrollments = Enrollment.query.filter(
            Enrollment.course_id == course_id,
            Enrollment.status == 'active'
        ).count()
        
        return active_enrollments < max_enrollments
    
    def _check_gpa_requirement(self, student, min_gpa):
        """
        Check if student meets minimum GPA requirement
        """
        return student.gpa >= min_gpa
    
    def _check_prerequisite(self, student, prerequisite_course_id):
        """
        Check if student has completed prerequisite course
        """
        completed_enrollment = Enrollment.query.filter(
            Enrollment.student_id == student.id,
            Enrollment.course_id == prerequisite_course_id,
            Enrollment.status == 'completed'
        ).first()
        
        return completed_enrollment is not None
    
    def _check_attendance_requirement(self, student, min_attendance_percentage):
        """
        Check if student meets minimum attendance requirement in current courses
        """
        if min_attendance_percentage == 0:
            return True
        
        # Get current active enrollments
        active_enrollments = Enrollment.query.filter(
            Enrollment.student_id == student.id,
            Enrollment.status == 'active'
        ).all()
        
        if not active_enrollments:
            # No active courses, cannot check attendance
            return True
        
        # Check attendance for each course
        from attendance import AttendanceTracker
        tracker = AttendanceTracker(self.db)
        
        for enrollment in active_enrollments:
            attendance_percentage = tracker.get_attendance_percentage(
                student.id, 
                enrollment.course_id
            )
            
            if attendance_percentage < min_attendance_percentage:
                return False
        
        return True
    
    def apply_rule(self, course_id, min_gpa=0, prerequisite_course_id=None, 
                   max_enrollments=50, min_attendance_percentage=0,
                   requires_approval=False):
        """
        Apply enrollment rules to a course
        """
        rule = EnrollmentRule.query.filter_by(course_id=course_id).first()
        
        if not rule:
            rule = EnrollmentRule(course_id=course_id)
        
        rule.min_gpa = min_gpa
        rule.prerequisite_course_id = prerequisite_course_id
        rule.max_enrollments = max_enrollments
        rule.min_attendance_percentage = min_attendance_percentage
        rule.requires_instructor_approval = requires_approval
        
        self.db.session.add(rule)
        self.db.session.commit()
        
        return rule
    
    def get_rule(self, course_id):
        """
        Get enrollment rule for a specific course
        """
        return EnrollmentRule.query.filter_by(course_id=course_id).first()
    
    def get_ineligible_students(self, course_id):
        """
        Get list of students who are ineligible for a course
        """
        rule = EnrollmentRule.query.filter_by(course_id=course_id).first()
        
        if not rule:
            return []
        
        all_students = Student.query.all()
        ineligible = []
        
        for student in all_students:
            if not self.check_eligibility(student, course_id):
                ineligible.append({
                    'student_id': student.id,
                    'student_name': student.user.username,
                    'gpa': student.gpa,
                    'reason': self._get_ineligibility_reason(student, rule, course_id)
                })
        
        return ineligible
    
    def _get_ineligibility_reason(self, student, rule, course_id):
        """
        Determine why a student is ineligible
        """
        if not self._check_gpa_requirement(student, rule.min_gpa):
            return f"GPA below requirement ({student.gpa} < {rule.min_gpa})"
        
        if rule.prerequisite_course_id:
            if not self._check_prerequisite(student, rule.prerequisite_course_id):
                return "Prerequisite course not completed"
        
        if not self._check_capacity(course_id, rule.max_enrollments):
            return "Course is full"
        
        if not self._check_attendance_requirement(student, rule.min_attendance_percentage):
            return f"Attendance below requirement ({rule.min_attendance_percentage}%)"
        
        return "Unknown reason"
