from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from models import db, Patient, MedicalRecord, Appointment
from datetime import datetime, timedelta
import os
from sqlalchemy import func

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///patients.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()

# Helper function to get current datetime for templates
@app.context_processor
def inject_now():
    return {'now': datetime.now()}

# Routes
@app.route('/')
def index():
    """Dashboard home page"""
    try:
        stats = {
            'total_patients': Patient.query.count(),
            'today_appointments': Appointment.query.filter(
                func.date(Appointment.appointment_date) == datetime.today().date()
            ).count(),
            'pending_appointments': Appointment.query.filter_by(status='Scheduled').count(),
            'recent_patients': Patient.query.order_by(Patient.created_at.desc()).limit(5).all()
        }
    except Exception as e:
        flash(f'Error loading dashboard: {str(e)}', 'error')
        stats = {
            'total_patients': 0,
            'today_appointments': 0,
            'pending_appointments': 0,
            'recent_patients': []
        }
    
    return render_template('index.html', stats=stats)

@app.route('/patients')
def patients():
    """View all patients"""
    try:
        patients_list = Patient.query.order_by(Patient.created_at.desc()).all()
        return render_template('patients.html', patients=patients_list)
    except Exception as e:
        flash(f'Error loading patients: {str(e)}', 'error')
        return render_template('patients.html', patients=[])

@app.route('/patients/add', methods=['GET', 'POST'])
def add_patient():
    """Add a new patient"""
    if request.method == 'POST':
        try:
            # Generate patient ID
            last_patient = Patient.query.order_by(Patient.created_at.desc()).first()
            if last_patient and last_patient.patient_id.startswith('PAT'):
                try:
                    last_num = int(last_patient.patient_id[3:])
                    new_num = last_num + 1
                except ValueError:
                    new_num = 1
            else:
                new_num = 1
            patient_id = f"PAT{new_num:04d}"
            
            # Validate required fields
            required_fields = ['first_name', 'last_name', 'date_of_birth', 'gender', 'address', 'phone']
            for field in required_fields:
                if not request.form.get(field):
                    flash(f'{field.replace("_", " ").title()} is required!', 'error')
                    return render_template('add_patient.html')
            
            patient = Patient(
                patient_id=patient_id,
                first_name=request.form['first_name'].strip(),
                last_name=request.form['last_name'].strip(),
                date_of_birth=datetime.strptime(request.form['date_of_birth'], '%Y-%m-%d'),
                gender=request.form['gender'],
                address=request.form['address'].strip(),
                phone=request.form['phone'].strip(),
                email=request.form.get('email', '').strip(),
                emergency_contact=request.form.get('emergency_contact', '').strip(),
                blood_type=request.form.get('blood_type', ''),
                allergies=request.form.get('allergies', '').strip()
            )
            
            db.session.add(patient)
            db.session.commit()
            flash(f'Patient {patient_id} added successfully!', 'success')
            return redirect(url_for('patients'))
            
        except ValueError as e:
            db.session.rollback()
            flash('Invalid date format. Please use YYYY-MM-DD format.', 'error')
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding patient: {str(e)}', 'error')
    
    return render_template('add_patient.html')

@app.route('/patients/<patient_id>')
def view_patient(patient_id):
    """View patient details"""
    try:
        patient = Patient.query.get_or_404(patient_id)
        medical_records = MedicalRecord.query.filter_by(
            patient_id=patient_id
        ).order_by(MedicalRecord.visit_date.desc()).all()
        
        appointments = Appointment.query.filter_by(
            patient_id=patient_id
        ).order_by(Appointment.appointment_date.desc()).all()
        
        return render_template('view_patient.html', 
                             patient=patient, 
                             medical_records=medical_records, 
                             appointments=appointments)
    except Exception as e:
        flash(f'Error loading patient details: {str(e)}', 'error')
        return redirect(url_for('patients'))

@app.route('/patients/<patient_id>/edit', methods=['POST'])
def edit_patient(patient_id):
    """Update patient information"""
    patient = Patient.query.get_or_404(patient_id)
    try:
        # Validate required fields
        required_fields = ['first_name', 'last_name', 'date_of_birth', 'gender', 'address', 'phone']
        for field in required_fields:
            if not request.form.get(field):
                flash(f'{field.replace("_", " ").title()} is required!', 'error')
                return redirect(url_for('view_patient', patient_id=patient_id))
        
        patient.first_name = request.form['first_name'].strip()
        patient.last_name = request.form['last_name'].strip()
        patient.date_of_birth = datetime.strptime(request.form['date_of_birth'], '%Y-%m-%d')
        patient.gender = request.form['gender']
        patient.address = request.form['address'].strip()
        patient.phone = request.form['phone'].strip()
        patient.email = request.form.get('email', '').strip()
        patient.emergency_contact = request.form.get('emergency_contact', '').strip()
        patient.blood_type = request.form.get('blood_type', '')
        patient.allergies = request.form.get('allergies', '').strip()
        patient.updated_at = datetime.utcnow()
        
        db.session.commit()
        flash('Patient information updated successfully!', 'success')
    except ValueError as e:
        db.session.rollback()
        flash('Invalid date format. Please use YYYY-MM-DD format.', 'error')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating patient: {str(e)}', 'error')
    
    return redirect(url_for('view_patient', patient_id=patient_id))

