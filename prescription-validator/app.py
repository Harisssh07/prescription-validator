import json
from datetime import datetime, date, timezone
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename

from config import Config
from models import db, User, Prescription, ValidationResult
from services.ai_validator import analyze_prescription
from services.rules import evaluate_rules

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

EXT_TO_MIME = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "pdf": "application/pdf",
}

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(e):
    flash("File is too large. Maximum allowed size is 2 MB.", "danger")
    return redirect(url_for("dashboard"))

def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in app.config["ALLOWED_EXTENSIONS"]

@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 6:
            flash("Please provide a valid name, email, and password (min 6 characters).", "danger")
            return redirect(url_for("register"))
        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "danger")
            return redirect(url_for("register"))
        role = "admin" if User.query.count() == 0 else "patient"
        user = User(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash(f"Account created ({role}). Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    prescriptions = (
        Prescription.query.filter_by(user_id=current_user.id)
        .order_by(Prescription.uploaded_at.desc())
        .all()
    )
    return render_template("dashboard.html", prescriptions=prescriptions)

@app.route("/upload", methods=["POST"])
@login_required
def upload():
    today_utc = datetime.now(timezone.utc).date()
    today_start = datetime.combine(today_utc, datetime.min.time())
    today_count = Prescription.query.filter(
        Prescription.user_id == current_user.id,
        Prescription.uploaded_at >= today_start,
    ).count()
    if today_count >= 5:
        flash("Daily limit of 5 prescriptions reached on the free demo tier.", "warning")
        return redirect(url_for("dashboard"))

    file = request.files.get("prescription_file")
    if not file or file.filename == "" or not allowed_file(file.filename):
        flash("Please upload a valid JPG, PNG, or PDF file (max 2 MB).", "danger")
        return redirect(url_for("dashboard"))

    safe_name = secure_filename(file.filename)
    if not safe_name or "." not in safe_name:
        flash("Invalid file name.", "danger")
        return redirect(url_for("dashboard"))

    ext = safe_name.rsplit(".", 1)[1].lower()
    mime_type = EXT_TO_MIME.get(ext, file.mimetype or "image/jpeg")
    file_bytes = file.read()
    if not file_bytes:
        flash("Uploaded file is empty.", "danger")
        return redirect(url_for("dashboard"))

    try:
        extracted = analyze_prescription(file_bytes, mime_type)
        final_score, verdict, reasons = evaluate_rules(extracted)

        rx = Prescription(
            user_id=current_user.id,
            original_filename=safe_name,
            mime_type=mime_type,
        )
        db.session.add(rx)
        db.session.flush()

        result = ValidationResult(
            prescription_id=rx.id,
            extracted_json=extracted,
            ai_confidence=int(extracted.get("confidence_score", 0)),
            final_score=final_score,
            verdict=verdict,
            reasons=json.dumps(reasons),
        )
        db.session.add(result)
        db.session.commit()
        return redirect(url_for("view_result", rx_id=rx.id))
    except Exception as e:
        db.session.rollback()
        flash(f"Processing error: {str(e)}", "danger")
        return redirect(url_for("dashboard"))

@app.route("/result/<int:rx_id>")
@login_required
def view_result(rx_id):
    rx = db.session.get(Prescription, rx_id)
    if not rx or not rx.result:
        flash("Prescription record not found.", "warning")
        return redirect(url_for("dashboard"))
    if rx.user_id != current_user.id and current_user.role != "admin":
        flash("Unauthorized access.", "danger")
        return redirect(url_for("dashboard"))
    reasons = json.loads(rx.result.reasons) if rx.result else []
    return render_template("result.html", rx=rx, reasons=reasons)

@app.route("/admin")
@login_required
def admin_panel():
    if current_user.role != "admin":
        flash("Admin access required.", "danger")
        return redirect(url_for("dashboard"))
    items = (
        Prescription.query.join(ValidationResult)
        .order_by(Prescription.uploaded_at.desc())
        .all()
    )
    return render_template("admin.html", items=items)

@app.route("/admin/review/<int:result_id>", methods=["POST"])
@login_required
def admin_review(result_id):
    if current_user.role != "admin":
        return redirect(url_for("dashboard"))
    res = db.session.get(ValidationResult, result_id)
    if not res:
        flash("Validation record not found.", "warning")
        return redirect(url_for("admin_panel"))
    new_verdict = request.form.get("verdict")
    notes = request.form.get("reviewer_notes", "").strip()
    if new_verdict in ("Verified", "Rejected"):
        res.verdict = new_verdict
        res.reviewer_notes = notes
        res.reviewed_by = current_user.id
        db.session.commit()
        flash("Review decision saved.", "success")
    return redirect(url_for("admin_panel"))

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
