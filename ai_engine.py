"""
AI-Powered Content Recommendations Engine
Generates personalized course recommendations based on student performance, preferences, and learning patterns
"""

from models import (
    Recommendation, Course, Student, Enrollment, StudentProgress, 
    Content, Attendance
)
from datetime import datetime, timedelta
import numpy as np
from collections import defaultdict

class AIRecommendationEngine:
    """
    ML-based recommendation system for personalized course suggestions
    Uses collaborative filtering and content-based recommendations
    """
    
    def __init__(self, db):
        self.db = db
    
    def get_recommendations(self, student_id, limit=5):
        """
        Get personalized course recommendations for a student
        """
        student = Student.query.get(student_id)
        if not student:
            return []
        
        # Get all courses student is not enrolled in
        enrolled_course_ids = [e.course_id for e in student.enrollments]
        available_courses = Course.query.filter(
            ~Course.id.in_(enrolled_course_ids),
            Course.is_active == True
        ).all()
        
        recommendations = []
        
        for course in available_courses:
            # Calculate recommendation score
            score = self._calculate_recommendation_score(student, course)
            reason = self._get_recommendation_reason(student, course, score)
            
            recommendations.append({
                'course_id': course.id,
                'course_name': course.name,
                'score': score,
                'reason': reason,
                'difficulty_level': course.difficulty_level,
                'instructor': course.instructor.username
            })
        
        # Sort by score and return top N
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        
        # Save recommendations to database
        for rec in recommendations[:limit]:
            self._save_recommendation(student_id, rec['course_id'], rec['score'], rec['reason'])
        
        return recommendations[:limit]
    
    def _calculate_recommendation_score(self, student, course):
        """
        Calculate recommendation score using multiple factors
        Factors:
        1. Learning pattern matching (difficulty level)
        2. GPA alignment
        3. Collaborative filtering (similar students)
        4. Content overlap with completed courses
        5. Career relevance
        """
        score = 0.0
        
        # 1. Learning pattern matching (0-0.3)
        pattern_score = self._calculate_pattern_match(student, course)
        score += pattern_score * 0.3
        
        # 2. GPA alignment (0-0.2)
        gpa_score = self._calculate_gpa_alignment(student, course)
        score += gpa_score * 0.2
        
        # 3. Collaborative filtering (0-0.3)
        collab_score = self._calculate_collaborative_score(student, course)
        score += collab_score * 0.3
        
        # 4. Content overlap (0-0.1)
        content_score = self._calculate_content_overlap(student, course)
        score += content_score * 0.1
        
        # 5. Prerequisite alignment (0-0.1)
        prereq_score = self._calculate_prerequisite_alignment(student, course)
        score += prereq_score * 0.1
        
        return min(1.0, score)  # Normalize to 0-1
    
    def _calculate_pattern_match(self, student, course):
        """
        Calculate match based on student's learning pattern
        Compares student's completed course difficulty levels with new course
        """
        if not student.enrollments:
            return 0.5  # Neutral score for new students
        
        completed_enrollments = [e for e in student.enrollments if e.status == 'completed']
        if not completed_enrollments:
            return 0.5
        
        # Get average difficulty of completed courses
        difficulty_levels = {'beginner': 1, 'intermediate': 2, 'advanced': 3}
        avg_difficulty = np.mean([
            difficulty_levels.get(e.course.difficulty_level, 2)
            for e in completed_enrollments
        ])
        
        course_difficulty = difficulty_levels.get(course.difficulty_level, 2)
        
        # Prefer courses slightly above current level
        diff = abs(course_difficulty - (avg_difficulty + 1))
        return max(0, 1 - (diff / 3))
    
    def _calculate_gpa_alignment(self, student, course):
        """
        Check if course difficulty aligns with student's GPA
        """
        if student.gpa == 0:
            return 0.5  # Neutral for new students
        
        # GPA scale 0-4, difficulty 1-3
        # Higher GPA students should get advanced courses
        gpa_difficulty = (student.gpa / 4) * 3
        
        difficulty_levels = {'beginner': 1, 'intermediate': 2, 'advanced': 3}
        course_diff = difficulty_levels.get(course.difficulty_level, 2)
        
        diff = abs(course_diff - gpa_difficulty)
        return max(0, 1 - (diff / 3))
    
    def _calculate_collaborative_score(self, student, course):
        """
        Collaborative filtering: recommend courses taken by similar students
        Similar = students with similar GPA and enrollment patterns
        """
        # Find similar students (GPA within 0.5)
        similar_students = Student.query.filter(
            Student.gpa.between(student.gpa - 0.5, student.gpa + 0.5),
            Student.id != student.id
        ).all()
        
        if not similar_students:
            return 0.5
        
        # Count how many similar students took this course
        enrollments_by_similar = Enrollment.query.filter(
            Enrollment.student_id.in_([s.id for s in similar_students]),
            Enrollment.course_id == course.id
        ).count()
        
        score = min(1.0, enrollments_by_similar / len(similar_students))
        return score
    
    def _calculate_content_overlap(self, student, course):
        """
        Check content overlap with completed courses
        Higher overlap = more relevant
        """
        completed_courses = [e.course_id for e in student.enrollments if e.status == 'completed']
        
        if not completed_courses:
            return 0.5
        
        # Get content from completed and new courses
        new_course_contents = set(c.content_type for c in course.contents)
        
        overlap_count = 0
        for course_id in completed_courses:
            completed_course = Course.query.get(course_id)
            completed_contents = set(c.content_type for c in completed_course.contents)
            overlap_count += len(new_course_contents & completed_contents)
        
        if not new_course_contents:
            return 0.5
        
        score = overlap_count / (len(completed_courses) * len(new_course_contents))
        return min(1.0, score)
    
    def _calculate_prerequisite_alignment(self, student, course):
        """
        Check if student has completed prerequisites
        """
        if not course.prerequisites:
            return 1.0  # No prerequisites
        
        prerequisite_ids = [int(x.strip()) for x in course.prerequisites.split(',')]
        completed_prereqs = 0
        
        for prereq_id in prerequisite_ids:
            completed = Enrollment.query.filter(
                Enrollment.student_id == student.id,
                Enrollment.course_id == prereq_id,
                Enrollment.status == 'completed'
            ).first()
            
            if completed:
                completed_prereqs += 1
        
        return completed_prereqs / len(prerequisite_ids) if prerequisite_ids else 1.0
    
    def _get_recommendation_reason(self, student, course, score):
        """
        Generate human-readable reason for recommendation
        """
        reasons = []
        
        # Check pattern match
        if self._calculate_pattern_match(student, course) > 0.7:
            reasons.append("Aligns with your learning level")
        
        # Check GPA alignment
        if self._calculate_gpa_alignment(student, course) > 0.7:
            reasons.append("Matches your academic performance")
        
        # Check collaborative
        if self._calculate_collaborative_score(student, course) > 0.6:
            reasons.append("Popular among similar students")
        
        # Check prerequisites
        if self._calculate_prerequisite_alignment(student, course) == 1.0:
            reasons.append("You meet all prerequisites")
        
        if not reasons:
            reasons.append("Based on your profile")
        
        return " • ".join(reasons)
    
    def _save_recommendation(self, student_id, course_id, score, reason):
        """
        Save recommendation to database
        """
        try:
            existing = Recommendation.query.filter_by(
                student_id=student_id,
                course_id=course_id
            ).first()
            
            if existing:
                existing.score = score
                existing.reason = reason
                existing.updated_at = datetime.utcnow()
            else:
                rec = Recommendation(
                    student_id=student_id,
                    course_id=course_id,
                    score=score,
                    reason=reason
                )
                self.db.session.add(rec)
            
            self.db.session.commit()
        except Exception as e:
            print(f"Error saving recommendation: {e}")
            self.db.session.rollback()
    
    def track_learning_progress(self, student_id):
        """
        Analyze student's learning progress and adjust recommendations
        """
        student = Student.query.get(student_id)
        
        progress_data = {
            'total_courses': len(student.enrollments),
            'completed_courses': len([e for e in student.enrollments if e.status == 'completed']),
            'current_gpa': student.gpa,
            'total_credits': student.total_credits,
            'avg_completion_time': self._calculate_avg_completion_time(student_id)
        }
        
        return progress_data
    
    def _calculate_avg_completion_time(self, student_id):
        """
        Calculate average course completion time
        """
        completed = Enrollment.query.filter(
            Enrollment.student_id == student_id,
            Enrollment.status == 'completed',
            Enrollment.completion_date.isnot(None)
        ).all()
        
        if not completed:
            return None
        
        completion_times = []
        for enrollment in completed:
            time_diff = (enrollment.completion_date - enrollment.enrollment_date).days
            completion_times.append(time_diff)
        
        return np.mean(completion_times) if completion_times else None
    
    def get_trending_courses(self, limit=5):
        """
        Get trending courses (most popular among recent enrollments)
        """
        # Courses with most enrollments in last 30 days
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        trending = self.db.session.query(
            Course,
            self.db.func.count(Enrollment.id).label('enrollment_count')
        ).join(Enrollment).filter(
            Enrollment.enrollment_date >= thirty_days_ago
        ).group_by(Course.id).order_by(
            self.db.func.count(Enrollment.id).desc()
        ).limit(limit).all()
        
        return [course for course, _ in trending]
    
    def get_personalized_learning_path(self, student_id):
        """
        Generate a personalized learning path with recommended sequence of courses
        """
        student = Student.query.get(student_id)
        recommendations = self.get_recommendations(student_id, limit=10)
        
        # Sort by difficulty for a learning path
        path = sorted(
            recommendations,
            key=lambda x: {'beginner': 0, 'intermediate': 1, 'advanced': 2}.get(
                x['difficulty_level'], 1
            )
        )
        
        return path
