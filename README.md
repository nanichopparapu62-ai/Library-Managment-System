# LIBRA — Render-ready Library Management System

A responsive library-management web application prepared for a free Render Web Service.

## Deploy to Render

1. Extract this ZIP.
2. Upload the **contents** of this folder to a GitHub repository.
3. Sign in to Render and choose **New + → Blueprint** (or create a Web Service).
4. Connect the GitHub repository containing `render.yaml`.
5. Render detects the configuration. Confirm the **Free** plan and deploy.
6. When deployment finishes, open the `onrender.com` URL shown by Render.

If creating a Web Service manually, use:
- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120`
- Health check path: `/health`
- Instance type: Free

## Features

- Dashboard with title, copy, available and issued counts.
- 20 starter titles across CSE, ECE, MECH and S&H.
- Case-insensitive search across book name, author, code, category and subcategory.
- Add books and register students.
- Issue and return books.
- 14-day loan period and ₹5 per late calendar day, calculated at return.
- Fine collection recording.
- Student list, circulation log and report cards.
- Local JSON file storage; no database service or database connection.

## Important: free hosting and data

This app stores records in `data.json` on the service filesystem. Render Free Web Services use an ephemeral filesystem. Records can be lost when the service restarts, redeploys or spins down. Free services can also take some time to wake after inactivity. This is expected and accepted for this demo deployment. Download/export `/api/export` periodically if you want a copy of the current data.

## About the supplied C program

The original interactive C program uses terminal input (`scanf`/`fgets`) and binary `.dat` files. A browser cannot directly call that console program as an HTTP backend. This deployment runs a Flask API implementation of the same library workflows. The `c_backend/README.txt` explains this integration boundary; the original C source is not compiled or executed by this deployment. Directly making the original C application the web backend requires refactoring it into an API service.

## Local run (optional)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.
