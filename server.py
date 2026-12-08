from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse, quote
import hashlib
import html
import os
import secrets
import mysql.connector

# --- 1. Database Connection & CRUD Functions ---
# Database settings come from environment variables when set, so no
# credentials are hard-coded in the file (safe to publish on GitHub).
# Defaults keep the local XAMPP setup working unchanged.
DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "qipython"),
    "port": int(os.environ.get("DB_PORT", "3306")),
}


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def hash_password(password):
    """Hash a password with a random per-user salt.

    Stored as 'salt$hash' in the same password column, so no schema
    change is needed. Plain-text passwords are never stored or shown.
    """
    salt = secrets.token_hex(16)
    digest = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return salt + "$" + digest

def save_to_database(name, email, password):
    conn = get_connection()
    cursor = conn.cursor()
    query = "INSERT INTO user (name, email, password) VALUES (%s, %s, %s)"
    cursor.execute(query, (name, email, hash_password(password)))
    conn.commit()
    cursor.close()
    conn.close()

def update_in_database(user_id, name, email, password):
    # Blank password on edit = keep the existing stored hash.
    if not password:
        current = fetch_user_by_id(user_id)
        password = current[3] if current else ""
    else:
        password = hash_password(password)
    conn = get_connection()
    cursor = conn.cursor()
    query = "UPDATE user SET name = %s, email = %s, password = %s WHERE id = %s"
    cursor.execute(query, (name, email, password, user_id))
    conn.commit()
    cursor.close()
    conn.close()

