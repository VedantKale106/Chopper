from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from database.db import get_db, AppointmentDoc, PatientDoc, DoctorDoc, oid
from blueprints.auth import role_required
from datetime import datetime

appointments_bp = Blueprint('appointments', __name__, url_prefix='/appointments')

def _get_appointment_or_404(aid):
    db = get_db()
    doc = db.appointments.find_one({'_id': oid(aid)})
    if not doc:
        abort(404)
    return doc, db

@appointments_bp.route('/')
@login_required
def list_appointments():
    db = get_db()
    status_filter = request.args.get('status', '').strip()
    doctor_filter = request.args.get('doctor_id', '').strip()
    
    query = {}
    if status_filter:
        query['status'] = status_filter
        
    if current_user.get_role_name() == 'Doctor':
        query['doctor_id'] = oid(current_user.id)
    elif doctor_filter:
        query['doctor_id'] = oid(doctor_filter)

    raw_apts = list(db.appointments.find(query).sort('scheduled_at', -1))
    
    p_ids = list({a['patient_id'] for a in raw_apts})
    d_ids = list({a['doctor_id'] for a in raw_apts})
    patients_map = {p['_id']: PatientDoc(p) for p in db.patients.find({'_id': {'$in': p_ids}})}
    doctors_map = {u['_id']: DoctorDoc(u) for u in db.users.find({'_id': {'$in': d_ids}})}

    appointments = []
    for a in raw_apts:
        pat = patients_map.get(a['patient_id'])
        doc = doctors_map.get(a['doctor_id'])
        appointments.append(AppointmentDoc(a, patient_doc=pat, doctor_doc=doc))

    all_doctors = [DoctorDoc(u) for u in db.users.find({'role': 'Doctor'}).sort('username', 1)]
    return render_template('appointments/list.html', 
                         appointments=appointments, 
                         doctors=all_doctors,
                         status_filter=status_filter,
                         doctor_filter=doctor_filter)

@appointments_bp.route('/new', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'Receptionist', 'Nurse')
def new_appointment():
    db = get_db()
    if request.method == 'POST':
        sat_str = request.form.get('scheduled_at')
        sat_dt = datetime.strptime(sat_str, '%Y-%m-%dT%H:%M') if sat_str else datetime.utcnow()
        
        count = db.appointments.count_documents({}) + 1
        aid_str = f'APT-{count:04d}'
        while db.appointments.find_one({'appointment_id': aid_str}):
            count += 1
            aid_str = f'APT-{count:04d}'

        db.appointments.insert_one({
            'appointment_id': aid_str,
            'patient_id': oid(request.form.get('patient_id')),
            'doctor_id': oid(request.form.get('doctor_id')),
            'scheduled_at': sat_dt,
            'status': request.form.get('status', 'Scheduled'),
            'reason': request.form.get('reason', '').strip(),
            'notes': request.form.get('notes', '').strip(),
            'created_at': datetime.utcnow()
        })
        flash('Appointment booked successfully!', 'success')
        return redirect(url_for('appointments.list_appointments'))

    patients = [PatientDoc(p) for p in db.patients.find().sort('first_name', 1)]
    doctors = [DoctorDoc(u) for u in db.users.find({'role': 'Doctor'}).sort('username', 1)]
    preselect_p = request.args.get('patient_id', '')
    return render_template('appointments/form.html', appointment=None, patients=patients, doctors=doctors, preselect_p=preselect_p)

@appointments_bp.route('/<string:aid>/edit', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'Receptionist', 'Nurse')
def edit_appointment(aid):
    doc, db = _get_appointment_or_404(aid)
    apt = AppointmentDoc(doc)

    if request.method == 'POST':
        sat_str = request.form.get('scheduled_at')
        sat_dt = datetime.strptime(sat_str, '%Y-%m-%dT%H:%M') if sat_str else apt.scheduled_at

        db.appointments.update_one({'_id': oid(aid)}, {'$set': {
            'patient_id': oid(request.form.get('patient_id')),
            'doctor_id': oid(request.form.get('doctor_id')),
            'scheduled_at': sat_dt,
            'status': request.form.get('status', 'Scheduled'),
            'reason': request.form.get('reason', '').strip(),
            'notes': request.form.get('notes', '').strip(),
        }})
        flash('Appointment updated!', 'success')
        return redirect(url_for('appointments.list_appointments'))

    patients = [PatientDoc(p) for p in db.patients.find().sort('first_name', 1)]
    doctors = [DoctorDoc(u) for u in db.users.find({'role': 'Doctor'}).sort('username', 1)]
    return render_template('appointments/form.html', appointment=apt, patients=patients, doctors=doctors, preselect_p=str(apt.patient_id))

@appointments_bp.route('/<string:aid>/status/<string:status>', methods=['POST'])
@login_required
def update_status(aid, status):
    doc, db = _get_appointment_or_404(aid)
    if current_user.get_role_name() == 'Doctor' and str(doc.get('doctor_id', '')) != current_user.id:
        flash('You can only update your own appointments.', 'danger')
        return redirect(url_for('appointments.list_appointments'))
        
    db.appointments.update_one({'_id': oid(aid)}, {'$set': {'status': status}})
    flash(f'Appointment marked as {status}.', 'success')
    return redirect(url_for('appointments.list_appointments'))

@appointments_bp.route('/<string:aid>/delete', methods=['POST'])
@login_required
@role_required('Admin', 'Receptionist')
def delete_appointment(aid):
    doc, db = _get_appointment_or_404(aid)
    db.appointments.delete_one({'_id': oid(aid)})
    flash('Appointment deleted.', 'warning')
    return redirect(url_for('appointments.list_appointments'))
