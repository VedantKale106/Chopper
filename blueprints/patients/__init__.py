from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from database.db import get_db, PatientDoc, AppointmentDoc, BillDoc, DoctorDoc, oid
from blueprints.auth import role_required
from datetime import datetime

patients_bp = Blueprint('patients', __name__, url_prefix='/patients')


def _get_patient_or_404(pid):
    db = get_db()
    doc = db.patients.find_one({'_id': oid(pid)})
    if not doc:
        abort(404)
    return doc, db


@patients_bp.route('/')
@login_required
def list_patients():
    db = get_db()
    search = request.args.get('q', '').strip()
    query = {}
    if search:
        query = {'$or': [
            {'first_name': {'$regex': search, '$options': 'i'}},
            {'last_name':  {'$regex': search, '$options': 'i'}},
            {'phone':      {'$regex': search, '$options': 'i'}},
            {'patient_id': {'$regex': search, '$options': 'i'}},
        ]}
    patients = [PatientDoc(p) for p in db.patients.find(query).sort('created_at', -1)]
    return render_template('patients/list.html', patients=patients, search=search)


@patients_bp.route('/<string:pid>')
@login_required
def profile(pid):
    doc, db = _get_patient_or_404(pid)
    patient = PatientDoc(doc)

    # Fetch appointments for this patient
    raw_apts = list(db.appointments.find({'patient_id': oid(pid)}).sort('scheduled_at', -1))
    d_ids = list({a['doctor_id'] for a in raw_apts})
    doctors_map = {u['_id']: DoctorDoc(u) for u in db.users.find({'_id': {'$in': d_ids}})}
    patient.appointments = [
        AppointmentDoc(a, patient_doc=patient, doctor_doc=doctors_map.get(a['doctor_id']))
        for a in raw_apts
    ]

    # Fetch bills for this patient (list of BillDoc, no items needed for profile)
    raw_bills = list(db.bills.find({'patient_id': oid(pid)}).sort('created_at', -1))
    patient.bills = [BillDoc(b) for b in raw_bills]

    return render_template('patients/profile.html', patient=patient)


@patients_bp.route('/new', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'Receptionist')
def new_patient():
    if request.method == 'POST':
        db = get_db()
        count = db.patients.count_documents({}) + 1
        pid_str = f'PAT-{count:03d}'
        while db.patients.find_one({'patient_id': pid_str}):
            count += 1
            pid_str = f'PAT-{count:03d}'

        dob_s = request.form.get('dob')
        dob_dt = datetime.strptime(dob_s, '%Y-%m-%d') if dob_s else None

        db.patients.insert_one({
            'patient_id':        pid_str,
            'first_name':        request.form.get('first_name', '').strip(),
            'last_name':         request.form.get('last_name', '').strip(),
            'dob':               dob_dt,
            'gender':            request.form.get('gender'),
            'phone':             request.form.get('phone', '').strip(),
            'email':             request.form.get('email', '').strip(),
            'address':           request.form.get('address', '').strip(),
            'blood_type':        request.form.get('blood_type'),
            'allergies':         request.form.get('allergies', '').strip(),
            'emergency_contact': request.form.get('emergency_contact', '').strip(),
            'emergency_phone':   request.form.get('emergency_phone', '').strip(),
            'created_at':        datetime.utcnow(),
        })
        flash('Patient registered successfully!', 'success')
        return redirect(url_for('patients.list_patients'))

    return render_template('patients/form.html', patient=None)


@patients_bp.route('/<string:pid>/edit', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'Receptionist')
def edit_patient(pid):
    doc, db = _get_patient_or_404(pid)
    patient = PatientDoc(doc)

    if request.method == 'POST':
        dob_s = request.form.get('dob')
        dob_dt = datetime.strptime(dob_s, '%Y-%m-%d') if dob_s else None

        db.patients.update_one({'_id': oid(pid)}, {'$set': {
            'first_name':        request.form.get('first_name', '').strip(),
            'last_name':         request.form.get('last_name', '').strip(),
            'dob':               dob_dt,
            'gender':            request.form.get('gender'),
            'phone':             request.form.get('phone', '').strip(),
            'email':             request.form.get('email', '').strip(),
            'address':           request.form.get('address', '').strip(),
            'blood_type':        request.form.get('blood_type'),
            'allergies':         request.form.get('allergies', '').strip(),
            'emergency_contact': request.form.get('emergency_contact', '').strip(),
            'emergency_phone':   request.form.get('emergency_phone', '').strip(),
        }})
        flash('Patient updated!', 'success')
        return redirect(url_for('patients.profile', pid=pid))

    return render_template('patients/form.html', patient=patient)


@patients_bp.route('/<string:pid>/delete', methods=['POST'])
@login_required
@role_required('Admin')
def delete_patient(pid):
    doc, db = _get_patient_or_404(pid)
    name = f"{doc['first_name']} {doc['last_name']}"
    db.patients.delete_one({'_id': oid(pid)})
    flash(f'Patient {name} deleted.', 'warning')
    return redirect(url_for('patients.list_patients'))
