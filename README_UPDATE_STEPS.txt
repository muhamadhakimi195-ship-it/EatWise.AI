EatWise.AI UI Refactor - Update Steps
=====================================

What changed
------------
1. /dashboard is now the Health Information Centre.
   It shows latest health profile, key health values, risk summary, latest food scan, and chat activity.

2. /health-profile is now the health input page.
   It keeps your existing dashboard theme, but now every health value has BOTH:
   - slider input
   - manual number input

3. /recognition was redesigned to follow the same clean blue/white theme.

4. PostgreSQL API support was added:
   - GET /api/dashboard-summary
   - GET /api/health-profile
   - POST /api/predict-hypertension now also saves height_cm and weight_kg

Files to replace/add
--------------------
Replace these files:
- main.py
- database.py
- templates/dashboard.html
- templates/recognition.html
- static/dashboard.css
- static/dashboard.js

Add these new files:
- templates/health_profile.html
- static/health_profile.js
- static/recognition.css
- static/recognition.js

How to run
----------
1. Stop your current FastAPI server with CTRL + C.
2. Copy the files from this update folder into your project.
3. Make sure PostgreSQL is running.
4. Run:
   python main.py
5. Login.
6. Test these pages:
   http://127.0.0.1:8000/dashboard
   http://127.0.0.1:8000/health-profile
   http://127.0.0.1:8000/recognition
   http://127.0.0.1:8000/chat

Notes
-----
- The dashboard requires login now.
- The recognition page also requires login now so scanned foods can be linked to the user.
- The food recognition model path now first checks the local project folder:
  vit-myfood-v2-final/
  If missing, it falls back to your old Windows path.
- database.py now supports DATABASE_URL from .env, but keeps your current local fallback.
