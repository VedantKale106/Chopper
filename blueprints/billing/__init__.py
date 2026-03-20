from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from database.db import get_db, BillDoc, PatientDoc, ServiceDoc, UserProxy, oid
from blueprints.auth import role_required
from datetime import datetime

billing_bp = Blueprint('billing', __name__, url_prefix='/billing')

def _get_bill_or_404(bid):
    db = get_db()
    doc = db.bills.find_one({'_id': oid(bid)})
    if not doc:
        abort(404)
    return doc, db

@billing_bp.route('/')
@login_required
def list_bills():
    db = get_db()
    status_filter = request.args.get('status', '').strip()
    search = request.args.get('q', '').strip()

    query = {}
    if status_filter:
        query['status'] = status_filter
        
    raw_bills = list(db.bills.find(query).sort('created_at', -1))
    
    p_ids = list({b['patient_id'] for b in raw_bills})
    patients_map = {p['_id']: PatientDoc(p) for p in db.patients.find({'_id': {'$in': p_ids}})}
    
    bills = []
    for b in raw_bills:
        pat = patients_map.get(b['patient_id'])
        bill_obj = BillDoc(b, patient_doc=pat)
        
        if search:
            search_lower = search.lower()
            if (search_lower not in bill_obj.bill_number.lower() and 
                (not pat or search_lower not in pat.full_name.lower())):
                continue
                
        bills.append(bill_obj)

    return render_template('billing/list.html', bills=bills, status_filter=status_filter, search=search)

@billing_bp.route('/<string:bid>/receipt')
@login_required
def receipt(bid):
    doc, db = _get_bill_or_404(bid)
    
    pat_doc = db.patients.find_one({'_id': doc.get('patient_id')})
    pat = PatientDoc(pat_doc) if pat_doc else None
    
    user_doc = db.users.find_one({'_id': doc.get('created_by')})
    creator = UserProxy(user_doc) if user_doc else None

    # Fetch services for items
    s_ids = [oid(i.get('service_id')) for i in doc.get('items', []) if i.get('service_id')]
    services_map = {str(s['_id']): ServiceDoc(s) for s in db.services.find({'_id': {'$in': s_ids}})}
    
    bill = BillDoc(doc, patient_doc=pat, created_by_user_doc=creator, services_map=services_map)
    
    return render_template('billing/receipt.html', bill=bill)

@billing_bp.route('/new', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'Receptionist')
def new_bill():
    db = get_db()
    if request.method == 'POST':
        patient_id = oid(request.form.get('patient_id'))
        due_str = request.form.get('due_date')
        due_date = datetime.strptime(due_str, '%Y-%m-%d') if due_str else datetime.utcnow()
        discount = float(request.form.get('discount', 0.0) or 0.0)
        notes = request.form.get('notes', '').strip()

        descriptions = request.form.getlist('description[]')
        quantities = request.form.getlist('quantity[]')
        unit_prices = request.form.getlist('unit_price[]')
        service_ids = request.form.getlist('service_id[]')

        items = []
        for i in range(len(descriptions)):
            desc = descriptions[i].strip()
            if not desc:
                continue
            qty = int(quantities[i]) if i < len(quantities) else 1
            price = float(unit_prices[i]) if i < len(unit_prices) else 0.0
            sid_str = service_ids[i] if i < len(service_ids) else ""
            sid = oid(sid_str) if sid_str else None
            
            items.append({
                'service_id': sid,
                'description': desc,
                'quantity': qty,
                'unit_price': price
            })

        count = db.bills.count_documents({}) + 1
        b_num = f'BILL-{count:04d}'
        while db.bills.find_one({'bill_number': b_num}):
            count += 1
            b_num = f'BILL-{count:04d}'

        db.bills.insert_one({
            'bill_number': b_num,
            'patient_id': patient_id,
            'created_by': oid(current_user.id),
            'created_at': datetime.utcnow(),
            'due_date': due_date,
            'status': 'Pending',
            'discount': discount,
            'notes': notes,
            'items': items,
            'payments': []
        })

        flash('Bill created successfully!', 'success')
        return redirect(url_for('billing.list_bills'))

    patients = [PatientDoc(p) for p in db.patients.find().sort('first_name', 1)]
    services = [ServiceDoc(s) for s in db.services.find({'is_active': True}).sort('name', 1)]
    return render_template('billing/form.html', bill=None, patients=patients, services=services)

