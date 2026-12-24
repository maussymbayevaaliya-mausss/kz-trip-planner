# Deploy on Render (free)
1. Put this folder in a GitHub repo (do NOT upload .env).
2. render.com -> New -> Web Service -> connect the repo.
3. Runtime: Python. Build command: pip install -r requirements.txt
4. Start command: gunicorn app:app --workers 1 --threads 4 --bind 0.0.0.0:$PORT
   (use ONE worker: saved trips are kept in memory).
5. Environment variables: AI_API_KEY, AI_BASE_URL, AI_MODEL (see README table).
6. Deploy, open the https://....onrender.com link. Open it 5 minutes before the demo (free tier sleeps).
