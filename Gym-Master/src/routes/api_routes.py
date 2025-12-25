from flask import request, jsonify, current_app
from datetime import date, datetime
from functools import wraps
from . import api
from src.models import db, Member, Plan, Attendance
from src.utils.helpers import send_telegram_alert

def kiosk_token_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # We allow the token to be in headers or as a query param for flexibility
        token = request.headers.get('X-Kiosk-Secret') or request.args.get('token')
        expected_token = current_app.config.get('KIOSK_SECRET_TOKEN', '1212_IRON_SECRET')
        if token != expected_token:
            return jsonify({'success': False, 'message': 'Unauthorized Kiosk'}), 403
        return f(*args, **kwargs)
    return decorated_function

@api.route('/checkin', methods=['POST'])
@kiosk_token_required
def checkin():
    try:
        member_id = int(request.json.get('member_id'))
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': 'Please enter a valid ID'})
    
    member = Member.query.get(member_id)
    if not member:
        return jsonify({'success': False, 'message': 'ID Not Recognized'})
    
    if member.status != 'Active':
        return jsonify({'success': False, 'message': 'Access Denied: Account Inactive'})
    
    warning_msg = None
    days_left = 0
    if member.expiry_date:
        days_left = (member.expiry_date - date.today()).days
        
        # STRICT BLOCKING (3-day grace period)
        if days_left < -3:
             return jsonify({
                 'success': False, 
                 'message': f'Blocked: Overdue by {abs(days_left)} days. See Desk.'
             })
             
        # WARNING MESSAGES
        if days_left < 0:
            warning_msg = f"⚠ Overdue ({abs(days_left)}d)"
        elif days_left == 0:
            warning_msg = "⚠ Fees Due Today"
        elif days_left <= 5:
            warning_msg = f"Fees Due in {days_left}d"

    # PREVENT REPETITIVE TAPS (1-hour cooldown)
    one_hour_ago = datetime.now() - timedelta(hours=1)
    recent_entry = Attendance.query.filter(
        Attendance.member_id == member_id,
        Attendance.timestamp >= one_hour_ago
    ).first()
    
    if recent_entry:
        return jsonify({'success': False, 'message': 'Already checked in recently'})
    
    # LOG ATTENDANCE
    attendance = Attendance(member_id=member_id)
    db.session.add(attendance)
    db.session.commit()
    
    # ADMIN ALERTS (Telegram)
    alert_text = f"📢 **CHECK-IN**: {member.name} (#{member.id})"
    if warning_msg:
        alert_text += f"\n❗ **ALERT**: {warning_msg}"
    send_telegram_alert(alert_text)
    
    plan = Plan.query.get(member.plan_id) if member.plan_id else None
    
    return jsonify({
        'success': True,
        'member_name': member.name,
        'plan': plan.name if plan else 'N/A',
        'due_warning': warning_msg,
        'message': f"Welcome back, {member.name.split(' ')[0]}!"
    })