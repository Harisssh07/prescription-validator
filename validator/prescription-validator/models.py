from datetime import datetime, timezone
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)

class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum("patient", "admin", name="user_roles"), default="patient")
    created_at = db.Column(db.DateTime, default=utcnow)

    prescriptions = db.relationship("Prescription", backref="user", lazy=True)

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

class Prescription(db.Model):
    __tablename__ = "prescriptions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    mime_type = db.Column(db.String(50), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=utcnow)

    result = db.relationship("ValidationResult", backref="prescription", uselist=False, cascade="all, delete-orphan")

class ValidationResult(db.Model):
    __tablename__ = "validation_results"
    id = db.Column(db.Integer, primary_key=True)
    prescription_id = db.Column(db.Integer, db.ForeignKey("prescriptions.id"), unique=True, nullable=False)
    extracted_json = db.Column(db.JSON, nullable=False)
    ai_confidence = db.Column(db.Integer, nullable=False)
    final_score = db.Column(db.Integer, nullable=False)
    verdict = db.Column(db.Enum("Verified", "Needs Review", "Rejected", name="verdict_types"), nullable=False)
    reasons = db.Column(db.Text, nullable=False)
    reviewer_notes = db.Column(db.Text, nullable=True)
    reviewed_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
