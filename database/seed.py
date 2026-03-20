import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from datetime import datetime, date, timedelta
from werkzeug.security import generate_password_hash
from app import create_app
from database.db import get_db


def seed():
    app = create_app()
    with app.app_context():
        db = get_db()

        # Drop existing collections for a clean seed
        for col in ['users', 'patients', 'appointments', 'services', 'bills']:
            db[col].drop()

        # ── Users ──────────────────────────────────────────────────────────
        def make_user(username, email, password, role, doctor_profile=None):
            doc = {
                'username': username,
                'email': email,
                'password_hash': generate_password_hash(password),
                'role': role,
                'is_active': True,
                'created_at': datetime.utcnow(),
            }
            if doctor_profile:
                doc['doctor_profile'] = doctor_profile
            return db.users.insert_one(doc).inserted_id

        admin_id = make_user('admin', 'admin@hms.local', 'admin123', 'Admin')

        doc1_id = make_user('dr.smith', 'smith@hms.local', 'doctor123', 'Doctor', {
            'specialization': 'Cardiology', 'license_no': 'LIC-001',
            'department': 'Cardiology', 'consultation_fee': 500.0,
            'available_days': 'Mon,Tue,Wed,Thu,Fri', 'phone': '555-0101'
        })
        doc2_id = make_user('dr.jones', 'jones@hms.local', 'doctor123', 'Doctor', {
            'specialization': 'Neurology', 'license_no': 'LIC-002',
            'department': 'Neurology', 'consultation_fee': 600.0,
            'available_days': 'Mon,Wed,Fri', 'phone': '555-0102'
        })
        doc3_id = make_user('dr.patel', 'patel@hms.local', 'doctor123', 'Doctor', {
            'specialization': 'General Medicine', 'license_no': 'LIC-003',
            'department': 'General', 'consultation_fee': 300.0,
            'available_days': 'Mon,Tue,Wed,Thu,Fri,Sat', 'phone': '555-0103'
        })
        make_user('reception1', 'reception@hms.local', 'recep123', 'Receptionist')
        make_user('nurse1', 'nurse@hms.local', 'nurse123', 'Nurse')

        # ── Patients ───────────────────────────────────────────────────────
        patients_data = [
            ('PAT-001', 'Alice', 'Johnson', '1985-04-12', 'Female', '555-1001', 'alice@email.com', 'A+'),
            ('PAT-002', 'Bob', 'Williams', '1970-08-22', 'Male', '555-1002', 'bob@email.com', 'O-'),
            ('PAT-003', 'Carol', 'Davis', '1992-01-30', 'Female', '555-1003', 'carol@email.com', 'B+'),
            ('PAT-004', 'David', 'Miller', '1960-11-05', 'Male', '555-1004', 'david@email.com', 'AB+'),
            ('PAT-005', 'Eva', 'Garcia', '2001-07-18', 'Female', '555-1005', 'eva@email.com', 'O+'),
        ]
        patient_ids = []
        for pid, fn, ln, dob_s, gen, ph, em, bt in patients_data:
            dob_dt = datetime.strptime(dob_s, '%Y-%m-%d')
            res = db.patients.insert_one({
                'patient_id': pid, 'first_name': fn, 'last_name': ln,
                'dob': dob_dt, 'gender': gen, 'phone': ph, 'email': em,
                'blood_type': bt, 'address': '123 Sample Street, City',
                'emergency_contact': 'Emergency Contact', 'emergency_phone': '555-9999',
                'allergies': '', 'created_at': datetime.utcnow(),
            })
            patient_ids.append(res.inserted_id)

        # ── Services ───────────────────────────────────────────────────────
        svc_data = [
            ('Consultation (General)', 'Consultation', 300.0),
            ('Consultation (Specialist)', 'Consultation', 500.0),
            ('Blood Test (CBC)', 'Laboratory', 150.0),
            ('X-Ray (Chest)', 'Radiology', 400.0),
            ('ECG', 'Cardiology', 250.0),
            ('MRI Brain', 'Radiology', 2500.0),
            ('Dressing & Bandaging', 'Nursing', 100.0),
            ('IV Therapy (per session)', 'Nursing', 200.0),
            ('Pharmacy Dispensing', 'Pharmacy', 50.0),
            ('Hospital Bed (per day)', 'Inpatient', 1200.0),
        ]
        svc_ids = []
        for name, cat, price in svc_data:
            res = db.services.insert_one({
                'name': name, 'category': cat, 'default_price': price, 'is_active': True
            })
            svc_ids.append(res.inserted_id)

        # ── Appointments ───────────────────────────────────────────────────
        apt_data = [
            ('APT-001', patient_ids[0], doc1_id, datetime.utcnow() + timedelta(days=1), 'Scheduled', 'Chest pain checkup'),
            ('APT-002', patient_ids[1], doc2_id, datetime.utcnow() + timedelta(days=2), 'Scheduled', 'Headache evaluation'),
            ('APT-003', patient_ids[2], doc3_id, datetime.utcnow() - timedelta(days=3), 'Completed', 'Routine checkup'),
            ('APT-004', patient_ids[3], doc1_id, datetime.utcnow() - timedelta(days=1), 'Completed', 'Follow-up ECG'),
            ('APT-005', patient_ids[4], doc3_id, datetime.utcnow() + timedelta(hours=5), 'Scheduled', 'Fever & cold'),
        ]
        for aid, pid, did, sat, status, reason in apt_data:
            db.appointments.insert_one({
                'appointment_id': aid, 'patient_id': pid, 'doctor_id': did,
                'scheduled_at': sat, 'status': status, 'reason': reason,
                'notes': '', 'created_at': datetime.utcnow(),
            })

        # ── Sample Bill (embedded items + payments) ────────────────────────
        items = [
            {'service_id': svc_ids[0], 'description': 'Consultation (General)', 'quantity': 1, 'unit_price': 300.0},
            {'service_id': svc_ids[2], 'description': 'Blood Test (CBC)', 'quantity': 1, 'unit_price': 150.0},
            {'service_id': svc_ids[4], 'description': 'ECG', 'quantity': 1, 'unit_price': 250.0},
        ]
        subtotal = sum(i['quantity'] * i['unit_price'] for i in items)
        db.bills.insert_one({
            'bill_number': 'BILL-001', 'patient_id': patient_ids[0],
            'created_by': admin_id, 'created_at': datetime.utcnow(),
            'due_date': datetime.utcnow(), 'status': 'Paid',
            'discount': 0.0, 'notes': 'Initial visit billing',
            'items': items,
            'payments': [{'amount': subtotal, 'method': 'Cash', 'paid_at': datetime.utcnow(), 'reference': '', 'notes': ''}],
        })

        print('✅ MongoDB seeded successfully!')
        print('   Admin  → admin / admin123')
        print('   Doctor → dr.smith / doctor123')
        print('   Recept → reception1 / recep123')


if __name__ == '__main__':
    seed()
