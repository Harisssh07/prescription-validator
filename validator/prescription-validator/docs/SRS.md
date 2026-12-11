# Software Requirements Specification (SRS) — RxVerify AI

## 1. Functional Requirements
- **FR-1 (Auth):** Users register and log in with email and password (`patient` or `admin` role). First registered user becomes `admin`.
- **FR-2 (Upload):** Logged-in patients upload a prescription (`JPG`, `PNG`, or `PDF`, max 2 MB).
- **FR-3 (Extraction):** System sends the file to Gemini Vision AI (`gemini-3.5-flash-lite`) and extracts doctor details, registration number, patient details, date, medicines, and signature status in structured JSON.
- **FR-4 (Validation):** System applies deterministic Python rules and assigns a 3-tier verdict: **Verified** (>=85), **Needs Review** (50-84), or **Rejected** (<50).
- **FR-5 (Admin Review):** Pharmacist/Admin users view flagged prescriptions and override the verdict with reviewer notes.

## 2. Non-Functional Requirements
- **NFR-1 (Security):** Passwords hashed via Werkzeug/PBKDF2; SQLAlchemy ORM prevents SQL injection; users can only view their own records.
- **NFR-2 (Privacy / DPDP Act 2023):** Prescription files are processed in memory and discarded immediately after AI extraction.
- **NFR-3 (Quota Protection):** Max 5 uploads per user per day to stay within the free API tier.
