from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required
from datetime import date, datetime
from . import staff
from src.models import db, Staff, Expense
from src.utils.helpers import admin_required

@staff.route('/')
@login_required
def list_staff():
    all_staff = Staff.query.order_by(Staff.id.desc()).all()
    return render_template('staff.html',
        active_page='staff',
        staff=all_staff 
    ) # Note: Variable name matches 'staff.html' loop (staff, not staff_list)

@staff.route('/new', methods=['GET', 'POST'])
@login_required
@admin_required
def new_staff():
    if request.method == 'POST':
        staff_member = Staff(
            name=request.form['name'],
            phone=request.form['phone'],
            email=request.form.get('email'),
            role=request.form['role'],
            specialization=request.form.get('specialization'),
            salary=int(request.form.get('salary', 0)),
            address=request.form.get('address'),
            notes=request.form.get('notes')
        )
        if request.form.get('join_date'):
            staff_member.join_date = datetime.strptime(request.form['join_date'], '%Y-%m-%d').date()
        
        db.session.add(staff_member)
        db.session.commit()
        flash(f'Staff member {staff_member.name} added successfully.', 'success')
        return redirect(url_for('staff.list_staff'))
    return render_template('new_staff.html', active_page='staff')

# --- THIS WAS MISSING ---
@staff.route('/<int:id>')
@login_required
def view_staff(id):
    staff_member = Staff.query.get_or_404(id)
    # Find salary history from expenses
    salary_history = Expense.query.filter(
        Expense.category == 'Salary',
        Expense.description.contains(staff_member.name)
    ).order_by(Expense.date.desc()).all()
    
    return render_template('view_staff.html', 
                           staff=staff_member, 
                           salary_history=salary_history)

@staff.route('/pay_salary/<int:id>', methods=['POST'])
@login_required
@admin_required
def pay_salary(id):
    staff_member = Staff.query.get_or_404(id)
    if staff_member.salary <= 0:
        flash('This staff member has no salary set.', 'warning')
        return redirect(url_for('staff.view_staff', id=id))

    current_month_year = datetime.now().strftime('%B %Y')
    
    expense = Expense(
        category='Salary',
        amount=staff_member.salary,
        description=f"Salary: {staff_member.name} ({current_month_year})",
        date=date.today(),
        payment_method='Cash'
    )
    db.session.add(expense)
    db.session.commit()
    
    flash(f'Salary payment recorded for {staff_member.name}.', 'success')
    return redirect(url_for('staff.view_staff', id=id))

@staff.route('/edit/<int:id>', methods=['POST'])
@login_required
@admin_required
def edit_staff(id):
    staff_member = Staff.query.get_or_404(id)
    staff_member.name = request.form['name']
    staff_member.phone = request.form['phone']
    staff_member.role = request.form['role']
    staff_member.salary = int(request.form.get('salary', 0))
    
    db.session.commit()
    flash('Profile updated.', 'success')
    return redirect(url_for('staff.view_staff', id=id))

@staff.route('/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_staff(id):
    staff_member = Staff.query.get_or_404(id)
    db.session.delete(staff_member)
    db.session.commit()
    flash('Staff member deleted.', 'warning')
    return redirect(url_for('staff.list_staff'))

# ... (existing imports and routes)

@staff.route('/toggle-status/<int:id>', methods=['POST'])
@login_required
@admin_required
def toggle_status(id):
    staff_member = Staff.query.get_or_404(id)
    
    # Toggle logic
    if staff_member.status == 'Active':
        staff_member.status = 'Inactive'
        flash(f'{staff_member.name} has been deactivated.', 'warning')
    else:
        staff_member.status = 'Active'
        flash(f'{staff_member.name} is now active.', 'success')
        
    db.session.commit()
    return redirect(url_for('staff.list_staff'))