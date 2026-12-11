import re
from datetime import datetime, date

# Mock registry of known valid council prefixes / sample verified doctors for demo
SAMPLE_VERIFIED_REGISTRATIONS = {
    "MCI-12345",
    "TNMC-54321",
    "DMC-98765",
    "KMC-11223",
}

def evaluate_rules(extracted: dict) -> tuple[int, str, list[str]]:
    """
    Combines AI vision confidence with deterministic validation & authenticity rules.
    Returns: (final_score, verdict, reasons_list)
    """
    reasons = list(extracted.get("ai_issues") or [])

    if not extracted.get("is_valid_prescription"):
        return 0, "Rejected", ["Uploaded file is not a valid medical prescription."]

    score = int(extracted.get("confidence_score", 50))

    # 1. Doctor & Registration Number Checks
    if not extracted.get("doctor_name"):
        score -= 20
        reasons.append("Missing doctor name.")

    reg_no = (extracted.get("registration_number") or "").strip().upper()
    if not reg_no:
        score -= 20
        reasons.append("Missing doctor medical council registration number.")
    elif not re.match(r"^[A-Z0-9/\-\s]{4,25}$", reg_no):
        score -= 15
        reasons.append(f"Invalid registration number format: {reg_no}")
    elif reg_no in SAMPLE_VERIFIED_REGISTRATIONS:
        reasons.append(f"Registration number {reg_no} matched demo medical registry.")

    if not extracted.get("patient_name"):
        score -= 15
        reasons.append("Missing patient name.")

    # 2. Medicines Completeness Check
    medicines = extracted.get("medicines") or []
    if len(medicines) == 0:
        score -= 30
        reasons.append("No medicines could be extracted.")
    else:
        for med in medicines:
            if not med.get("dosage") or not med.get("frequency"):
                score -= 5
                reasons.append(f"Incomplete dosage/frequency for {med.get('name', 'a medicine')}.")

    # 3. Signature / Stamp Check
    if not extracted.get("has_signature_or_stamp"):
        score -= 20
        reasons.append("No doctor signature or clinic stamp detected.")

    # 4. Date Expiry Check (6 months / 180 days)
    raw_date = extracted.get("prescription_date")
    if not raw_date:
        score -= 15
        reasons.append("Prescription date is missing or unreadable.")
    else:
        try:
            rx_date = datetime.strptime(raw_date, "%Y-%m-%d").date()
            days_old = (date.today() - rx_date).days
            if days_old > 180:
                score -= 40
                reasons.append(f"Prescription expired ({days_old} days old; limit is 180 days).")
            elif days_old < 0:
                score -= 30
                reasons.append("Prescription date is in the future (possible tampering).")
        except ValueError:
            score -= 10
            reasons.append(f"Unparseable date format: {raw_date}")

    # 5. Tampering / Severe Blur Check
    if extracted.get("tampering_or_blur_detected"):
        score -= 25
        reasons.append("Image blur or possible digital tampering detected; flagged for pharmacist review.")

    final_score = max(0, min(100, score))

    if final_score >= 85:
        verdict = "Verified"
        if not reasons:
            reasons.append("All required fields, signature, and authenticity checks passed.")
    elif final_score >= 50:
        verdict = "Needs Review"
    else:
        verdict = "Rejected"

    return final_score, verdict, reasons
