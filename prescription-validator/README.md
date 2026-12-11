# RxVerify AI — Prescription Validation Website ($0 Stack)

AI-assisted medical prescription extraction and rule-based validation web app built with Python Flask, MySQL (or TiDB Cloud Starter), Google Gemini Vision API (Free Tier), and Bootstrap 5.

## Run locally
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

## Deploy on Render
1. Push the project to a GitHub repository. Do not commit `.env` or your `.venv` folder.
2. In Render, create a new **Blueprint** and connect that repository. Render reads `render.yaml` and installs the dependencies from `requirements.txt`.
3. When prompted, enter `GEMINI_API_KEY` as a secret environment variable in Render. The blueprint generates `SECRET_KEY` for you.
4. Deploy the service and open the Render URL shown in its dashboard.

The included free Render service uses the local SQLite fallback, which is not persistent: app data may be lost when the service restarts or redeploys. For persistent data, configure a managed MySQL/TiDB database and set `DATABASE_URL` in Render. This demo is not designed for storing real patient health information; use only synthetic data unless you have completed the necessary privacy and security review.
