# DCIM Inventory Flask App

This is a simple DCIM-style inventory application built with Flask and SQLAlchemy. It manages:

- Server inventory (physical and virtual)
- Vendor information
- Warranty tracking
- Dashboard summaries
- Monthly CSV reports

## Prerequisites

- Python 3.10+ (recommended)
- MySQL server
- A MySQL database and user for this app (see below)

## Installation

1. Create and activate a virtual environment:

```bash
python -m venv venv
venv\Scripts\activate  # On Windows
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create a MySQL database and user, for example:

```sql
CREATE DATABASE dcim_inventory CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'dcim_user'@'localhost' IDENTIFIED BY 'strong_password';
GRANT ALL PRIVILEGES ON dcim_inventory.* TO 'dcim_user'@'localhost';
FLUSH PRIVILEGES;
```

4. Configure the database connection and other settings using environment variables or by editing `config.py`:

- `DATABASE_URL` – SQLAlchemy connection string, e.g.  
  `mysql+pymysql://dcim_user:strong_password@localhost/dcim_inventory`
- `SECRET_KEY` – Flask secret key for sessions and flashes.

You can put these in a `.env` file and use `python-dotenv`, or configure them in your shell.

## Running the app

1. Set environment variables (example on Windows PowerShell):

```powershell
$env:FLASK_APP="app.py"
$env:FLASK_ENV="development"
```

2. Start the development server:

```bash
flask run
```

3. Open the app in your browser at `http://127.0.0.1:5000/`.

The first run will automatically create the database tables using SQLAlchemy.

## Features

- Vendor CRUD with search by name/contact.
- Server CRUD with:
  - Physical vs virtual server type.
  - Vendor association.
  - Warranty start/end dates and support level.
  - Image upload for each server (stored in `static/uploads/servers`).
- Dashboard with:
  - Totals and split by physical/virtual.
  - Servers per vendor.
  - Upcoming warranty expirations.
- Monthly CSV report export by purchase month.

## File layout

- `app.py` – Flask application, routes, and view logic.
- `config.py` – Configuration (database URL, upload folder, etc.).
- `models.py` – SQLAlchemy models (`Vendor` and `Server`).
- `templates/` – HTML templates (dashboard, lists, forms, reports, error pages).
- `static/css/styles.css` – Main stylesheet.
- `static/uploads/servers/` – Uploaded server images (created automatically at runtime).

