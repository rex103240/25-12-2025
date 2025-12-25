from flask import render_template, request, redirect, url_for, flash, send_file, current_app
from flask_login import login_required
from datetime import date, datetime, timedelta
from . import members
from src.models import db, Member, Plan, Transaction, Measurement, Attendance
from src.utils.helpers import send_telegram_alert, generate_invoice_number, allowed_file
from src.utils.pdf_generator import generate_invoice_pdf, generate_member_card_pdf
import os
import random

@members.route('/')
@login_required
def list_members():
    all_members = db.session.query(Member, Plan).outerjoin(Plan).order_by(Member.id.desc()).all()
    plans = Plan.query.filter_by(is_active=True).all()
    
    today = date.today() 
    
    members_list = []
    for member, plan in all_members:
        # Calculate Days Left
        days_left = 999 # Default for no expiry
        if member.expiry_date:
            days_left = (member.expiry_date - today).days
            
        members_list.append({
            'id': member.id,
            'name': member.name,
            'phone': member.phone,
            'email': member.email,
            'plan_name': plan.name if plan else 'No Plan',
            'plan_price': member.plan_price_at_join or (plan.price if plan else 0),
            'join_date': member.join_date,
            'expiry_date': member.expiry_date,
            'status': member.status,
            'photo_path': member.photo_path,
            'days_left': days_left  # <--- WE ADDED THIS
             })
    
    return render_template('members.html',
        active_page='members',
        members=members_list,
        plans=plans
    )

@members.route('/new', methods=['GET', 'POST'])
@login_required
def new_member():
    if request.method == 'POST':
        # REMOVED: Manual ID generation logic (unsafe)
        
        # Handle Photo Upload
        photo_filename = None
        # We process the file first, but we need an ID for the filename.
        # Strategy: Use a timestamp + random hash instead of ID for filename to avoid needing the ID before commit.
        if 'photo' in request.files:
            file = request.files['photo']
            if file and allowed_file(file.filename):
                import secrets
                token = secrets.token_hex(8)
                photo_filename = f"member_{token}.jpg"
                upload_path = os.path.join(current_app.static_folder, 'uploads', 'members')
                os.makedirs(upload_path, exist_ok=True)
                file.save(os.path.join(upload_path, photo_filename))

        plan = Plan.query.get(request.form['plan_id'])
        join_date = datetime.strptime(request.form['join_date'], '%Y-%m-%d').date()
        
        # FIX: Do not pass 'id'. Let Database handle it.
        member = Member(
            name=request.form['name'],
            phone=request.form['phone'],
            email=request.form.get('email'),
            address=request.form.get('address'),
            gender=request.form.get('gender'),
            plan_id=plan.id,
            plan_price_at_join=plan.price,
            join_date=join_date,
            expiry_date=join_date + timedelta(days=plan.duration_days),
            emergency_contact_name=request.form.get('emergency_name'),
            emergency_contact_phone=request.form.get('emergency_phone'),
            emergency_contact_relation=request.form.get('emergency_relation'),
            notes=request.form.get('notes'),
            photo_path=photo_filename
        )
        
        if request.form.get('date_of_birth'):
            member.date_of_birth = datetime.strptime(request.form['date_of_birth'], '%Y-%m-%d').date()
        
        db.session.add(member)
        db.session.flush() # This generates the member.id without committing yet
        
        # Create Transaction
        transaction = Transaction(
            member_id=member.id, # Now we have the safe Auto-ID
            plan_id=plan.id,
            amount=plan.price,
            date=join_date, 
            payment_method=request.form.get('payment_method', 'Cash'),
            transaction_type='New Membership',
            invoice_number=generate_invoice_number()
        )
        db.session.add(transaction)
        db.session.commit()
        
        flash(f'Member {member.name} added successfully!', 'success')
        return redirect(url_for('members.list_members'))
    
    # GET request
    plans = Plan.query.filter_by(is_active=True).all()
    return render_template('new_member.html', plans=plans)

@members.route('/view/<int:id>')
@login_required
def view_member(id):
    member = Member.query.get_or_404(id)
    plan = Plan.query.get(member.plan_id) if member.plan_id else None
    
    # ADD THIS LINE: Fetch all active plans for the renewal dropdown
    all_plans = Plan.query.filter_by(is_active=True).all()
    
    measurements = Measurement.query.filter_by(member_id=id).order_by(Measurement.date.desc()).limit(10).all()
    recent_attendance = Attendance.query.filter_by(member_id=id).order_by(Attendance.timestamp.desc()).limit(20).all()
    transactions = Transaction.query.filter_by(member_id=id).order_by(Transaction.date.desc()).all()
    
    return render_template('view_member.html',
        active_page='members',
        member=member,
        now=datetime.now,
        plan=plan,
        plans=all_plans, # <--- PASS THIS VARIABLE
        measurements=measurements,
        recent_attendance=recent_attendance,
        transactions=transactions
    )

