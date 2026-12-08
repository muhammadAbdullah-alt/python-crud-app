# Python CRUD App — Registration & User Management

A plain-Python user-management app: add, view, edit and delete users through a
glassmorphism form and table UI. Built as a learning project.

## Stack

- Python 3 standard library only (`http.server`) — no framework
- MySQL via `mysql.connector`
- HTML + CSS in a single template inside `server.py`, no JavaScript framework

## Setup

1. Create the database and table:

```sql
CREATE DATABASE qipython;
USE qipython;
CREATE TABLE user (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100),
  email VARCHAR(100),
  password VARCHAR(255)
);
```

2. Install the MySQL driver: `pip install mysql-connector-python`

3. Run it: `python server.py`, then open http://localhost:8000

The server listens on port 8000 by default, or the `PORT` environment
variable when set. The same file also exposes a WSGI `application`
object, so it can run on hosts such as PythonAnywhere.

Database settings default to the local XAMPP setup (`root`, blank password,
database `qipython`). Override with environment variables — no credentials
are hard-coded in the code:

```
DB_HOST, DB_USER, DB_PASSWORD, DB_NAME, DB_PORT
```

## What it does

- Full CRUD: register, list, edit, delete users
- Reset demo data button restores 3 sample users, so a public demo can
  be tried freely and cleaned up in one click
- Post/Redirect/Get after every action, so refreshing never resubmits a form
- One-time status banner that clears itself from the address bar on refresh
- Parameterised queries (no SQL injection) and HTML-escaped output

## Security notes

- Passwords are hashed with SHA-256 and a random per-user salt, stored as
  `salt$hash`. They are never stored or displayed in plain text — the table
  shows `••••••••`, and the edit form never pre-fills a password (leave it
  blank to keep the current one).
- For a real deployment, use a proper password-hashing library (bcrypt /
  Argon2), HTTPS, and a MySQL user with a strong password instead of root.
