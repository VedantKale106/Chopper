"""
database/db.py
MongoDB connection + model wrapper classes.
Wrappers expose the same attribute interface as the old SQLAlchemy models
so that Jinja2 templates need minimal changes.
"""
from pymongo import MongoClient, ASCENDING
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from bson import ObjectId
from datetime import datetime

_db = None


# ── Connection ────────────────────────────────────────────────────────────────

def init_db(app):
    global _db
    client = MongoClient(app.config['MONGO_URI'])
    _db = client[app.config['MONGO_DBNAME']]
    # Indexes
    _db.patients.create_index([('patient_id', ASCENDING)], unique=True)
    _db.users.create_index([('username', ASCENDING)], unique=True)
    _db.users.create_index([('email', ASCENDING)], unique=True)
    _db.appointments.create_index([('appointment_id', ASCENDING)], unique=True)
    _db.bills.create_index([('bill_number', ASCENDING)], unique=True)
    return _db


def get_db():
    return _db


def oid(s):
    """Safely convert a string to ObjectId; returns None on failure."""
    try:
        return ObjectId(s)
    except Exception:
        return None


# ── Flask-Login User ──────────────────────────────────────────────────────────

class User(UserMixin):
    def __init__(self, doc):
        self._doc = doc

    def get_id(self):
        return str(self._doc['_id'])

    @property
    def id(self):
        return str(self._doc['_id'])

    @property
    def username(self):
        return self._doc.get('username', '')

    @property
    def email(self):
        return self._doc.get('email', '')

    @property
    def is_active(self):
        return self._doc.get('is_active', True)

    def get_role_name(self):
        return self._doc.get('role', '')

    def check_password(self, password):
        return check_password_hash(self._doc.get('password_hash', ''), password)

    @property
    def doctor_profile(self):
        """Returns a DoctorDoc if this user is a Doctor, else None."""
        if self._doc.get('role') == 'Doctor' and self._doc.get('doctor_profile'):
            return DoctorDoc(self._doc)
        return None

    def set_password(self, password):
        self._doc['password_hash'] = generate_password_hash(password)


# ── Proxy for nested user access (doctor.user.username) ──────────────────────

class UserProxy:
    def __init__(self, doc):
        self._doc = doc

    @property
    def username(self):
        return self._doc.get('username', '')

    @property
    def email(self):
        return self._doc.get('email', '')


# ── Patient ───────────────────────────────────────────────────────────────────

class PatientDoc:
    def __init__(self, doc):
        self._doc = doc
        self.appointments = []   # Populated by blueprint for profile view
        self.bills = []          # Populated by blueprint for profile view

    @property
    def id(self):
        return str(self._doc['_id'])

    @property
    def patient_id(self):
        return self._doc.get('patient_id', '')

    @property
    def first_name(self):
        return self._doc.get('first_name', '')

    @property
    def last_name(self):
        return self._doc.get('last_name', '')

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'

    @property
    def dob(self):
        val = self._doc.get('dob')
        if isinstance(val, datetime):
            return val.date()
        return val

    @property
    def gender(self):
        return self._doc.get('gender')

    @property
    def phone(self):
        return self._doc.get('phone')

    @property
    def email(self):
        return self._doc.get('email')

    @property
    def address(self):
        return self._doc.get('address')

    @property
    def blood_type(self):
        return self._doc.get('blood_type')

    @property
    def allergies(self):
        return self._doc.get('allergies')

    @property
    def emergency_contact(self):
        return self._doc.get('emergency_contact')

    @property
    def emergency_phone(self):
        return self._doc.get('emergency_phone')

    @property
    def created_at(self):
        return self._doc.get('created_at', datetime.utcnow())


# ── Doctor (user doc with embedded doctor_profile) ────────────────────────────

class DoctorDoc:
    def __init__(self, doc):
        self._doc = doc
        self._profile = doc.get('doctor_profile', {})
        self.user = UserProxy(doc)
        self.appointments = []   # Populated by blueprint for profile view

    @property
    def id(self):
        return str(self._doc['_id'])

    @property
    def full_name(self):
        return self._doc.get('username', '')

    @property
    def specialization(self):
        return self._profile.get('specialization')

    @property
    def license_no(self):
        return self._profile.get('license_no')

    @property
    def department(self):
        return self._profile.get('department')

    @property
    def consultation_fee(self):
        return float(self._profile.get('consultation_fee', 0.0))

    @property
    def available_days(self):
        return self._profile.get('available_days')

    @property
    def phone(self):
        return self._profile.get('phone')


