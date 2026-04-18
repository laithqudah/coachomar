# Publish Omar Smadi Coaching Online

This project is ready to deploy as a Python web service.

## Recommended Host: Render

Use Render because this website has a Python backend, protected admin page, booking API, and SQLite database.

## Step 1: Put The Files On GitHub

1. Go to https://github.com/
2. Create a new repository named `omar-smadi-coaching`
3. Upload all project files except ignored files like `__pycache__`, `.zip`, and local database files.

## Step 2: Deploy On Render

1. Go to https://render.com/
2. Create or log into your Render account.
3. Click **New**.
4. Choose **Blueprint** if Render detects `render.yaml`, or choose **Web Service**.
5. Connect the GitHub repository.
6. Use these settings if asked:
   - Runtime: Python
   - Build command: `python -m py_compile server.py`
   - Start command: `python server.py`

## Step 3: Set The Admin Password

In Render, add this environment variable:

```text
OMAR_ADMIN_PASSWORD=put-a-strong-password-here
```

Do not use the local default password for the live site.

## Step 4: Database Storage

The included `render.yaml` sets:

```text
DATA_DIR=/var/data
```

It also requests a persistent disk at `/var/data` for the SQLite database.

If the selected Render plan does not support persistent disks, use one of these options:

- Upgrade to a plan with a disk.
- Switch the backend to PostgreSQL.
- Keep this as a demo site only, because bookings may reset after redeploys.

## Public URLs

After deploy, Render will give you a URL like:

```text
https://omar-smadi-coaching.onrender.com
```

Send Omar:

```text
https://omar-smadi-coaching.onrender.com
```

Admin login:

```text
https://omar-smadi-coaching.onrender.com/login.html
```

## Security Notes

- The admin page is not linked from public navigation.
- `/admin.html`, `/api/bookings`, and `/api/stats` require login.
- Visitors can still submit booking requests through `/contact.html`.