@members.route('/edit/<int:id>', methods=['POST'])
@login_required
def edit_member(id):
    member = Member.query.get_or_404(id)
    
    member.name = request.form['name']
    member.phone = request.form['phone']
    member.email = request.form.get('email')
    member.status = request.form.get('status', 'Active')
    
    if request.form.get('join_date'):
        member.join_date = datetime.strptime(request.form['join_date'], '%Y-%m-%d').date()
    
    if request.form.get('address'):
        member.address = request.form['address']
    
    if request.form.get('emergency_name'):
        member.emergency_contact_name = request.form['emergency_name']
        member.emergency_contact_phone = request.form.get('emergency_phone')
        member.emergency_contact_relation = request.form.get('emergency_relation')
    
    db.session.commit()
    flash(f'Member {member.name} updated successfully!', 'success')
    return redirect(url_for('members.list_members'))

@members.route('/renew/<int:id>', methods=['POST'])
@login_required
def renew_member(id):
    member = Member.query.get_or_404(id)
    plan = Plan.query.get(request.form['plan_id'])
    
    today = date.today()
    if member.expiry_date and member.expiry_date > today:
        new_expiry = member.expiry_date + timedelta(days=plan.duration_days)
    else:
        new_expiry = today + timedelta(days=plan.duration_days)
    
    member.plan_id = plan.id
    member.plan_price_at_join = plan.price
    member.expiry_date = new_expiry
    member.status = 'Active'
    
    invoice_number = generate_invoice_number()
    transaction = Transaction(
        member_id=id,
        plan_id=plan.id,
        amount=plan.price,
        payment_method=request.form.get('payment_method', 'Cash'),
        transaction_type='Renewal',
        invoice_number=invoice_number
    )
    db.session.add(transaction)
    
    db.session.commit()
    
    send_telegram_alert(f"🔄 **RENEWAL**\n{member.name}\nNew Plan: {plan.name}\nValid Till: {new_expiry.strftime('%d-%m-%Y')}")
    
    flash(f'Membership renewed for {member.name}!', 'success')
    return redirect(url_for('members.list_members'))

@members.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete_member(id):
    member = Member.query.get_or_404(id)
    name = member.name
    
    Attendance.query.filter_by(member_id=id).delete()
    Measurement.query.filter_by(member_id=id).delete()
    Transaction.query.filter_by(member_id=id).delete()
    
    db.session.delete(member)
    db.session.commit()
    
    flash(f'Member {name} deleted permanently.', 'success')
    return redirect(url_for('members.list_members'))

@members.route('/add-measurement/<int:id>', methods=['POST'])
@login_required
def add_measurement(id):
    member = Member.query.get_or_404(id)
    
    measurement = Measurement(
        member_id=id,
        weight=float(request.form['weight']) if request.form.get('weight') else None,
        height=float(request.form['height']) if request.form.get('height') else None,
        chest=float(request.form['chest']) if request.form.get('chest') else None,
        waist=float(request.form['waist']) if request.form.get('waist') else None,
        hips=float(request.form['hips']) if request.form.get('hips') else None,
        biceps=float(request.form['biceps']) if request.form.get('biceps') else None,
        thighs=float(request.form['thighs']) if request.form.get('thighs') else None,
        body_fat=float(request.form['body_fat']) if request.form.get('body_fat') else None,
        notes=request.form.get('notes')
    )
    
    db.session.add(measurement)
    db.session.commit()
    
    flash('Measurement recorded!', 'success')
    return redirect(url_for('members.view_member', id=id))

# --- REPLACE THE BOTTOM OF member_routes.py WITH THIS ---

@members.route('/invoice/<int:transaction_id>')
@login_required
def download_invoice(transaction_id):
    transaction = Transaction.query.get_or_404(transaction_id)
    member = Member.query.get(transaction.member_id)
    plan = Plan.query.get(transaction.plan_id)
    
    # Renders the beautiful HTML template instead of a raw PDF
    return render_template('invoice.html',
        transaction=transaction,
        member=member,
        plan=plan
    )

@members.route('/card/<int:id>')
@login_required
def download_card(id):
    member = Member.query.get_or_404(id)
    plan = Plan.query.get(member.plan_id)
    
    # Renders the digital ID card template
    return render_template('id_card.html',
        member=member,
        plan=plan
    )

@members.route('/export')
@login_required
def export_members():
    import csv
    import io
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    writer.writerow(['ID', 'Name', 'Phone', 'Email', 'Plan', 'Join Date', 'Expiry Date', 'Status'])
    
    members_data = db.session.query(Member, Plan).outerjoin(Plan).all()
    for member, plan in members_data:
        writer.writerow([
            member.id,
            member.name,
            member.phone,
            member.email,
            plan.name if plan else 'N/A',
            member.join_date.strftime('%d-%m-%Y') if member.join_date else '',
            member.expiry_date.strftime('%d-%m-%Y') if member.expiry_date else '',
            member.status
        ])
    
    output.seek(0)
    
    from flask import Response
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename=members_export_{date.today().strftime("%Y%m%d")}.csv'}
    )
# --- PASTE THIS AT THE BOTTOM OF src/routes/member_routes.py ---

@members.route('/toggle-status/<int:id>', methods=['POST'])
@login_required
def toggle_status(id):
    member = Member.query.get_or_404(id)
    
    if member.status == 'Active':
        member.status = 'Inactive'
        flash(f'Blocked access for {member.name}.', 'error')
    else:
        member.status = 'Active'
        flash(f'Re-activated access for {member.name}.', 'success')
        
    db.session.commit()
    return redirect(url_for('members.list_members'))
