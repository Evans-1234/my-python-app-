import os
import sqlite3
from datetime import datetime, timedelta
from models import db, Patient, MedicalRecord, Appointment

def create_sample_data():
    """Create sample data for testing"""
    with app.app_context():
        # Clear existing data
        db.drop_all()
        db.create_all()
        
        # Create sample patients
        patients = [
            Patient(
                patient_id="PAT0001",
                first_name="John",
                last_name="Doe",
                date_of_birth=datetime(1985, 5, 15),
                gender="Male",
                address="123 Main St, City, State",
                phone="555-0101",
                email="john.doe@email.com",
                emergency_contact="Jane Doe - 555-0102",
                blood_type="A+",
                allergies="Penicillin"
            ),
            Patient(
                patient_id="PAT0002",
                first_name="Jane",
                last_name="Smith",
                date_of_birth=datetime(1990, 8, 22),
                gender="Female",
                address="456 Oak Ave, City, State",
                phone="555-0103",
                email="jane.smith@email.com",
                emergency_contact="John Smith - 555-0104",
                blood_type="O-",
                allergies="None"
            )
        ]
        
        for patient in patients:
            db.session.add(patient)
        
        db.session.commit()
        
        # Create sample medical records
        medical_records = [
            MedicalRecord(
                patient_id=patients[0].id,
                visit_date=datetime.now() - timedelta(days=30),
                diagnosis="Hypertension",
                symptoms="High blood pressure, headaches",
                treatment="Lifestyle changes, medication",
                medications="Lisinopril 10mg daily",
                doctor_name="Dr. Wilson",
                notes="Follow up in 3 months"
            ),
            MedicalRecord(
                patient_id=patients[1].id,
                visit_date=datetime.now() - timedelta(days=15),
                diagnosis="Annual Checkup",
                symptoms="None",
                treatment="Routine examination",
                medications="None",
                doctor_name="Dr. Wilson",
                notes="Patient in good health"
            )
        ]
        
        for record in medical_records:
            db.session.add(record)
        
        # Create sample appointments
        appointments = [
            Appointment(
                patient_id=patients[0].id,
                appointment_date=datetime.now() + timedelta(days=7),
                purpose="Follow-up consultation",
                doctor_name="Dr. Wilson",
                status="Scheduled"
            ),
            Appointment(
                patient_id=patients[1].id,
                appointment_date=datetime.now() + timedelta(days=14),
                purpose="Blood test results",
                doctor_name="Dr. Wilson",
                status="Scheduled"
            )
        ]
        
        for appointment in appointments:
            db.session.add(appointment)
        
        db.session.commit()
        print("Sample data created successfully!")

if __name__ == '__main__':
    from app import app
    create_sample_data()