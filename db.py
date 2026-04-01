from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# ─────────────────────────────────────────────────────────
#  USER  (patients + admins)
# ─────────────────────────────────────────────────────────
class User(db.Model):
    __tablename__ = 'users'

    id            = db.Column(db.Integer, primary_key=True)
    name          = db.Column(db.String(120), nullable=False)
    email         = db.Column(db.String(180), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role          = db.Column(db.Enum('patient', 'admin'), default='patient')
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    # relationship
    predictions   = db.relationship('Prediction', backref='patient', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id':         self.id,
            'name':       self.name,
            'email':      self.email,
            'role':       self.role,
            'created_at': self.created_at.isoformat()
        }


# ─────────────────────────────────────────────────────────
#  PREDICTION  (one record per assessment)
# ─────────────────────────────────────────────────────────
class Prediction(db.Model):
    __tablename__ = 'predictions'

    id              = db.Column(db.Integer, primary_key=True)
    user_id         = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at      = db.Column(db.DateTime, default=datetime.utcnow)

    # Input features
    age             = db.Column(db.Integer)
    gender          = db.Column(db.String(10))
    pregnancies     = db.Column(db.Integer, default=0)
    glucose         = db.Column(db.Float)
    blood_pressure  = db.Column(db.Float)
    skin_thickness  = db.Column(db.Float)
    insulin         = db.Column(db.Float)
    bmi             = db.Column(db.Float)
    dpf             = db.Column(db.Float)   # diabetes pedigree function
    cholesterol     = db.Column(db.Float)
    resting_ecg     = db.Column(db.String(50))
    conditions      = db.Column(db.String(120))

    # Results
    diabetes_risk   = db.Column(db.Float)   # 0-100
    heart_risk      = db.Column(db.Float)   # 0-100
    overall_risk    = db.Column(db.Float)   # 0-100
    risk_level      = db.Column(db.Enum('Low', 'Medium', 'High'))

    def to_dict(self):
        return {
            'id':             self.id,
            'user_id':        self.user_id,
            'created_at':     self.created_at.isoformat(),
            'age':            self.age,
            'gender':         self.gender,
            'glucose':        self.glucose,
            'blood_pressure': self.blood_pressure,
            'bmi':            self.bmi,
            'insulin':        self.insulin,
            'skin_thickness': self.skin_thickness,
            'dpf':            self.dpf,
            'cholesterol':    self.cholesterol,
            'diabetes_risk':  self.diabetes_risk,
            'heart_risk':     self.heart_risk,
            'overall_risk':   self.overall_risk,
            'risk_level':     self.risk_level,
        }


# ─────────────────────────────────────────────────────────
#  APPOINTMENT
# ─────────────────────────────────────────────────────────
class Appointment(db.Model):
    __tablename__ = 'appointments'

    id              = db.Column(db.Integer, primary_key=True)
    user_id         = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    prediction_id   = db.Column(db.Integer, db.ForeignKey('predictions.id'))
    doctor_name     = db.Column(db.String(120))
    specialization  = db.Column(db.String(80))
    appointment_dt  = db.Column(db.DateTime)
    notes           = db.Column(db.Text)
    status          = db.Column(db.Enum('Scheduled', 'Completed', 'Cancelled'), default='Scheduled')
    created_at      = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': a.id,
            'doctor_name': a.doctor_name,
            'specialization': a.specialization,
            'appointment_dt': str(a.appointment_dt),
            'notes': a.notes,
            'status': a.status,
        }
