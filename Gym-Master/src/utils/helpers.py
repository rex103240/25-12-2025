import os
import requests
from datetime import datetime, date
from functools import wraps
from flask import current_app, flash, redirect, url_for
from flask_login import current_user

# --- IMPROVED: SAFELY HANDLE BAD DATES ---
def format_date(value, format='%d-%m-%Y'):
    if value is None:
        return ''
    
    # If it's already a string (common after JSON imports)
    if isinstance(value, str):
        try:
            # Try to convert standard SQL date string to your display format
            date_obj = datetime.strptime(value, '%Y-%m-%d')
            return date_obj.strftime(format)
        except:
            # If conversion fails, JUST RETURN THE STRING. Do not crash.
            return value
            
    # If it's a real Python date object, format it normally
    try:
        return value.strftime(format)
    except:
        return str(value)

def format_datetime(value, format='%d-%m-%Y %H:%M'):
    if value is None:
        return ''
    if isinstance(value, str):
        return value
    return value.strftime(format)

# --- IMPROVED: SAFELY HANDLE STRING NUMBERS ---
def format_currency(value):
    if value is None:
        return '₹0'
    try:
        # Convert to float first to handle strings like "1500" or "1500.00"
        num_val = float(value)
        return f'₹{int(num_val):,}'
    except:
        # If it's text (like "Free"), just return it
        return str(value)

def allowed_file(filename):
    allowed = current_app.config.get('ALLOWED_EXTENSIONS', {'png', 'jpg', 'jpeg', 'gif'})
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed

def send_telegram_alert(message):
    token = current_app.config.get('TELEGRAM_TOKEN')
    chat_id = current_app.config.get('TELEGRAM_CHAT_ID')
    
    if not token or not chat_id:
        return False
    
    try:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        data = {"chat_id": chat_id, "text": message, "parse_mode": "Markdown"}
        requests.post(url, data=data, timeout=2)
        return True
    except:
        return False

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required.', 'error')
            return redirect(url_for('main.dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def generate_invoice_number():
    now = datetime.now()
    return f"INV-{now.strftime('%Y%m%d%H%M%S')}"

def calculate_age(birth_date):
    if not birth_date:
        return None
    
    # Handle if birth_date comes in as a string
    if isinstance(birth_date, str):
        try:
            birth_date = datetime.strptime(birth_date, '%Y-%m-%d').date()
        except:
            return 0
            
    today = date.today()
    return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))