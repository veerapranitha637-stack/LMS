"""
AI/ML Recommendation Engine
Generates personalized course recommendations using machine learning
"""

import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler
from typing import List, Dict, Tuple
import pickle
import os


class RecommendationEngine:
    """
    Generates personalized course recommendations for students using:
    - Collaborative Filtering
    - Content-Based Filtering
    - Hybrid approach
    """
    
    def __init__(self, model_path='ml_models/'):
        self.model_path = model_path
        self.student_embeddings = None
        self.course_embeddings = None
        self.similarity_matrix = None
    
    def generate_recommendations(self, student, num_recommendations=5) -> List[Dict]:
        """
        Generate course recommendations for a student
        
        Args:
            student: User object (student)
            num_recommendations: Number of courses to recommend
        
        Returns:
            List of recommended courses with scores
        """
        # Step 1: Get student's profile
        student_profile = self.build_student_profile(student)
        
        # Step 2: Get available courses
        available_courses = self.get_available_courses(student)
        
        # Step 3: Score courses
        scores = []
        for course in available_courses:
            score = self.calculate_recommendation_score(student_profile, course)
            scores.append({
                'course': course,
                'score': score,
                'reason': self.get_recommendation_reason(student, course)
            })
        
        # Step 4: Sort and return top N
        scores.sort(key=lambda x: x['score'], reverse=True)
        return scores[:num_recommendations]
    
    def build_student_profile(self, student) -> Dict:
        """Build a comprehensive profile of the student"""
        from django.db.models import Avg, Count
        
        profile = {
            'student_id': student.id,
            'gpa': float(student.gpa),
            'department': student.department,
            'year_level': self.get_student_year_level(student),
            'completed_courses': self.get_completed_courses(student),
            'avg_grade': self.get_average_grade(student),
            'learning_style': self.analyze_learning_style(student),
            'interests': self.extract_student_interests(student),
            'performance_trend': self.calculate_performance_trend(student),
        }
        return profile
    
    def get_available_courses(self, student) -> List:
        """Get courses student hasn't taken yet"""
        from apps.courses.models import Course
        from apps.enrollment.models import Enrollment
        
        # Get already enrolled/completed courses
        completed = Enrollment.objects.filter(
            student=student
        ).values_list('course_id', flat=True)
        
        # Get all other courses
        available = Course.objects.exclude(id__in=completed)
        return available
    
    def calculate_recommendation_score(self, student_profile: Dict, course) -> float:
        """Calculate recommendation score for a course (0-100)"""
        score = 0
        weights = {
            'gpa_match': 0.2,
            'interest_match': 0.25,
            'skill_gap': 0.2,
            'difficulty_fit': 0.15,
            'popularity': 0.1,
            'career_alignment': 0.1,
        }
        
        # Component 1: GPA Alignment (20%)
        gpa_score = self.score_gpa_alignment(student_profile['gpa'], course)
        score += gpa_score * weights['gpa_match']
        
        # Component 2: Interest Match (25%)
        interest_score = self.score_interest_match(student_profile['interests'], course)
        score += interest_score * weights['interest_match']
        
        # Component 3: Skill Gap Filling (20%)
        skill_score = self.score_skill_gap(student_profile['completed_courses'], course)
        score += skill_score * weights['skill_gap']
        
        # Component 4: Difficulty Fit (15%)
        difficulty_score = self.score_difficulty_fit(
            student_profile['avg_grade'],
            course.difficulty_level
        )
        score += difficulty_score * weights['difficulty_fit']
        
        # Component 5: Course Popularity (10%)
        popularity_score = self.score_popularity(course)
        score += popularity_score * weights['popularity']
        
        # Component 6: Career Alignment (10%)
        career_score = self.score_career_alignment(student_profile, course)
        score += career_score * weights['career_alignment']
        
        return min(100, max(0, score))
    
    def score_gpa_alignment(self, student_gpa: float, course) -> float:
        """Score based on GPA requirement match (0-100)"""
        required_gpa = getattr(course, 'min_gpa_required', 2.0)
        
        # Perfect match: student GPA slightly above requirement
        if student_gpa >= required_gpa and student_gpa < (required_gpa + 0.5):
            return 100
        # Student has much higher GPA (can handle harder courses)
        elif student_gpa >= (required_gpa + 0.5):
            return 85
        # Student just meets requirement (risky but possible)
        elif student_gpa >= required_gpa:
            return 70
        # Student doesn't meet requirement
        else:
            return 20
    
    def score_interest_match(self, student_interests: List[str], course) -> float:
        """Score based on course content matching student interests (0-100)"""
        if not student_interests:
            return 50  # Neutral if no interest data
        
        course_keywords = getattr(course, 'keywords', '').lower().split()
        
        matches = len(set(student_interests) & set(course_keywords))
        
        return (matches / len(student_interests)) * 100 if student_interests else 50
    
    def score_skill_gap(self, completed_courses: List, course) -> float:
        """Score based on skill progression (0-100)"""
        # Prefer courses that build on completed courses
        prerequisites = course.prerequisites.all()
        
        completed_ids = [c.id for c in completed_courses]
        prereq_coverage = sum(1 for p in prerequisites if p.id in completed_ids)
        
        if not prerequisites.exists():
            return 60  # No prerequisites
        
        return (prereq_coverage / prerequisites.count()) * 100
    
    def score_difficulty_fit(self, avg_grade: float, course_difficulty: str) -> float:
        """Score based on course difficulty level (0-100)"""
        difficulty_levels = {
            'beginner': 1,
            'intermediate': 2,
            'advanced': 3,
            'expert': 4,
        }
        
        course_level = difficulty_levels.get(course_difficulty.lower(), 2)
        
        # Map average grade to expected course level
        if avg_grade >= 85:
            expected_level = 3.5
        elif avg_grade >= 75:
            expected_level = 2.5
        elif avg_grade >= 65:
            expected_level = 1.5
        else:
            expected_level = 1
        
        # Score how well difficulty matches student ability
        diff = abs(course_level - expected_level)
        return max(0, 100 - (diff * 25))
    
    def score_popularity(self, course) -> float:
        """Score based on course popularity (0-100)"""
        from apps.enrollment.models import Enrollment
        
        enrollment_count = Enrollment.objects.filter(
            course=course,
            status='approved'
        ).count()
        
        # Normalize: assume 100+ students = very popular
        popularity = min(100, (enrollment_count / 100) * 100)
        return popularity
    
    def score_career_alignment(self, student_profile: Dict, course) -> float:
        """Score based on career goals (0-100)"""
        # This could be expanded with career path data
        # For now, use department alignment
        course_department = getattr(course, 'department', '')
        student_department = student_profile.get('department', '')
        
        if course_department and student_department:
            if course_department == student_department:
                return 90
            # Related departments get partial credit
            elif self.are_related_departments(course_department, student_department):
                return 60
        
        return 40  # Default for unrelated courses
    
    def are_related_departments(self, dept1: str, dept2: str) -> bool:
        """Check if two departments are related"""
        related_depts = {
            'computer_science': ['information_systems', 'engineering'],
            'engineering': ['computer_science', 'physics'],
            'business': ['economics', 'accounting'],
        }
        
        dept1_lower = dept1.lower()
        return dept2.lower() in related_depts.get(dept1_lower, [])
    
    def get_recommendation_reason(self, student, course) -> str:
        """Generate human-readable reason for recommendation"""
        completed = self.get_completed_courses(student)
        has_prereq = any(p in completed for p in course.prerequisites.all())
        
        if has_prereq:
            return f"Natural progression from your completed courses"
        elif course.difficulty_level == 'beginner':
            return "Great starting course for this subject"
        else:
            return "Recommended based on your interests and performance"
    
    def get_completed_courses(self, student) -> List:
        """Get list of completed courses for student"""
        from apps.grades.models import Grade
        
        grades = Grade.objects.filter(
            student=student,
            score__gte=60  # Passing grade
        ).select_related('course')
        
        return [g.course for g in grades]
    
    def get_average_grade(self, student) -> float:
        """Calculate student's average grade"""
        from apps.grades.models import Grade
        from django.db.models import Avg
        
        avg = Grade.objects.filter(student=student).aggregate(Avg('score'))
        return avg['score__avg'] or 0
    
    def get_student_year_level(self, student) -> str:
        """Determine student year level"""
        completed = self.get_completed_courses(student)
        total_credits = sum(c.credits for c in completed)
        
        if total_credits >= 90:
            return 'senior'
        elif total_credits >= 60:
            return 'junior'
        elif total_credits >= 30:
            return 'sophomore'
        else:
            return 'freshman'
    
    def analyze_learning_style(self, student) -> Dict:
        """Analyze student's learning style preferences"""
        # Could integrate with learning style assessments
        return {
            'prefers_video': True,
            'prefers_interactive': True,
            'prefers_reading': False,
        }
    
    def extract_student_interests(self, student) -> List[str]:
        """Extract student interests from previous courses"""
        completed = self.get_completed_courses(student)
        
        interests = set()
        for course in completed:
            keywords = getattr(course, 'keywords', '').split(',')
            interests.update(keywords)
        
        return list(interests)[:5]  # Top 5 interests
    
    def calculate_performance_trend(self, student) -> str:
        """Calculate if student performance is improving"""
        from apps.grades.models import Grade
        
        grades = Grade.objects.filter(student=student).order_by('created_at')
        
        if grades.count() < 3:
            return 'insufficient_data'
        
        recent = list(grades.values_list('score', flat=True))[-3:]
        older = list(grades.values_list('score', flat=True))[-6:-3]
        
        recent_avg = sum(recent) / len(recent)
        older_avg = sum(older) / len(older)
        
        if recent_avg > older_avg:
            return 'improving'
        elif recent_avg < older_avg:
            return 'declining'
        else:
            return 'stable'


