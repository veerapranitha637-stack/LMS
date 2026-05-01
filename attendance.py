"""
Attendance Tracking System
Manages attendance marking, reporting, and analysis
"""

from models import Attendance, Student, Course, Enrollment
from datetime import datetime, date, timedelta
from sqlalchemy import func

class AttendanceTracker:
    """
    Handles attendance marking, tracking, and statistics
    """
    
    def __init__(self, db):
        self.db = db
    
    def mark_attendance(self, student_id, course_id, status='present', remarks=''):
        """
        Mark attendance for a student in a course for today
        Status: 'present', 'absent', 'late', 'excused'
        """
        try:
            today = datetime.now().date()
            
            # Check if attendance already marked for today
            existing = Attendance.query.filter(
                Attendance.student_id == student_id,
                Attendance.course_id == course_id,
                Attendance.date == today
            ).first()
            
            if existing:
                # Update existing record
                existing.status = status
                existing.remarks = remarks
                existing.updated_at = datetime.utcnow()
            else:
                # Create new record
                attendance = Attendance(
                    student_id=student_id,
                    course_id=course_id,
                    date=today,
                    status=status,
                    remarks=remarks
                )
                self.db.session.add(attendance)
            
            self.db.session.commit()
            return True
        except Exception as e:
            print(f"Error marking attendance: {e}")
            self.db.session.rollback()
            return False
    
    def mark_bulk_attendance(self, course_id, attendance_data):
        """
        Mark attendance for multiple students
        attendance_data: list of {'student_id': x, 'status': 'present/absent/late'}
        """
        try:
            today = datetime.now().date()
            
            for record in attendance_data:
                student_id = record.get('student_id')
                status = record.get('status', 'absent')
                
                existing = Attendance.query.filter(
                    Attendance.student_id == student_id,
                    Attendance.course_id == course_id,
                    Attendance.date == today
                ).first()
                
                if existing:
                    existing.status = status
                else:
                    attendance = Attendance(
                        student_id=student_id,
                        course_id=course_id,
                        date=today,
                        status=status
                    )
                    self.db.session.add(attendance)
            
            self.db.session.commit()
            return True
        except Exception as e:
            print(f"Error marking bulk attendance: {e}")
            self.db.session.rollback()
            return False
    
    def get_attendance_record(self, student_id, course_id, date=None):
        """
        Get attendance record for a specific date (default: today)
        """
        if date is None:
            date = datetime.now().date()
        
        return Attendance.query.filter(
            Attendance.student_id == student_id,
            Attendance.course_id == course_id,
            Attendance.date == date
        ).first()
    
    def get_attendance_percentage(self, student_id, course_id):
        """
        Calculate attendance percentage for a student in a course
        """
        total_classes = Attendance.query.filter(
            Attendance.student_id == student_id,
            Attendance.course_id == course_id
        ).count()
        
        if total_classes == 0:
            return 100.0  # No classes, so 100% by default
        
        present_count = Attendance.query.filter(
            Attendance.student_id == student_id,
            Attendance.course_id == course_id,
            Attendance.status.in_(['present', 'late'])
        ).count()
        
        percentage = (present_count / total_classes) * 100
        return round(percentage, 2)
    
    def get_student_attendance_report(self, student_id, start_date=None, end_date=None):
        """
        Get comprehensive attendance report for a student
        """
        if start_date is None:
            start_date = datetime.now().date() - timedelta(days=30)
        if end_date is None:
            end_date = datetime.now().date()
        
        records = Attendance.query.filter(
            Attendance.student_id == student_id,
            Attendance.date.between(start_date, end_date)
        ).all()
        
        # Group by course
        by_course = {}
        for record in records:
            course_id = record.course_id
            if course_id not in by_course:
                by_course[course_id] = {
                    'course_name': record.course.name,
                    'present': 0,
                    'absent': 0,
                    'late': 0,
                    'excused': 0,
                    'total': 0
                }
            
            by_course[course_id][record.status] += 1
            by_course[course_id]['total'] += 1
        
        # Calculate percentages
        for course_id, data in by_course.items():
            if data['total'] > 0:
                data['percentage'] = round(
                    ((data['present'] + data['late']) / data['total']) * 100, 2
                )
        
        return by_course
    
    def get_course_attendance_summary(self, course_id, date=None):
        """
        Get attendance summary for a course on a specific date
        """
        if date is None:
            date = datetime.now().date()
        
        records = Attendance.query.filter(
            Attendance.course_id == course_id,
            Attendance.date == date
        ).all()
        
        summary = {
            'date': date,
            'present': len([r for r in records if r.status == 'present']),
            'absent': len([r for r in records if r.status == 'absent']),
            'late': len([r for r in records if r.status == 'late']),
            'excused': len([r for r in records if r.status == 'excused']),
            'total': len(records)
        }
        
        if summary['total'] > 0:
            summary['percentage'] = round(
                ((summary['present'] + summary['late']) / summary['total']) * 100, 2
            )
        
        return summary
    
    def get_low_attendance_students(self, course_id, threshold=75):
        """
        Get students with attendance below threshold
        """
        enrollments = Enrollment.query.filter(
            Enrollment.course_id == course_id,
            Enrollment.status == 'active'
        ).all()
        
        low_attendance = []
        for enrollment in enrollments:
            percentage = self.get_attendance_percentage(
                enrollment.student_id, 
                course_id
            )
            
            if percentage < threshold:
                low_attendance.append({
                    'student_id': enrollment.student_id,
                    'student_name': enrollment.student.user.username,
                    'attendance_percentage': percentage
                })
        
        return sorted(low_attendance, key=lambda x: x['attendance_percentage'])
    
    def get_attendance_trend(self, student_id, course_id, days=30):
        """
        Get attendance trend for a student (last N days)
        """
        start_date = datetime.now().date() - timedelta(days=days)
        
        records = Attendance.query.filter(
            Attendance.student_id == student_id,
            Attendance.course_id == course_id,
            Attendance.date >= start_date
        ).order_by(Attendance.date).all()
        
        trend = []
        for record in records:
            trend.append({
                'date': record.date.isoformat(),
                'status': record.status
            })
        
        return trend
    
    def generate_attendance_sheet(self, course_id, date=None):
        """
        Generate attendance sheet for a course
        """
        if date is None:
            date = datetime.now().date()
        
        enrollments = Enrollment.query.filter(
            Enrollment.course_id == course_id,
            Enrollment.status == 'active'
        ).all()
        
        sheet = []
        for enrollment in enrollments:
            attendance = Attendance.query.filter(
                Attendance.student_id == enrollment.student_id,
                Attendance.course_id == course_id,
                Attendance.date == date
            ).first()
            
            sheet.append({
                'student_id': enrollment.student.student_id,
                'student_name': enrollment.student.user.username,
                'status': attendance.status if attendance else 'unmarked'
            })
        
        return sheet
    
    def export_attendance_data(self, course_id, start_date, end_date):
        """
        Export attendance data in dictionary format (for CSV/Excel)
        """
        records = Attendance.query.filter(
            Attendance.course_id == course_id,
            Attendance.date.between(start_date, end_date)
        ).all()
        
        data = []
        for record in records:
            data.append({
                'student_id': record.student.student_id,
                'student_name': record.student.user.username,
                'course': record.course.name,
                'date': record.date.isoformat(),
                'status': record.status,
                'remarks': record.remarks or ''
            })
        
        return data
