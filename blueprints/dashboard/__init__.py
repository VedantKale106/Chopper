from flask import Blueprint, render_template
from flask_login import login_required
from database.db import get_db, PatientDoc, AppointmentDoc, PatientDoc
from datetime import datetime, date

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/')


@dashboard_bp.route('/')
@login_required
def index():
    db = get_db()
    today = date.today()
    t_start = datetime.combine(today, datetime.min.time())
    t_end   = datetime.combine(today, datetime.max.time())

    stats = {
        'total_patients':      db.patients.count_documents({}),
        'total_doctors':       db.users.count_documents({'role': 'Doctor'}),
        'todays_appointments': db.appointments.count_documents({
            'scheduled_at': {'$gte': t_start, '$lte': t_end}
        }),
        'pending_bills':       db.bills.count_documents({'status': 'Pending'}),
    }

    # Recent appointments (last 8) with patient + doctor lookup
    raw_apts = list(db.appointments.find().sort('scheduled_at', -1).limit(8))
    # Batch-fetch patients and doctors
    p_ids = list({a['patient_id'] for a in raw_apts})
    d_ids = list({a['doctor_id'] for a in raw_apts})
    patients_map = {p['_id']: PatientDoc(p) for p in db.patients.find({'_id': {'$in': p_ids}})}
    doctors_map  = {u['_id']: u for u in db.users.find({'_id': {'$in': d_ids}})}

    from database.db import DoctorDoc
    recent_appointments = []
    for a in raw_apts:
        pat = patients_map.get(a['patient_id'])
        doc_user = doctors_map.get(a['doctor_id'])
        doc = DoctorDoc(doc_user) if doc_user else None
        recent_appointments.append(AppointmentDoc(a, patient_doc=pat, doctor_doc=doc))

    # Recent patients (last 5)
    recent_patients = [PatientDoc(p) for p in db.patients.find().sort('created_at', -1).limit(5)]

    return render_template('dashboard/index.html',
                           stats=stats,
                           recent_appointments=recent_appointments,
                           recent_patients=recent_patients,
                           today=today)