class AtRiskPredictionModel:
    """
    Predicts students at risk of dropping out or failing
    """
    
    def predict_at_risk_students(self, threshold=0.6) -> List[Dict]:
        """
        Predict students at risk of dropping out
        
        Args:
            threshold: Risk score threshold (0-1)
        
        Returns:
            List of at-risk students with risk scores
        """
        from django.contrib.auth import get_user_model
        
        User = get_user_model()
        students = User.objects.filter(role='student')
        
        at_risk_students = []
        
        for student in students:
            risk_score = self.calculate_risk_score(student)
            
            if risk_score >= threshold:
                at_risk_students.append({
                    'student': student,
                    'risk_score': risk_score,
                    'risk_factors': self.identify_risk_factors(student),
                    'interventions': self.suggest_interventions(student, risk_score)
                })
        
        return sorted(at_risk_students, key=lambda x: x['risk_score'], reverse=True)
    
    def calculate_risk_score(self, student) -> float:
        """Calculate overall risk score (0-1)"""
        factors = {
            'attendance': self.attendance_risk(student),
            'grades': self.grade_risk(student),
            'engagement': self.engagement_risk(student),
            'financial': self.financial_risk(student),
        }
        
        weights = {
            'attendance': 0.3,
            'grades': 0.4,
            'engagement': 0.2,
            'financial': 0.1,
        }
        
        risk_score = sum(factors[k] * weights[k] for k in factors)
        return min(1.0, max(0.0, risk_score))
    
    def attendance_risk(self, student) -> float:
        """Calculate attendance-based risk (0-1)"""
        from apps.attendance.models import Attendance
        from django.utils import timezone
        from datetime import timedelta
        
        # Check last 30 days
        cutoff = timezone.now() - timedelta(days=30)
        
        sessions = Attendance.objects.filter(
            student=student,
            date__gte=cutoff
        )
        
        if sessions.count() == 0:
            return 0.5  # Unknown
        
        present = sessions.filter(status__in=['present', 'late']).count()
        attendance_pct = present / sessions.count()
        
        # Convert to risk: low attendance = high risk
        return max(0, 1 - attendance_pct)
    
    def grade_risk(self, student) -> float:
        """Calculate grade-based risk (0-1)"""
        from apps.grades.models import Grade
        from django.db.models import Avg
        
        avg_grade = Grade.objects.filter(
            student=student
        ).aggregate(Avg('score'))['score__avg'] or 100
        
        # Convert to risk: low grades = high risk
        return max(0, (100 - avg_grade) / 100)
    
    def engagement_risk(self, student) -> float:
        """Calculate engagement-based risk (0-1)"""
        from apps.content.models import LearningActivity
        from django.utils import timezone
        from datetime import timedelta
        
        # Check activity in last 7 days
        cutoff = timezone.now() - timedelta(days=7)
        
        activity = LearningActivity.objects.filter(
            student=student,
            timestamp__gte=cutoff
        ).count()
        
        # No activity in a week = high risk
        if activity == 0:
            return 0.8
        elif activity < 5:
            return 0.5
        else:
            return 0.1
    
    def financial_risk(self, student) -> float:
        """Calculate financial-based risk (0-1)"""
        # Could integrate with financial aid system
        return 0.0  # Placeholder
    
    def identify_risk_factors(self, student) -> List[str]:
        """Identify specific risk factors"""
        factors = []
        
        if self.attendance_risk(student) > 0.6:
            factors.append("Low attendance")
        
        if self.grade_risk(student) > 0.6:
            factors.append("Low grades")
        
        if self.engagement_risk(student) > 0.6:
            factors.append("Low engagement")
        
        return factors
    
    def suggest_interventions(self, student, risk_score: float) -> List[str]:
        """Suggest interventions based on risk"""
        interventions = []
        
        if risk_score > 0.8:
            interventions.append("Contact student advisor immediately")
            interventions.append("Refer to tutoring services")
        elif risk_score > 0.6:
            interventions.append("Send reminder about resources")
            interventions.append("Suggest study group participation")
        
        if "Low attendance" in self.identify_risk_factors(student):
            interventions.append("Meet with instructor about attendance")
        
        return interventions