@app.route('/patients/<patient_id>/delete', methods=['POST'])
def delete_patient(patient_id):
    """Delete a patient and their related records"""
    patient = Patient.query.get_or_404(patient_id)
    try:
        # Get patient info for flash message
        patient_info = f"{patient.first_name} {patient.last_name} ({patient.patient_id})"
        
        # Delete related records first
        MedicalRecord.query.filter_by(patient_id=patient_id).delete()
        Appointment.query.filter_by(patient_id=patient_id).delete()
        
        db.session.delete(patient)
        db.session.commit()
        flash(f'Patient {patient_info} deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting patient: {str(e)}', 'error')
    
    return redirect(url_for('patients'))

@app.route('/medical-records/add', methods=['POST'])
def add_medical_record():
    """Add a new medical record"""
    try:
        # Validate required fields
        if not request.form.get('diagnosis') or not request.form.get('doctor_name'):
            flash('Diagnosis and Doctor Name are required!', 'error')
            return redirect(url_for('view_patient', patient_id=request.form['patient_id']))
        
        medical_record = MedicalRecord(
            patient_id=request.form['patient_id'],
            visit_date=datetime.strptime(request.form['visit_date'], '%Y-%m-%d'),
            diagnosis=request.form['diagnosis'].strip(),
            symptoms=request.form.get('symptoms', '').strip(),
            treatment=request.form.get('treatment', '').strip(),
            medications=request.form.get('medications', '').strip(),
            doctor_name=request.form['doctor_name'].strip(),
            notes=request.form.get('notes', '').strip()
        )
        
        db.session.add(medical_record)
        db.session.commit()
        flash('Medical record added successfully!', 'success')
    except ValueError as e:
        db.session.rollback()
        flash('Invalid date format. Please use YYYY-MM-DD format.', 'error')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding medical record: {str(e)}', 'error')
    
    return redirect(url_for('view_patient', patient_id=request.form['patient_id']))

@app.route('/appointments')
def appointments():
    """View all appointments"""
    try:
        appointments_list = Appointment.query.order_by(Appointment.appointment_date.asc()).all()
        patients_list = Patient.query.all()
        return render_template('appointments.html', 
                             appointments=appointments_list, 
                             patients=patients_list)
    except Exception as e:
        flash(f'Error loading appointments: {str(e)}', 'error')
        return render_template('appointments.html', appointments=[], patients=[])

@app.route('/appointments/add', methods=['POST'])
def add_appointment():
    """Schedule a new appointment"""
    try:
        # Validate required fields
        required_fields = ['patient_id', 'appointment_date', 'purpose', 'doctor_name']
        for field in required_fields:
            if not request.form.get(field):
                flash(f'{" ".join(field.split("_")).title()} is required!', 'error')
                return redirect(url_for('appointments'))
        
        appointment = Appointment(
            patient_id=request.form['patient_id'],
            appointment_date=datetime.strptime(request.form['appointment_date'], '%Y-%m-%dT%H:%M'),
            purpose=request.form['purpose'].strip(),
            doctor_name=request.form['doctor_name'].strip(),
            status=request.form.get('status', 'Scheduled'),
            notes=request.form.get('notes', '').strip()
        )
        
        db.session.add(appointment)
        db.session.commit()
        flash('Appointment scheduled successfully!', 'success')
    except ValueError as e:
        db.session.rollback()
        flash('Invalid date/time format. Please use the correct format.', 'error')
    except Exception as e:
        db.session.rollback()
        flash(f'Error scheduling appointment: {str(e)}', 'error')
    
    return redirect(url_for('appointments'))

@app.route('/appointments/<appointment_id>/update-status', methods=['POST'])
def update_appointment_status(appointment_id):
    """Update appointment status"""
    appointment = Appointment.query.get_or_404(appointment_id)
    try:
        new_status = request.form['status']
        if new_status not in ['Scheduled', 'Completed', 'Cancelled']:
            flash('Invalid status value!', 'error')
            return redirect(url_for('appointments'))
        
        appointment.status = new_status
        db.session.commit()
        flash('Appointment status updated successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating appointment status: {str(e)}', 'error')
    
    return redirect(url_for('appointments'))

