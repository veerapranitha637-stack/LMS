"""
Enrollment Rules Engine - Core Logic for Rules-Based Enrollment
This module validates student enrollments against configured rules
"""

from django.db import models
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Tuple


class EnrollmentRule(models.Model):
    """Model to store enrollment rules"""
    RULE_TYPES = [
        ('gpa', 'GPA Requirement'),
        ('prerequisite', 'Prerequisite Course'),
        ('capacity', 'Course Capacity'),
        ('attendance', 'Attendance Requirement'),
        ('credit_hours', 'Credit Hours Limit'),
        ('academic_standing', 'Academic Standing'),
        ('year_level', 'Year/Class Level'),
    ]
    
    rule_name = models.CharField(max_length=255)
    rule_type = models.CharField(max_length=50, choices=RULE_TYPES)
    condition_value = models.JSONField()  # Flexible storage for rule conditions
    priority = models.IntegerField(default=1)  # Higher priority = checked first
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-priority', 'rule_type']
    
    def __str__(self):
        return f"{self.rule_name} ({self.rule_type})"


class EnrollmentRulesEngine:
    """
    Engine for validating student enrollments against all configured rules
    """
    
    def __init__(self):
        self.rules = EnrollmentRule.objects.filter(is_active=True).order_by('-priority')
        self.violations = []
    
    def validate_enrollment(self, student, course) -> Tuple[bool, str]:
        """
        Main method to validate if a student can enroll in a course
        Returns: (is_valid, message)
        """
        self.violations = []
        
        for rule in self.rules:
            is_valid = self.apply_rule(student, course, rule)
            if not is_valid:
                return False, self.get_violation_message(rule)
        
        return True, "Enrollment approved. You are eligible for this course."
    
    def apply_rule(self, student, course, rule) -> bool:
        """Apply a specific rule and return True if passed"""
        
        if rule.rule_type == 'gpa':
            return self.check_gpa_requirement(student, rule)
        
        elif rule.rule_type == 'prerequisite':
            return self.check_prerequisites(student, course)
        
        elif rule.rule_type == 'capacity':
            return self.check_course_capacity(course)
        
        elif rule.rule_type == 'attendance':
            return self.check_attendance_requirement(student, rule)
        
        elif rule.rule_type == 'credit_hours':
            return self.check_credit_hours_limit(student, rule)
        
        elif rule.rule_type == 'academic_standing':
            return self.check_academic_standing(student, rule)
        
        elif rule.rule_type == 'year_level':
            return self.check_year_level(student, course, rule)
        
        return True
    
    def check_gpa_requirement(self, student, rule) -> bool:
        """
        Check if student meets GPA requirement
        
        Example rule condition:
        {
            'min_gpa': 2.5,
            'for_level': '400-level'  # optional: specific course levels
        }
        """
        min_gpa = Decimal(str(rule.condition_value.get('min_gpa', 0)))
        student_gpa = student.gpa
        
        if student_gpa < min_gpa:
            self.violations.append({
                'type': 'gpa',
                'message': f"Your GPA ({student_gpa}) is below required {min_gpa}",
                'rule_id': rule.id
            })
            return False
        
        return True
    
    def check_prerequisites(self, student, course) -> bool:
        """
        Check if student has passed all prerequisite courses
        """
        prerequisites = course.prerequisites.all()
        
        if not prerequisites.exists():
            return True  # No prerequisites
        
        from apps.grades.models import Grade
        
        for prereq in prerequisites:
            # Check if student passed the prerequisite course
            try:
                grade = Grade.objects.get(
                    student=student,
                    course=prereq
                )
                # Passing grade is typically 60 or higher
                if grade.score < 60:
                    self.violations.append({
                        'type': 'prerequisite',
                        'message': f"You did not pass {prereq.name} (required prerequisite)",
                        'rule_id': course.id
                    })
                    return False
            except Grade.DoesNotExist:
                self.violations.append({
                    'type': 'prerequisite',
                    'message': f"You must complete {prereq.name} first",
                    'rule_id': course.id
                })
                return False
        
        return True
    
    def check_course_capacity(self, course) -> bool:
        """
        Check if course still has available seats
        """
        from apps.enrollment.models import Enrollment
        
        enrolled_count = Enrollment.objects.filter(
            course=course,
            status__in=['approved', 'pending']
        ).count()
        
        if enrolled_count >= course.capacity:
            self.violations.append({
                'type': 'capacity',
                'message': f"Course is full ({course.capacity}/{course.capacity} students)",
                'rule_id': course.id
            })
            return False
        
        return True
    
    def check_attendance_requirement(self, student, rule) -> bool:
        """
        Check if student meets minimum attendance requirement
        
        Example rule condition:
        {
            'min_attendance_percent': 80,
            'lookback_days': 30
        }
        """
        min_attendance = rule.condition_value.get('min_attendance_percent', 80)
        lookback_days = rule.condition_value.get('lookback_days', 90)
        
        from apps.attendance.models import Attendance
        from django.utils import timezone
        
        cutoff_date = timezone.now() - timedelta(days=lookback_days)
        
        total_sessions = Attendance.objects.filter(
            student=student,
            date__gte=cutoff_date
        ).count()
        
        if total_sessions == 0:
            return True  # No attendance data yet
        
        present_sessions = Attendance.objects.filter(
            student=student,
            status__in=['present', 'late'],
            date__gte=cutoff_date
        ).count()
        
        attendance_percent = (present_sessions / total_sessions) * 100
        
        if attendance_percent < min_attendance:
            self.violations.append({
                'type': 'attendance',
                'message': f"Your attendance ({attendance_percent:.1f}%) is below required {min_attendance}%",
                'rule_id': rule.id
            })
            return False
        
        return True
    
    def check_credit_hours_limit(self, student, rule) -> bool:
        """
        Check if student would exceed credit hours limit this semester
        
        Example rule condition:
        {
            'max_credits': 18,
            'semester': 'current'
        }
        """
        max_credits = rule.condition_value.get('max_credits', 18)
        
        from apps.enrollment.models import Enrollment
        
        current_credits = Enrollment.objects.filter(
            student=student,
            status='approved'
        ).aggregate(
            total=models.Sum('course__credits')
        )['total'] or 0
        
        if current_credits >= max_credits:
            self.violations.append({
                'type': 'credit_hours',
                'message': f"Adding this course would exceed maximum {max_credits} credit hours",
                'rule_id': rule.id
            })
            return False
        
        return True
    
    def check_academic_standing(self, student, rule) -> bool:
        """
        Check if student is in good academic standing
        
        Example rule condition:
        {
            'required_standing': 'good',  # good, probation, dismissal
            'min_gpa': 2.0
        }
        """
        required_standing = rule.condition_value.get('required_standing', 'good')
        
        student_standing = self.get_academic_standing(student)
        
        if student_standing != required_standing:
            self.violations.append({
                'type': 'academic_standing',
                'message': f"You are on {student_standing}. Good standing required to enroll.",
                'rule_id': rule.id
            })
            return False
        
        return True
    
    def check_year_level(self, student, course, rule) -> bool:
        """
        Check if student is in the correct year level to take course
        
        Example rule condition:
        {
            'allowed_years': ['junior', 'senior'],
            'course_level': '400'
        }
        """
        allowed_years = rule.condition_value.get('allowed_years', [])
        
        if not allowed_years:
            return True  # No year restriction
        
        student_year = self.get_student_year_level(student)
        
        if student_year not in allowed_years:
            self.violations.append({
                'type': 'year_level',
                'message': f"This course is restricted to {', '.join(allowed_years)} students",
                'rule_id': rule.id
            })
            return False
        
        return True
    
    def get_academic_standing(self, student) -> str:
        """Determine student's academic standing"""
        student_gpa = student.gpa
        
        if student_gpa >= 3.0:
            return 'good'
        elif student_gpa >= 2.0:
            return 'probation'
        else:
            return 'dismissal'
    
    def get_student_year_level(self, student) -> str:
        """Determine student's year level based on credits earned"""
        from apps.grades.models import Grade
        
        credits_earned = Grade.objects.filter(
            student=student,
            score__gte=60  # Passed courses
        ).aggregate(
            total=models.Sum('course__credits')
        )['total'] or 0
        
        if credits_earned >= 90:
            return 'senior'
        elif credits_earned >= 60:
            return 'junior'
        elif credits_earned >= 30:
            return 'sophomore'
        else:
            return 'freshman'
    
    def get_violation_message(self, rule) -> str:
        """Get user-friendly violation message"""
        if self.violations:
            return self.violations[-1]['message']
        return f"Failed: {rule.rule_name}"
    
    def get_all_violations(self) -> list:
        """Get all rule violations"""
        return self.violations
    
    def validate_enrollment_batch(self, students, course) -> dict:
        """
        Validate enrollment for multiple students at once
        Useful for batch processing
        """
        results = {
            'approved': [],
            'rejected': []
        }
        
        for student in students:
            is_valid, message = self.validate_enrollment(student, course)
            
            if is_valid:
                results['approved'].append(student)
            else:
                results['rejected'].append({
                    'student': student,
                    'reason': message
                })
        
        return results


# Example rule configurations for database seeding:
EXAMPLE_RULES = [
    {
        'rule_name': '400-Level GPA Requirement',
        'rule_type': 'gpa',
        'condition_value': {'min_gpa': 2.5},
        'priority': 10,
        'description': 'Students must have minimum 2.5 GPA to enroll in 400-level courses'
    },
    {
        'rule_name': 'Course Capacity Limit',
        'rule_type': 'capacity',
        'condition_value': {},
        'priority': 9,
        'description': 'Cannot exceed course capacity'
    },
    {
        'rule_name': 'Attendance Requirement',
        'rule_type': 'attendance',
        'condition_value': {'min_attendance_percent': 80, 'lookback_days': 90},
        'priority': 8,
        'description': 'Must maintain 80% attendance to remain enrolled'
    },
    {
        'rule_name': 'Credit Hours Limit',
        'rule_type': 'credit_hours',
        'condition_value': {'max_credits': 18},
        'priority': 7,
        'description': 'Cannot exceed 18 credit hours per semester'
    },
    {
        'rule_name': 'Academic Standing',
        'rule_type': 'academic_standing',
        'condition_value': {'required_standing': 'good'},
        'priority': 6,
        'description': 'Must be in good academic standing'
    }
]
