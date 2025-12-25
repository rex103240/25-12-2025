import secrets
import string
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime, date, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# --- USERS ---
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='staff')
    name = db.Column(db.String(100))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# --- GYM CORE ---
class Plan(db.Model):
    __tablename__ = 'plans'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Integer, nullable=False)
    duration_days = db.Column(db.Integer, nullable=False)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    members = db.relationship('Member', backref='plan', lazy='dynamic')

class Member(db.Model):
    __tablename__ = 'members'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    address = db.Column(db.Text)
    date_of_birth = db.Column(db.Date)
    gender = db.Column(db.String(10))
    photo_path = db.Column(db.String(255))
    emergency_contact_name = db.Column(db.String(100))
    emergency_contact_phone = db.Column(db.String(20))
    emergency_contact_relation = db.Column(db.String(50))
    plan_id = db.Column(db.Integer, db.ForeignKey('plans.id'))
    plan_price_at_join = db.Column(db.Integer)
    join_date = db.Column(db.Date, default=date.today)
    expiry_date = db.Column(db.Date)
    status = db.Column(db.String(20), default='Active')
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    attendance_logs = db.relationship('Attendance', backref='member', lazy='dynamic')
    measurements = db.relationship('Measurement', backref='member', lazy='dynamic')
    transactions = db.relationship('Transaction', backref='member', lazy='dynamic')
    
    def calculate_expiry(self):
        if self.join_date and self.plan:
            return self.join_date + timedelta(days=self.plan.duration_days)
        return None
    
    def days_remaining(self):
        if self.expiry_date:
            return (self.expiry_date - date.today()).days
        return 0
    
    def is_expired(self):
        return self.days_remaining() < 0

class Measurement(db.Model):
    __tablename__ = 'measurements'
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('members.id'), nullable=False)
    date = db.Column(db.Date, default=date.today)
    weight = db.Column(db.Float)
    height = db.Column(db.Float)
    chest = db.Column(db.Float)
    waist = db.Column(db.Float)
    hips = db.Column(db.Float)
    biceps = db.Column(db.Float)
    thighs = db.Column(db.Float)
    body_fat = db.Column(db.Float)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('members.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    check_type = db.Column(db.String(10), default='in')

class Staff(db.Model):
    __tablename__ = 'staff'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    role = db.Column(db.String(50))
    specialization = db.Column(db.String(100))
    salary = db.Column(db.Integer, default=0)
    join_date = db.Column(db.Date, default=date.today)
    status = db.Column(db.String(20), default='Active')
    photo_path = db.Column(db.String(255))
    address = db.Column(db.Text)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Equipment(db.Model):
    __tablename__ = 'equipment'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50))
    brand = db.Column(db.String(50))
    model = db.Column(db.String(50))
    purchase_date = db.Column(db.Date)
    purchase_price = db.Column(db.Integer)
    warranty_expiry = db.Column(db.Date)
    status = db.Column(db.String(20), default='Working')
    location = db.Column(db.String(100))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    maintenance_logs = db.relationship('MaintenanceLog', backref='equipment', lazy='dynamic')

class MaintenanceLog(db.Model):
    __tablename__ = 'maintenance_logs'
    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'), nullable=False)
    date = db.Column(db.Date, default=date.today)
    type = db.Column(db.String(50))
    description = db.Column(db.Text)
    cost = db.Column(db.Integer, default=0)
    performed_by = db.Column(db.String(100))
    next_service_date = db.Column(db.Date)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Transaction(db.Model):
    __tablename__ = 'transactions'
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('members.id'))
    plan_id = db.Column(db.Integer, db.ForeignKey('plans.id'))
    amount = db.Column(db.Integer, nullable=False)
    payment_method = db.Column(db.String(50), default='Cash')
    transaction_type = db.Column(db.String(50), default='Membership')
    date = db.Column(db.DateTime, default=datetime.utcnow)
    notes = db.Column(db.Text)
    invoice_number = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# --- MISSING CLASSES THAT CAUSED YOUR ERROR ---
class Expense(db.Model):
    __tablename__ = 'expenses'
    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    payment_method = db.Column(db.String(50))
    date = db.Column(db.Date, default=date.today)

class Revenue(db.Model):
    __tablename__ = 'revenue'
    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    date = db.Column(db.Date, default=date.today)

def init_db(app):
    with app.app_context():
        # Create tables
        db.create_all()
        
        # Check if admin exists
        if not User.query.filter_by(role='admin').first():
            alphabet = string.ascii_letters + string.digits
            # Generate a secure random password
            secure_password = ''.join(secrets.choice(alphabet) for i in range(16))
            
            admin = User(
                username=app.config.get('ADMIN_USERNAME', 'admin'),
                email='admin@ironlifter.com',
                role='admin'
            )
            admin.set_password(secure_password)
            db.session.add(admin)
            db.session.commit()
            
            # SECURITY FIX: Print to console ONLY. Do not write to file.
            print("="*50)
            print("WARNING: ADMIN ACCOUNT CREATED")
            print(f"Username: {admin.username}")
            print(f"Password: {secure_password}")
            print("PLEASE SAVE THIS PASSWORD NOW. IT WILL NOT BE SHOWN AGAIN.")
            print("="*50)