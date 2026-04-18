# Omar Smadi Coaching Website

This is a dynamic local website for Omar Smadi, a gym coach and personal trainer.

## How to Run

Double-click `start-website.bat`, then open:

http://127.0.0.1:8000/

Or run this command from the project folder:

```powershell
python server.py
```

## How to Publish

See `DEPLOYMENT.md` for Render deployment instructions.

## Pages

- Home: http://127.0.0.1:8000/
- Programs: http://127.0.0.1:8000/programs.html
- Results: http://127.0.0.1:8000/results.html
- Coach: http://127.0.0.1:8000/about.html
- Booking: http://127.0.0.1:8000/contact.html
- Admin dashboard: http://127.0.0.1:8000/admin.html
- Admin login: http://127.0.0.1:8000/login.html

## Dynamic Features

- Booking form submits to a Python backend.
- Requests are saved in a SQLite database at `data/omar_smadi.db`.
- Admin dashboard loads saved requests from `/api/bookings`.
- Dashboard can filter requests by goal.
- Contact form still has an offline browser fallback if the server is not running.

## Database

The website uses SQLite through Python's built-in `sqlite3` module, so no extra database installation is required.

Database file:

```text
data/omar_smadi.db
```

Main table:

```sql
bookings (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT NOT NULL,
  phone TEXT,
  goal TEXT NOT NULL,
  program TEXT NOT NULL,
  message TEXT,
  created_at TEXT NOT NULL
)
```

Useful API routes:

- `GET /api/bookings` returns all booking requests.
- `POST /api/bookings` saves a new booking request.
- `GET /api/stats` returns booking counts.