# ── Appointment ───────────────────────────────────────────────────────────────

class AppointmentDoc:
    def __init__(self, doc, patient_doc=None, doctor_doc=None):
        self._doc = doc
        self.patient = patient_doc
        self.doctor = doctor_doc

    @property
    def id(self):
        return str(self._doc['_id'])

    @property
    def appointment_id(self):
        return self._doc.get('appointment_id', '')

    @property
    def patient_id(self):
        return str(self._doc.get('patient_id', ''))

    @property
    def doctor_id(self):
        return str(self._doc.get('doctor_id', ''))

    @property
    def scheduled_at(self):
        return self._doc.get('scheduled_at')

    @property
    def status(self):
        return self._doc.get('status', 'Scheduled')

    @property
    def reason(self):
        return self._doc.get('reason', '')

    @property
    def notes(self):
        return self._doc.get('notes', '')

    @property
    def created_at(self):
        return self._doc.get('created_at', datetime.utcnow())


# ── Service ───────────────────────────────────────────────────────────────────

class ServiceDoc:
    def __init__(self, doc):
        self._doc = doc

    @property
    def id(self):
        return str(self._doc['_id'])

    @property
    def name(self):
        return self._doc.get('name', '')

    @property
    def category(self):
        return self._doc.get('category')

    @property
    def description(self):
        return self._doc.get('description')

    @property
    def default_price(self):
        return float(self._doc.get('default_price', 0.0))

    @property
    def is_active(self):
        return self._doc.get('is_active', True)


# ── Bill + embedded sub-docs ───────────────────────────────────────────────────

class BillItemDoc:
    def __init__(self, item_dict, service_doc=None):
        self._item = item_dict
        self.service = service_doc   # ServiceDoc or None

    @property
    def service_id(self):
        sid = self._item.get('service_id')
        return str(sid) if sid else ''

    @property
    def description(self):
        return self._item.get('description', '')

    @property
    def quantity(self):
        return int(self._item.get('quantity', 1))

    @property
    def unit_price(self):
        return float(self._item.get('unit_price', 0.0))

    @property
    def subtotal(self):
        return self.quantity * self.unit_price


class PaymentDoc:
    def __init__(self, pay_dict):
        self._pay = pay_dict

    @property
    def amount(self):
        return float(self._pay.get('amount', 0.0))

    @property
    def method(self):
        return self._pay.get('method', 'Cash')

    @property
    def paid_at(self):
        return self._pay.get('paid_at', datetime.utcnow())

    @property
    def reference(self):
        return self._pay.get('reference', '')

    @property
    def notes(self):
        return self._pay.get('notes', '')


class BillDoc:
    def __init__(self, doc, patient_doc=None, created_by_user_doc=None, services_map=None):
        self._doc = doc
        self.patient = patient_doc
        self.created_by_user = created_by_user_doc
        sm = services_map or {}
        self.items = [
            BillItemDoc(item, sm.get(str(item.get('service_id', ''))))
            for item in doc.get('items', [])
        ]
        self.payments = [PaymentDoc(p) for p in doc.get('payments', [])]

    @property
    def id(self):
        return str(self._doc['_id'])

    @property
    def bill_number(self):
        return self._doc.get('bill_number', '')

    @property
    def patient_id(self):
        return str(self._doc.get('patient_id', ''))

    @property
    def created_by(self):
        return str(self._doc.get('created_by', ''))

    @property
    def created_at(self):
        return self._doc.get('created_at', datetime.utcnow())

    @property
    def due_date(self):
        val = self._doc.get('due_date')
        if isinstance(val, datetime):
            return val.date()
        return val

    @property
    def status(self):
        return self._doc.get('status', 'Pending')

    @property
    def notes(self):
        return self._doc.get('notes', '')

    @property
    def discount(self):
        return float(self._doc.get('discount', 0.0))

    @property
    def subtotal(self):
        return sum(item.subtotal for item in self.items)

    @property
    def total(self):
        return max(0.0, self.subtotal - self.discount)

    @property
    def amount_paid(self):
        return sum(p.amount for p in self.payments)

    @property
    def balance_due(self):
        return max(0.0, self.total - self.amount_paid)
