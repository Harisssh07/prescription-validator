# RxVerify AI — Prescription Validation Website ($0 Stack)

AI-assisted medical prescription extraction and rule-based validation web app built with Python Flask, MySQL (or TiDB Cloud Starter), Google Gemini Vision API (Free Tier), and Bootstrap 5.

## Quick Setup in VS Code
1. Extract this folder and open it in VS Code.
2. Rename `.env.example` to `.env` and fill in your `GEMINI_API_KEY` (from Google AI Studio) and `DATABASE_URL`.
3. Create the database in MySQL: `CREATE DATABASE prescription_db;`
4. Open the VS Code terminal and run:
   ```bash
   python -m venv venv
   venv\Scripts\activate   # Mac/Linux: source venv/bin/activate
   pip install -r requirements.txt
   python app.py
   ```
5. Open `http://127.0.0.1:5000` in your browser. The first user you register automatically gets the `admin` (Pharmacist Review) role.
