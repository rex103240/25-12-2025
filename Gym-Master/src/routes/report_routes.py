from flask import render_template
from flask_login import login_required
from datetime import date, datetime, timedelta
from sqlalchemy import func
from dateutil.relativedelta import relativedelta
from . import reports
from src.models import db, Member, Plan, Transaction, Attendance

@reports.route('/')
@login_required
def analytics():
    today = date.today()
    current_month_start = today.replace(day=1)
    
    # 1. KPI CARDS DATA
    # New Joinees this month
    new_members_count = Member.query.filter(Member.join_date >= current_month_start).count()
    
    # Renewals this month
    renewals_count = Transaction.query.filter(
        Transaction.date >= current_month_start,
        Transaction.transaction_type == 'Renewal'
    ).count()
    
    # Dropouts (Expired recently and Inactive)
    dropouts_count = Member.query.filter(
        Member.expiry_date >= (today - timedelta(days=30)),
        Member.expiry_date < today,
        Member.status == 'Inactive'
    ).count()
    
    # Attendance Rate (Unique attendees this month vs Total Active Members)
    total_active = Member.query.filter_by(status='Active').count()
    unique_attendees = db.session.query(func.count(func.distinct(Attendance.member_id))).filter(
        Attendance.timestamp >= current_month_start
    ).scalar() or 0
    
    avg_attendance = 0
    if total_active > 0:
        avg_attendance = round((unique_attendees / total_active) * 100)

    # 2. CHART DATA: 6-MONTH REVENUE TREND
    monthly_trends = []
    # Loop last 6 months
    for i in range(5, -1, -1):
        date_cursor = today - relativedelta(months=i)
        start_date = date_cursor.replace(day=1)
        end_date = (start_date + relativedelta(months=1)) - timedelta(days=1)
        
        month_revenue = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.date >= start_date,
            Transaction.date <= end_date
        ).scalar() or 0
        
        monthly_trends.append({
            'month': start_date.strftime('%b'), # e.g., "Jan"
            'revenue': month_revenue
        })

    # 3. CHART DATA: PLAN DISTRIBUTION
    # Query returns list of tuples: [('Gold', 10), ('Silver', 5)]
    plan_dist_query = db.session.query(Plan.name, func.count(Member.id))\
        .join(Member).filter(Member.status=='Active')\
        .group_by(Plan.name).all()
        
    # Convert to list of dicts for easier JS handling
    plan_distribution = [{'name': p[0], 'count': p[1]} for p in plan_dist_query]

    return render_template('reports.html',
        active_page='reports',
        new_members_count=new_members_count,
        renewals_count=renewals_count,
        dropouts_count=dropouts_count,
        avg_attendance=avg_attendance,
        monthly_trends=monthly_trends,
        plan_distribution=plan_distribution
    )