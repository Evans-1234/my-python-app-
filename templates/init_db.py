from app import app, db
from models import Patient, MedicalRecord, Appointment
from datetime import datetime, timedelta

def init_db():
    with app.app_context():
        # Drop and create all tables
        db.drop_all()
        db.create_all()
        
        # Create sample patients
        patient1 = Patient(
            patient_id="PAT0001",
            first_name="Evans",
            last_name="Bett",
            date_of_birth=datetime(2000, 5, 15),
            gender="Male",
            address="123 Main Street, Nairobi",
            phone="079-506-1621",
            email="evans.bett@email.com",
            blood_type="A+",
            allergies="None"
        )
        
        patient2 = Patient(
            patient_id="PAT0002",
            first_name="titus",
            last_name="cheche",
            date_of_birth=datetime(2001, 8, 22),
            gender="Female",
            address="456 Oak Avenue, Mombasa",
            phone="079-506-1621",
            email="titus.cheche@email.com",
            blood_type="O-",
            allergies="Penicillin"
        )
        
        db.session.add_all([patient1, patient2])
        db.session.commit()
        
        # Create sample appointments
        appointment1 = Appointment(
            patient_id=patient1.id,
            appointment_date=datetime.now() + timedelta(days=2),
            purpose="Regular checkup",
            doctor_name="Dr. Smith",
            status="Scheduled"
        )
        
        appointment2 = Appointment(
            patient_id=patient2.id,
            appointment_date=datetime.now() + timedelta(days=5),
            purpose="Dental consultation",
            doctor_name="Dr. Johnson",
            status="Scheduled"
        )
        
        db.session.add_all([appointment1, appointment2])
        db.session.commit()
        
        print("Database initialized with sample data!")

if __name__ == '__main__':
    init_db()