@billing_bp.route('/<string:bid>/edit', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'Receptionist')
def edit_bill(bid):
    doc, db = _get_bill_or_404(bid)
    
    if request.method == 'POST':
        patient_id = oid(request.form.get('patient_id'))
        due_str = request.form.get('due_date')
        due_date = datetime.strptime(due_str, '%Y-%m-%d') if due_str else None
        discount = float(request.form.get('discount', 0.0) or 0.0)
        status = request.form.get('status', 'Pending')
        notes = request.form.get('notes', '').strip()

        descriptions = request.form.getlist('description[]')
        quantities = request.form.getlist('quantity[]')
        unit_prices = request.form.getlist('unit_price[]')
        service_ids = request.form.getlist('service_id[]')

        items = []
        for i in range(len(descriptions)):
            desc = descriptions[i].strip()
            if not desc:
                continue
            qty = int(quantities[i]) if i < len(quantities) else 1
            price = float(unit_prices[i]) if i < len(unit_prices) else 0.0
            sid_str = service_ids[i] if i < len(service_ids) else ""
            sid = oid(sid_str) if sid_str else None
            
            items.append({
                'service_id': sid,
                'description': desc,
                'quantity': qty,
                'unit_price': price
            })

        db.bills.update_one({'_id': oid(bid)}, {'$set': {
            'patient_id': patient_id,
            'due_date': due_date,
            'status': status,
            'discount': discount,
            'notes': notes,
            'items': items
        }})

        flash('Bill updated.', 'success')
        return redirect(url_for('billing.receipt', bid=bid))

    # For GET request
    pat_doc = db.patients.find_one({'_id': doc.get('patient_id')})
    pat = PatientDoc(pat_doc) if pat_doc else None
    
    s_ids = [oid(i.get('service_id')) for i in doc.get('items', []) if i.get('service_id')]
    services_map = {str(s['_id']): ServiceDoc(s) for s in db.services.find({'_id': {'$in': s_ids}})}
    bill = BillDoc(doc, patient_doc=pat, services_map=services_map)
    
    patients = [PatientDoc(p) for p in db.patients.find().sort('first_name', 1)]
    services = [ServiceDoc(s) for s in db.services.find({'is_active': True}).sort('name', 1)]
    
    return render_template('billing/form.html', bill=bill, patients=patients, services=services)

@billing_bp.route('/<string:bid>/pay', methods=['POST'])
@login_required
@role_required('Admin', 'Receptionist')
def record_payment(bid):
    doc, db = _get_bill_or_404(bid)
    
    amount = float(request.form.get('amount', 0.0))
    method = request.form.get('method', 'Cash')
    reference = request.form.get('reference', '').strip()

    if amount <= 0:
        flash('Invalid payment amount.', 'danger')
        return redirect(url_for('billing.receipt', bid=bid))

    payment = {
        'amount': amount,
        'method': method,
        'reference': reference,
        'paid_at': datetime.utcnow()
    }

    # Atomically push payment
    db.bills.update_one({'_id': oid(bid)}, {'$push': {'payments': payment}})
    
    # Recalculate status
    updated_doc = db.bills.find_one({'_id': oid(bid)})
    bill = BillDoc(updated_doc)
    
    new_status = 'Partial'
    if bill.balance_due <= 0:
        new_status = 'Paid'
        
    if new_status != bill.status:
        db.bills.update_one({'_id': oid(bid)}, {'$set': {'status': new_status}})

    flash(f'Payment of ${amount:.2f} recorded.', 'success')
    return redirect(url_for('billing.receipt', bid=bid))

@billing_bp.route('/<string:bid>/delete', methods=['POST'])
@login_required
@role_required('Admin')
def delete_bill(bid):
    doc, db = _get_bill_or_404(bid)
    db.bills.delete_one({'_id': oid(bid)})
    flash(f"Bill {doc.get('bill_number')} deleted.", 'warning')
    return redirect(url_for('billing.list_bills'))
