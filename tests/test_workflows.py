from datetime import date, timedelta

from app.models import AttendanceRecord, Batch, Notification, PerformanceReview, Trainer, TrainerAssignment
from tests.conftest import login_as


def test_trainer_crud_and_duplicate_guard(client):
    login_as(client, "admin@trainerplatform.com", "ChangeMe123!")

    res = client.post(
        "/trainers/new",
        data={
            "employee_code": "TRN-2001",
            "full_name": "Jordan Lee",
            "email": "jordan.lee@trainerplatform.com",
            "phone": "555-9900",
            "specialization": "SQL & Databases",
            "experience_years": 5,
            "employment_type": "full_time",
            "status": "active",
            "user_id": 0,
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Jordan Lee" in res.data
    assert Trainer.query.filter_by(employee_code="TRN-2001").first() is not None

    # Duplicate employee code rejected
    res = client.post(
        "/trainers/new",
        data={
            "employee_code": "TRN-2001",
            "full_name": "Duplicate Person",
            "email": "dup@trainerplatform.com",
            "specialization": "Testing",
            "experience_years": 2,
            "employment_type": "contract",
            "status": "active",
            "user_id": 0,
        },
        follow_redirects=True,
    )
    assert b"Employee code is already in use." in res.data


def test_scheduling_conflict_detection_and_notification(client):
    login_as(client, "manager@trainerplatform.com", "Manager123!")
    trainer = Trainer.query.filter_by(employee_code="TRN-1001").first()
    batch = Batch.query.first()
    target_day = (date.today() + timedelta(days=10)).isoformat()

    # Initial booking 09:00 - 11:00
    res = client.post(
        "/scheduling/new",
        data={
            "trainer_id": trainer.id,
            "batch_id": batch.id,
            "session_title": "Morning Workshop",
            "session_date": target_day,
            "start_time": "09:00",
            "end_time": "11:00",
            "role_in_batch": "lead",
            "status": "scheduled",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Morning Workshop" in res.data
    assert Notification.query.filter_by(user_id=trainer.user_id, title="New Session Assigned").first() is not None

    # Overlapping booking 10:00 - 12:00 must be rejected
    res = client.post(
        "/scheduling/new",
        data={
            "trainer_id": trainer.id,
            "batch_id": batch.id,
            "session_title": "Overlapping Session",
            "session_date": target_day,
            "start_time": "10:00",
            "end_time": "12:00",
            "role_in_batch": "lead",
            "status": "scheduled",
        },
        follow_redirects=True,
    )
    assert b"Scheduling conflict" in res.data
    assert TrainerAssignment.query.filter_by(session_title="Overlapping Session").first() is None


def test_attendance_upsert_and_performance_and_exports(client):
    login_as(client, "manager@trainerplatform.com", "Manager123!")
    assignment = TrainerAssignment.query.filter_by(status="scheduled").first()

    # Mark attendance
    res = client.post(
        f"/attendance/assignment/{assignment.id}/mark",
        data={"status": "present", "check_in_time": "09:58", "remarks": "On time"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    rec = AttendanceRecord.query.filter_by(assignment_id=assignment.id).first()
    assert rec is not None
    assert rec.status == "present"

    # Re-marking updates existing record rather than duplicating
    client.post(
        f"/attendance/assignment/{assignment.id}/mark",
        data={"status": "late", "check_in_time": "10:12", "remarks": "Traffic delay"},
        follow_redirects=True,
    )
    assert AttendanceRecord.query.filter_by(assignment_id=assignment.id).count() == 1
    assert AttendanceRecord.query.filter_by(assignment_id=assignment.id).first().status == "late"

    # Create performance review
    trainer = assignment.trainer
    res = client.post(
        "/performance/new",
        data={
            "trainer_id": trainer.id,
            "batch_id": assignment.batch_id,
            "review_date": date.today().isoformat(),
            "rating": 5,
            "punctuality_score": 4,
            "delivery_score": 5,
            "engagement_score": 5,
            "feedback_comments": "Great session delivery.",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert PerformanceReview.query.filter_by(feedback_comments="Great session delivery.").first() is not None

    # Analytics JSON & CSV exports
    assert client.get("/reports/api/analytics").status_code == 200
    csv_trainers = client.get("/reports/export/trainers.csv")
    assert csv_trainers.status_code == 200
    assert "text/csv" in csv_trainers.content_type
    assert b"Employee Code" in csv_trainers.data
