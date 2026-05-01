"""
Content Management System
Handles course content creation, organization, versioning, and tracking
"""

from models import Content, Course, StudentProgress, Enrollment
from datetime import datetime

class ContentManager:
    """
    Manages all learning content across courses
    """
    
    def __init__(self, db):
        self.db = db
    
    def upload_content(self, course_id, title, content_type, description, 
                      uploaded_by, file_path=None, content_url=None,
                      duration_minutes=None, difficulty_level='beginner',
                      points_value=0):
        """
        Upload new content to a course
        content_type: 'video', 'pdf', 'article', 'assignment', 'quiz'
        """
        content = Content(
            course_id=course_id,
            title=title,
            content_type=content_type,
            description=description,
            uploaded_by=uploaded_by,
            file_path=file_path,
            content_url=content_url,
            duration_minutes=duration_minutes,
            difficulty_level=difficulty_level,
            points_value=points_value
        )
        
        self.db.session.add(content)
        self.db.session.commit()
        
        return content
    
    def get_course_content(self, course_id, published_only=True):
        """
        Get all content for a course
        """
        query = Content.query.filter_by(course_id=course_id)
        
        if published_only:
            query = query.filter_by(is_published=True)
        
        return query.order_by(Content.created_at).all()
    
    def get_content_by_type(self, course_id, content_type):
        """
        Get specific content type from a course
        """
        return Content.query.filter(
            Content.course_id == course_id,
            Content.content_type == content_type,
            Content.is_published == True
        ).all()
    
    def organize_content_by_difficulty(self, course_id):
        """
        Organize course content by difficulty level
        """
        contents = self.get_course_content(course_id)
        
        organized = {
            'beginner': [],
            'intermediate': [],
            'advanced': []
        }
        
        for content in contents:
            level = content.difficulty_level or 'beginner'
            if level in organized:
                organized[level].append({
                    'id': content.id,
                    'title': content.title,
                    'type': content.content_type,
                    'duration': content.duration_minutes
                })
        
        return organized
    
    def track_student_progress(self, student_id, content_id, status='completed',
                              progress_percentage=100, score=None, time_spent_minutes=0):
        """
        Track student progress on content
        status: 'started', 'in_progress', 'completed'
        """
        progress = StudentProgress.query.filter_by(
            student_id=student_id,
            content_id=content_id
        ).first()
        
        if not progress:
            progress = StudentProgress(
                student_id=student_id,
                content_id=content_id
            )
        
        progress.status = status
        progress.progress_percentage = progress_percentage
        progress.score = score
        progress.time_spent_minutes += time_spent_minutes
        
        if status == 'completed':
            progress.completed_at = datetime.utcnow()
        
        progress.last_accessed = datetime.utcnow()
        
        self.db.session.add(progress)
        self.db.session.commit()
        
        return progress
    
    def get_student_content_progress(self, student_id, course_id):
        """
        Get student's progress on all content in a course
        """
        course_contents = Content.query.filter_by(
            course_id=course_id,
            is_published=True
        ).all()
        
        progress_data = []
        
        for content in course_contents:
            progress = StudentProgress.query.filter_by(
                student_id=student_id,
                content_id=content.id
            ).first()
            
            progress_data.append({
                'content_id': content.id,
                'title': content.title,
                'type': content.content_type,
                'status': progress.status if progress else 'not_started',
                'progress_percentage': progress.progress_percentage if progress else 0,
                'score': progress.score if progress else None,
                'time_spent': progress.time_spent_minutes if progress else 0
            })
        
        return progress_data
    
    def get_course_completion_stats(self, course_id):
        """
        Get course-wide content completion statistics
        """
        enrollments = Enrollment.query.filter(
            Enrollment.course_id == course_id,
            Enrollment.status == 'active'
        ).count()
        
        contents = Content.query.filter_by(course_id=course_id).all()
        
        stats = {
            'total_students': enrollments,
            'total_content': len(contents),
            'content_breakdown': {
                'videos': 0,
                'pdf': 0,
                'articles': 0,
                'assignments': 0,
                'quizzes': 0
            },
            'completion_by_content': []
        }
        
        # Count content types
        for content in contents:
            if content.content_type in stats['content_breakdown']:
                stats['content_breakdown'][content.content_type] += 1
        
        # Calculate completion for each content
        for content in contents:
            completed = StudentProgress.query.filter(
                StudentProgress.content_id == content.id,
                StudentProgress.status == 'completed'
            ).count()
            
            completion_rate = (completed / enrollments * 100) if enrollments > 0 else 0
            
            stats['completion_by_content'].append({
                'content_id': content.id,
                'title': content.title,
                'type': content.content_type,
                'completion_rate': round(completion_rate, 2),
                'completed_by': completed
            })
        
        return stats
    
    def publish_content(self, content_id):
        """
        Publish content to students
        """
        content = Content.query.get(content_id)
        if content:
            content.is_published = True
            self.db.session.commit()
            return True
        return False
    
    def unpublish_content(self, content_id):
        """
        Unpublish content (remove from student view)
        """
        content = Content.query.get(content_id)
        if content:
            content.is_published = False
            self.db.session.commit()
            return True
        return False
    
    def get_content_recommendations_for_student(self, student_id, course_id):
        """
        Recommend content based on student's progress
        """
        # Get student's progress
        progress_records = StudentProgress.query.filter(
            StudentProgress.student_id == student_id
        ).all()
        
        completed_ids = set(p.content_id for p in progress_records if p.status == 'completed')
        
        # Get course content
        course_contents = Content.query.filter(
            Content.course_id == course_id,
            Content.is_published == True,
            ~Content.id.in_(completed_ids)
        ).all()
        
        if not course_contents:
            return []
        
        # Get student's average completion time
        avg_time = None
        completed = [p for p in progress_records if p.status == 'completed']
        if completed:
            avg_time = sum(p.time_spent_minutes for p in completed) / len(completed)
        
        recommendations = []
        for content in course_contents:
            # Calculate recommendation score
            score = 0.5  # Base score
            
            # Prefer content of appropriate difficulty
            if content.difficulty_level == 'beginner':
                score += 0.3
            
            # Consider time requirements if known
            if avg_time and content.duration_minutes:
                if abs(content.duration_minutes - avg_time) < 30:
                    score += 0.2
            
            recommendations.append({
                'content_id': content.id,
                'title': content.title,
                'type': content.content_type,
                'difficulty': content.difficulty_level,
                'duration': content.duration_minutes,
                'score': min(1.0, score)
            })
        
        # Sort by score
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        return recommendations[:5]
    
    def update_content(self, content_id, **kwargs):
        """
        Update content metadata
        """
        content = Content.query.get(content_id)
        if not content:
            return None
        
        allowed_fields = [
            'title', 'description', 'difficulty_level', 
            'points_value', 'duration_minutes'
        ]
        
        for field, value in kwargs.items():
            if field in allowed_fields:
                setattr(content, field, value)
        
        content.updated_at = datetime.utcnow()
        self.db.session.commit()
        
        return content
    
    def delete_content(self, content_id):
        """
        Delete content (also cleans up progress records)
        """
        content = Content.query.get(content_id)
        if content:
            self.db.session.delete(content)
            self.db.session.commit()
            return True
        return False