def delete_from_database(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    query = "DELETE FROM user WHERE id = %s"
    cursor.execute(query, (user_id,))
    conn.commit()
    cursor.close()
    conn.close()

def fetch_all_users():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email, password FROM user ORDER BY id DESC")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

def fetch_user_by_id(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email, password FROM user WHERE id = %s", (user_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row


# Sample users restored by the demo reset button (live demo only).
DEMO_USERS = [
    ("Ali Raza", "ali.raza@example.com", "demo123"),
    ("Sara Khan", "sara.khan@example.com", "demo123"),
    ("Ahmed Malik", "ahmed.malik@example.com", "demo123"),
]


def reset_demo_data():
    """Delete all users and restore the sample users (hashed passwords)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM user")
    for name, email, password in DEMO_USERS:
        cursor.execute(
            "INSERT INTO user (name, email, password) VALUES (%s, %s, %s)",
            (name, email, hash_password(password)),
        )
    conn.commit()
    cursor.close()
    conn.close()


# --- 2. HTML Template (Form + User Table) ---
HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Registration & User Management</title>
    <style>
        * {{
            box-sizing: border-box;
        }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: radial-gradient(circle at 20% 20%, #263859 0%, #17223b 45%, #0f1626 100%);
            color: #ffffff;
            margin: 0;
            padding: 45px 20px;
            display: flex;
            flex-direction: column;
            align-items: center;
            min-height: 100vh;
            position: relative;
            overflow-x: hidden;
        }}

        /* Ambient glowing background orbs */
        body::before, body::after {{
            content: "";
            position: fixed;
            border-radius: 50%;
            filter: blur(80px);
            z-index: 0;
            pointer-events: none;
        }}
        body::before {{
            width: 340px;
            height: 340px;
            background: rgba(56, 189, 248, 0.25);
            top: 8%;
            right: 28%;
        }}
        body::after {{
            width: 300px;
            height: 300px;
            background: rgba(168, 85, 247, 0.25);
            bottom: 12%;
            left: 25%;
        }}

        /* Frosted Glass Cards */
        .form-container, .table-container {{
            position: relative;
            z-index: 1;
            background: rgba(255, 255, 255, 0.08);
            backdrop-filter: blur(18px);
            -webkit-backdrop-filter: blur(18px);
            border: 1px solid rgba(255, 255, 255, 0.22);
            border-radius: 16px;
            box-shadow: 0 12px 35px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.2);
        }}

        .form-container {{
            padding: 32px 36px;
            width: 100%;
            max-width: 470px;
            margin-bottom: 32px;
        }}

        .form-container h2 {{
            margin-top: 0;
            margin-bottom: 18px;
            color: #ffffff;
            text-align: center;
            font-size: 26px;
            font-weight: 700;
            letter-spacing: 0.4px;
            text-shadow: 0 2px 10px rgba(0, 0, 0, 0.3);
        }}

        .form-group {{
            margin-bottom: 16px;
        }}

        .form-group label {{
            display: block;
            margin-bottom: 6px;
            font-weight: 500;
            color: rgba(255, 255, 255, 0.88);
            font-size: 13.5px;
        }}

        .form-group input {{
            width: 100%;
            padding: 11px 14px;
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.25);
            border-radius: 8px;
            color: #ffffff;
            font-size: 14px;
            transition: all 0.2s ease;
        }}

        .form-group input::placeholder {{
            color: rgba(255, 255, 255, 0.55);
        }}

        .form-group input:focus {{
            outline: none;
            background: rgba(255, 255, 255, 0.2);
            border-color: #38bdf8;
            box-shadow: 0 0 12px rgba(56, 189, 248, 0.4);
        }}

        .submit-btn {{
            width: 100%;
            padding: 12px 18px;
            margin-top: 6px;
            background: linear-gradient(90deg, #0066ff 0%, #0ea5e9 100%);
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 0.3);
            border-radius: 8px;
            font-size: 15px;
            font-weight: 600;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            position: relative;
            box-shadow: 0 4px 18px rgba(14, 165, 233, 0.45);
            transition: transform 0.15s ease, box-shadow 0.2s ease;
        }}

        .submit-btn:hover {{
            transform: translateY(-1px);
            box-shadow: 0 6px 24px rgba(14, 165, 233, 0.65);
        }}

        .submit-btn svg {{
            position: absolute;
            right: 16px;
            width: 16px;
            height: 16px;
            fill: none;
            stroke: currentColor;
            stroke-width: 2;
        }}

        .cancel-link {{
            display: block;
            text-align: center;
            margin-top: 12px;
            color: rgba(255, 255, 255, 0.75);
            text-decoration: none;
            font-size: 13.5px;
        }}

        .cancel-link:hover {{
            color: #ffffff;
            text-decoration: underline;
        }}

        /* Status Banner (works with both old 'success-msg' and new 'status-msg' classes) */
        .success-msg, .status-msg {{
            background: rgba(220, 53, 69, 0.35);
            border: 1px solid rgba(255, 120, 135, 0.45);
            color: #ffffff;
            padding: 9px 14px;
            border-radius: 8px;
            text-align: center;
            margin-bottom: 16px;
            font-size: 13.5px;
            font-weight: 500;
        }}

        /* Table Container */
        .table-container {{
            padding: 26px 30px;
            width: 100%;
            max-width: 780px;
            overflow-x: auto;
        }}

        .table-container h3 {{
            margin-top: 0;
            margin-bottom: 16px;
            color: #ffffff;
            font-size: 19px;
            font-weight: 600;
        }}

        table {{
            width: 100%;
            border-collapse: separate;
            border-spacing: 0 8px;
            text-align: left;
            font-size: 14px;
        }}

        th {{
            padding: 10px 14px;
            background: rgba(255, 255, 255, 0.14);
            color: rgba(255, 255, 255, 0.92);
            font-weight: 600;
        }}

        th:first-child {{ border-radius: 8px 0 0 8px; }}
        th:last-child {{ border-radius: 0 8px 8px 0; }}

        tbody tr {{
            background: rgba(255, 255, 255, 0.06);
            transition: background 0.2s ease;
        }}

        tbody tr:hover {{
            background: rgba(255, 255, 255, 0.12);
        }}

        td {{
            padding: 12px 14px;
            color: rgba(255, 255, 255, 0.9);
            border-top: 1px solid rgba(255, 255, 255, 0.08);
            border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        }}

        td:first-child {{ border-left: 1px solid rgba(255, 255, 255, 0.08); border-radius: 8px 0 0 8px; }}
        td:last-child {{ border-right: 1px solid rgba(255, 255, 255, 0.08); border-radius: 0 8px 8px 0; }}

        /* Action Buttons (styled cleanly for your existing backend .btn classes) */
        .btn {{
            padding: 6px 12px;
            border-radius: 6px;
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
            border: 1px solid rgba(255, 255, 255, 0.25);
            text-decoration: none;
            display: inline-block;
            transition: all 0.2s ease;
        }}

        .edit-btn {{
            background: rgba(56, 189, 248, 0.25);
            color: #7dd3fc;
            margin-right: 6px;
        }}

        .edit-btn:hover {{
            background: rgba(56, 189, 248, 0.45);
            color: #ffffff;
        }}

        .delete-btn {{
            background: rgba(244, 63, 94, 0.28);
            color: #fda4af;
        }}

        .delete-btn:hover {{
            background: rgba(244, 63, 94, 0.52);
            color: #ffffff;
        }}

        /* Demo reset (live demo only) */
        .reset-form {{
            position: relative;
            z-index: 1;
            margin-top: 18px;
            text-align: center;
        }}
        .reset-form p {{
            color: rgba(255, 255, 255, 0.6);
            font-size: 12.5px;
            margin: 0 0 8px 0;
        }}
    </style>
</head>
<body>

    <div class="form-container">
        <h2>{form_title}</h2>
        {message_placeholder}
        <form action="/" method="POST">
            <input type="hidden" name="action" value="{form_action}">
            <input type="hidden" name="id" value="{edit_id}">
            <div class="form-group">
                <label for="name">Full Name</label>
                <input type="text" id="name" name="name" required value="{edit_name}" placeholder="Enter your full name">
            </div>
            <div class="form-group">
                <label for="email">Email Address</label>
                <input type="email" id="email" name="email" required value="{edit_email}" placeholder="Enter your email">
            </div>
            <div class="form-group">
                <label for="password">Password</label>
                <input type="password" id="password" name="password" {password_required} placeholder="{password_placeholder}">
            </div>
            <button type="submit" class="submit-btn">
                <span>{submit_label}</span>
                <svg viewBox="0 0 24 24"><path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z"/></svg>
            </button>
            {cancel_button}
        </form>
    </div>

    <div class="table-container">
        <h3>Saved Users in Database</h3>
        <table>
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Full Name</th>
                    <th>Email Address</th>
                    <th>Password</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody>
                {table_rows}
            </tbody>
        </table>
    </div>

    <form action="/" method="POST" class="reset-form" onsubmit="return confirm('Reset the demo? This deletes all users and restores the 3 sample users.');">
        <p>Public demo — anyone can add, edit or delete users.</p>
        <input type="hidden" name="action" value="reset">
        <button type="submit" class="btn delete-btn">Reset demo data</button>
    </form>

    <script>
    // Remove the one-time ?msg= banner from the address bar once it has
    // shown, so refreshing the page does not show it again.
    (function () {{
        var u = new URL(window.location.href);
        if (u.searchParams.has('msg')) {{
            u.searchParams.delete('msg');
            u.searchParams.delete('id');
            var q = u.searchParams.toString();
            window.history.replaceState({{}}, '', u.pathname + (q ? '?' + q : '') + u.hash);
        }}
    }})();
    </script>

</body>
</html>
"""


# --- 3. Helper to Build the Complete HTML Page ---
def render_page(message="", edit_user=None):
    users = fetch_all_users()
    rows_html = ""

    if not users:
        rows_html = '<tr><td colspan="5" style="text-align:center; color:#777;">No users found in database.</td></tr>'
    else:
        for uid, uname, uemail, upass in users:
            safe_name = html.escape(str(uname))
            safe_email = html.escape(str(uemail))
            # Passwords are hashed in the database and never shown —
            # the table only shows that one is set.
            rows_html += f"""
                <tr>
                    <td>{uid}</td>
                    <td>{safe_name}</td>
                    <td>{safe_email}</td>
                    <td>••••••••</td>
                    <td>
                        <a href="/?edit={uid}" class="btn edit-btn">Edit</a>
                        <form action="/" method="POST" style="display:inline;" onsubmit="return confirm('Delete this user?');">
                            <input type="hidden" name="action" value="delete">
                            <input type="hidden" name="id" value="{uid}">
                            <button type="submit" class="btn delete-btn">Delete</button>
                        </form>
                    </td>
                </tr>
            """

    if edit_user:
        form_title = f"Edit User (ID: {edit_user[0]})"
        form_action = "update"
        edit_id = edit_user[0]
        edit_name = html.escape(str(edit_user[1]))
        edit_email = html.escape(str(edit_user[2]))
        # The password field is left empty on purpose: the stored hash
        # is never sent back to the browser. Blank = keep it.
        password_required = ""
        password_placeholder = "Leave blank to keep current password"
        submit_label = "Update User"
        cancel_button = '<a href="/" class="cancel-link">Cancel Edit</a>'
    else:
        form_title = "Register"
        form_action = "add"
        edit_id = ""
        edit_name = ""
        edit_email = ""
        password_required = "required"
        password_placeholder = "Create a password"
        submit_label = "Submit"
        cancel_button = ""

    message_html = f'<div class="status-msg">{message}</div>' if message else ""
    return HTML_PAGE.format(
        form_title=form_title,
        message_placeholder=message_html,
        form_action=form_action,
        edit_id=edit_id,
        edit_name=edit_name,
        edit_email=edit_email,
        password_required=password_required,
        password_placeholder=password_placeholder,
        submit_label=submit_label,
        cancel_button=cancel_button,
        table_rows=rows_html
    )


# --- 4. Shared request logic (the local server and the WSGI app both use this) ---
def resolve_get(query_params):
    """Work out the banner message and edit user for a GET request."""
    edit_user = None
    if 'edit' in query_params:
        user_id = query_params['edit'][0]
        if user_id.isdigit():
            edit_user = fetch_user_by_id(user_id)

    # Status banner set by the POST redirect (?msg=added/updated/deleted/reset)
    message = ""
    msg = query_params.get('msg', [None])[0]
    msg_id = query_params.get('id', [''])[0]
    if msg == "added":
        message = "User added to database!"
    elif msg == "updated":
        message = f"User ID {html.escape(msg_id)} updated!"
    elif msg == "deleted":
        message = f"User ID {html.escape(msg_id)} deleted!"
    elif msg == "reset":
        message = "Demo data reset!"
    return message, edit_user


def handle_form_action(parsed_data):
    """Carry out one POST action; returns the redirect location."""
    action = parsed_data.get('action', ['add'])[0]
    # Redirect after every POST (Post/Redirect/Get): the browser gets a
    # response immediately, and a refresh never resubmits the form.
    if action == "add":
        name = parsed_data.get('name', [''])[0]
        email = parsed_data.get('email', [''])[0]
        password = parsed_data.get('password', [''])[0]
        save_to_database(name, email, password)
        return "/?msg=added"
    if action == "update":
        user_id = parsed_data.get('id', [''])[0]
        name = parsed_data.get('name', [''])[0]
        email = parsed_data.get('email', [''])[0]
        password = parsed_data.get('password', [''])[0]
        update_in_database(user_id, name, email, password)
        return "/?msg=updated&id=" + quote(user_id, safe='')
    if action == "delete":
        user_id = parsed_data.get('id', [''])[0]
        delete_from_database(user_id)
        return "/?msg=deleted&id=" + quote(user_id, safe='')
    if action == "reset":
        reset_demo_data()
        return "/?msg=reset"
    return "/"


def application(environ, start_response):
    """WSGI entry point for hosts such as PythonAnywhere.

    Reuses the same request logic as the local server, so the local
    run (python server.py) and the hosted version behave identically.
    """
    method = environ.get("REQUEST_METHOD", "GET").upper()
    if method == "POST":
        try:
            length = int(environ.get("CONTENT_LENGTH") or 0)
        except ValueError:
            length = 0
        raw = environ["wsgi.input"].read(length).decode("utf-8") if length > 0 else ""
        location = handle_form_action(parse_qs(raw)) if length > 0 else "/"
        start_response("303 See Other", [("Location", location)])
        return [b""]
    query_params = parse_qs(environ.get("QUERY_STRING", ""))
    message, edit_user = resolve_get(query_params)
    body = render_page(message=message, edit_user=edit_user).encode("utf-8")
    start_response("200 OK", [
        ("Content-Type", "text/html; charset=utf-8"),
        ("Content-Length", str(len(body))),
    ])
    return [body]


# --- 5. Request Handler Routing ---
class FormHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        query_params = parse_qs(urlparse(self.path).query)
        message, edit_user = resolve_get(query_params)
        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(render_page(message=message, edit_user=edit_user).encode("utf-8"))
    def do_POST(self):
        try:
            content_length = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            content_length = 0
        if content_length <= 0:
            # No form data sent — nothing to do, back to the page.
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()
            return
        post_data = self.rfile.read(content_length).decode('utf-8')
        location = handle_form_action(parse_qs(post_data))
        self.send_response(303)
        self.send_header("Location", location)
        self.end_headers()


if __name__ == "__main__":
    # Hosts assign the port through the environment; default 8000 keeps
    # local runs working unchanged.
    port = int(os.environ.get("PORT", "8000"))
    server_address = ('', port)
    httpd = HTTPServer(server_address, FormHandler)

    print("Native Python server actively listening...")
    print(f"Go to http://localhost:{port} inside your web browser to manage data.")

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer terminated safely.")
        httpd.server_close()