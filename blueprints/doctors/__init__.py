from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required
from werkzeug.security import generate_password_hash
from database.db import get_db, DoctorDoc, AppointmentDoc, PatientDoc, oid
from blueprints.auth import role_required
from datetime import datetime

doctors_bp = Blueprint('doctors', __name__, url_prefix='/doctors')

def _get_doctor_or_404(did):
    db = get_db()
    doc = db.users.find_one({'_id': oid(did), 'role': 'Doctor'})
    if not doc:
        abort(404)
    return doc, db

@doctors_bp.route('/')
@login_required
def list_doctors():
    db = get_db()
    search = request.args.get('q', '').strip()
    query = {'role': 'Doctor'}
    if search:
        query['$or'] = [
            {'username': {'$regex': search, '$options': 'i'}},
            {'doctor_profile.specialization': {'$regex': search, '$options': 'i'}},
            {'doctor_profile.department': {'$regex': search, '$options': 'i'}},
        ]
    doctors = [DoctorDoc(u) for u in db.users.find(query).sort('username', 1)]
    return render_template('doctors/list.html', doctors=doctors, search=search)

@doctors_bp.route('/<string:did>')
@login_required
def profile(did):
    doc, db = _get_doctor_or_404(did)
    doctor = DoctorDoc(doc)

    raw_apts = list(db.appointments.find({'doctor_id': oid(did)}).sort('scheduled_at', -1))
    p_ids = list({a['patient_id'] for a in raw_apts})
    patients_map = {p['_id']: PatientDoc(p) for p in db.patients.find({'_id': {'$in': p_ids}})}
    
    doctor.appointments = []
    for a in raw_apts:
        pat = patients_map.get(a['patient_id'])
        doctor.appointments.append(AppointmentDoc(a, patient_doc=pat, doctor_doc=doctor))

    return render_template('doctors/profile.html', doctor=doctor)

@doctors_bp.route('/new', methods=['GET', 'POST'])
@login_required
@role_required('Admin')
def new_doctor():
    if request.method == 'POST':
        db = get_db()
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        
        if db.users.find_one({'username': username}):
            flash('Username already exists.', 'danger')
            return redirect(url_for('doctors.new_doctor'))
            
        fee_str = request.form.get('consultation_fee', '0')
        fee = float(fee_str) if fee_str else 0.0

        profile_data = {
            'specialization': request.form.get('specialization', '').strip(),
            'license_no': request.form.get('license_no', '').strip(),
            'department': request.form.get('department', '').strip(),
            'consultation_fee': fee,
            'available_days': request.form.get('available_days', '').strip(),
            'phone': request.form.get('phone', '').strip(),
        }

        db.users.insert_one({
            'username': username,
            'email': email,
            'password_hash': generate_password_hash(password),
            'role': 'Doctor',
            'is_active': True,
            'created_at': datetime.utcnow(),
            'doctor_profile': profile_data
        })
        flash('Doctor added successfully!', 'success')
        return redirect(url_for('doctors.list_doctors'))
    return render_template('doctors/form.html', doctor=None)

@doctors_bp.route('/<string:did>/edit', methods=['GET', 'POST'])
@login_required
@role_required('Admin')
def edit_doctor(did):
    doc, db = _get_doctor_or_404(did)
    doctor = DoctorDoc(doc)

    if request.method == 'POST':
        fee_str = request.form.get('consultation_fee', '0')
        fee = float(fee_str) if fee_str else 0.0

        profile_data = {
            'specialization': request.form.get('specialization', '').strip(),
            'license_no': request.form.get('license_no', '').strip(),
            'department': request.form.get('department', '').strip(),
            'consultation_fee': fee,
            'available_days': request.form.get('available_days', '').strip(),
            'phone': request.form.get('phone', '').strip(),
        }

        db.users.update_one({'_id': oid(did)}, {'$set': {
            'email': request.form.get('email', '').strip(),
            'doctor_profile': profile_data
        }})
        flash('Doctor updated!', 'success')
        return redirect(url_for('doctors.profile', did=did))

    return render_template('doctors/form.html', doctor=doctor)

@doctors_bp.route('/<string:did>/delete', methods=['POST'])
@login_required
@role_required('Admin')
def delete_doctor(did):
    doc, db = _get_doctor_or_404(did)
    name = doc.get('username', '')
    db.users.delete_one({'_id': oid(did)})
    flash(f'Doctor {name} deleted.', 'warning')
    return redirect(url_for('doctors.list_doctors'))