@app.route('/reports')
def reports():
    """Generate reports and analytics"""
    try:
        patients_list = Patient.query.all()
        total_patients = len(patients_list)
        total_appointments = Appointment.query.count()
        completed_appointments = Appointment.query.filter_by(status='Completed').count()
        
        # Gender distribution
        gender_stats = []
        genders = db.session.query(Patient.gender, func.count(Patient.id)).group_by(Patient.gender).all()
        for gender, count in genders:
            gender_stats.append((gender, count))
        
        # Monthly appointments (last 6 months)
        monthly_appointments = []
        for i in range(5, -1, -1):
            target_date = datetime.now() - timedelta(days=30*i)
            month_str = target_date.strftime('%Y-%m')
            
            # Count appointments for this month
            count = Appointment.query.filter(
                func.strftime('%Y-%m', Appointment.appointment_date) == month_str
            ).count()
            
            monthly_appointments.append((month_str, count))
        
        return render_template('reports.html', 
                             patients=patients_list,
                             total_patients=total_patients,
                             total_appointments=total_appointments,
                             completed_appointments=completed_appointments,
                             gender_stats=gender_stats,
                             monthly_appointments=monthly_appointments)
                             
    except Exception as e:
        flash(f'Error generating reports: {str(e)}', 'error')
        return render_template('reports.html', 
                             patients=[],
                             total_patients=0,
                             total_appointments=0,
                             completed_appointments=0,
                             gender_stats=[],
                             monthly_appointments=[])

# API Routes for potential future integration
@app.route('/api/patients')
def api_patients():
    """API endpoint to get all patients as JSON"""
    try:
        patients = Patient.query.all()
        return jsonify([patient.to_dict() for patient in patients])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/patients/<patient_id>')
def api_patient(patient_id):
    """API endpoint to get a specific patient as JSON"""
    try:
        patient = Patient.query.get_or_404(patient_id)
        return jsonify(patient.to_dict())
    except Exception as e:
        return jsonify({'error': str(e)}), 404

@app.route('/api/appointments/today')
def api_today_appointments():
    """API endpoint to get today's appointments"""
    try:
        today = datetime.today().date()
        appointments = Appointment.query.filter(
            func.date(Appointment.appointment_date) == today
        ).all()
        return jsonify([appointment.to_dict() for appointment in appointments])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/medical-records/<patient_id>')
def api_patient_medical_records(patient_id):
    """API endpoint to get medical records for a patient"""
    try:
        records = MedicalRecord.query.filter_by(patient_id=patient_id).order_by(
            MedicalRecord.visit_date.desc()
        ).all()
        return jsonify([record.to_dict() for record in records])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500

# Health check endpoint
@app.route('/health')
def health_check():
    """Health check endpoint for monitoring"""
    try:
        # Test database connection
        Patient.query.first()
        return jsonify({'status': 'healthy', 'timestamp': datetime.utcnow().isoformat()})
    except Exception as e:
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500

# Initialize sample data (for development)
def init_sample_data():
    """Initialize the database with sample data"""
    with app.app_context():
        if Patient.query.count() == 0:
            print("Creating sample data...")
            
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
            
            # Create sample medical records
            medical_record1 = MedicalRecord(
                patient_id=patient1.id,
                visit_date=datetime.now() - timedelta(days=30),
                diagnosis="Hypertension",
                symptoms="High blood pressure, headaches",
                treatment="Lifestyle changes, medication",
                medications="Lisinopril 10mg daily",
                doctor_name="Dr. Smith",
                notes="Follow up in 3 months"
            )
            
            medical_record2 = MedicalRecord(
                patient_id=patient2.id,
                visit_date=datetime.now() - timedelta(days=15),
                diagnosis="Annual Checkup",
                symptoms="None",
                treatment="Routine examination",
                medications="None",
                doctor_name="Dr. Johnson",
                notes="Patient in good health"
            )
            
            db.session.add_all([medical_record1, medical_record2])
            db.session.commit()
            
            print("Sample data created successfully!")

if __name__ == '__main__':
    # Initialize sample data if database is empty
    init_sample_data()
    
    # Run the application
    print("Patient Management System starting...")
    print("Access the system at: http://localhost:5000")
    print("Dashboard: http://localhost:5000")
    print("Patients: http://localhost:5000/patients")
    print("Appointments: http://localhost:5000/appointments")
    print("Reports: http://localhost:5000/reports")
    
    app.run(debug=True, host='0.0.0.0', port=5000)