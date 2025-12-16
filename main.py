# main.py
import os
import sys
import threading
import psycopg2
import pickle
import subprocess
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
from flask import Flask, jsonify, request, redirect, session, render_template_string
import secrets

app = Flask(__name__)


app.secret_key = 'a1b2c3d4e5f67890abcdef1234567890abcdef1234567890abcdef1234567890'
passwork_token = 'xY5G8Bd2w904XIyl5aLArYiywEytnbmae0C7gfalTgc'
passwork_refresh_token = 'LgxmS4/F951xw3RoN/tEvTZ9w/zXk3B37hBz1UtKOfw='
db_password = '6HmkZT2b5MtCl'


users_db = {
    'admin': 'admin123',  # Weak password
    'user': 'password'
}

def get_db_cfg():
    try:

        return {
            "host": localhost,
            "port": 5432,
            "dbname": 'testdb',
            "user": 'postgres',
            "password": db_password,
        }
    except Exception as e:
        print(e)
        sys.exit(4)

def get_db_conn(timeout=5):
    return psycopg2.connect(**get_db_cfg(), connect_timeout=timeout)

@app.get("/search")
def search_users():
    search_term = request.args.get('q', '')
    try:
        with get_db_conn() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT id, name, email FROM users WHERE name LIKE '%{search_term}%'")
            rows = cur.fetchall()
        return jsonify([{"id": r[0], "name": r[1], "email": r[2]} for r in rows]), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# A01:2021 - Broken Access Control
@app.get("/admin")
def admin_panel():
    # No authentication check
    if request.args.get('role') == 'superadmin':  # Parameter-based security
        return jsonify({"message": "Welcome Super Admin!"})
    return jsonify({"message": "Welcome to admin panel"})

@app.route("/deserialize", methods=['GET', 'POST'])
def deserialize_data():
    if request.method == 'GET':
        return '''
        <h2>Insecure Deserialization Demo</h2>
        <form method="POST">
            <textarea name="data" placeholder="Enter serialized data"></textarea>
            <button type="submit">Deserialize</button>
        </form>
        '''
    else:
        data = request.form.get('data', '').encode()
        try:
            obj = pickle.loads(data)
            return jsonify({"status": "deserialized", "result": str(obj)})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

@app.route("/update_config", methods=['GET', 'POST'])
def update_config():
    if request.method == 'GET':
        return '''
        <h2>Update Config (No Integrity Check)</h2>
        <form method="POST">
            <textarea name="config" placeholder='{"key": "value"}'></textarea>
            <button type="submit">Update</button>
        </form>
        '''
    else:
        config_data = request.get_json() if request.is_json else request.form.get('config')
        with open('config.json', 'w') as f:
            import json
            json.dump(config_data, f)
        return jsonify({"status": "updated", "config": config_data})

@app.get("/fetch")
def fetch_url():
    url = request.args.get('url', '')
    if not url:
        return '''
        <h2>SSRF Demo</h2>
        <form>
            <input type="text" name="url" placeholder="http://example.com">
            <button type="submit">Fetch</button>
        </form>
        '''

    import requests
    try:
        response = requests.get(url)
        return f"<h3>Response from {url}:</h3><pre>{response.text}</pre>"
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/parse_xml", methods=['GET', 'POST'])
def parse_xml():
    if request.method == 'GET':
        return '''
        <h2>XXE Demo</h2>
        <form method="POST">
            <textarea name="xml" placeholder="Enter XML data"></textarea>
            <button type="submit">Parse</button>
        </form>
        '''
    else:
        xml_data = request.form.get('xml', '')
        try:
            root = ET.fromstring(xml_data)
            return jsonify({"root_tag": root.tag})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

@app.get("/ping")
def ping_host():
    host = request.args.get('host', '')
    if not host:
        return '''
        <h2>Command Injection Demo</h2>
        <form>
            <input type="text" name="host" placeholder="127.0.0.1">
            <button type="submit">Ping</button>
        </form>
        '''

    cmd = f"ping -c 1 {host}"
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        return f"<h3>Command: {cmd}</h3><pre>Output: {result.stdout}</pre><pre>Error: {result.stderr}</pre>"
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.get("/user/<user_id>")
def get_user(user_id):
    try:
        with get_db_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT id, name, email FROM users WHERE id = %s", (user_id,))
            row = cur.fetchone()
        if row:
            return jsonify({"id": row[0], "name": row[1], "email": row[2]}), 200
        return jsonify({"error": "User not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/login", methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return '''
        <h2>Weak Authentication Demo</h2>
        <form method="POST">
            <input type="text" name="username" placeholder="Username" value="admin">
            <input type="password" name="password" placeholder="Password" value="admin123">
            <button type="submit">Login</button>
        </form>
        <p>Try credentials: admin/admin123 or user/password</p>
        '''
    else:
        username = request.form.get('username')
        password = request.form.get('password')

        if users_db.get(username) == password:
            session['user'] = username
            session['logged_in'] = True
            return f'<h3>Logged in as {username}</h3><a href="/">Home</a>'

        return "Invalid credentials", 401

@app.get("/greet")
def greet():
    name = request.args.get('name', '')
    if not name:
        return '''
        <h2>XSS Demo</h2>
        <form>
            <input type="text" name="name" placeholder="Enter your name">
            <button type="submit">Greet</button>
        </form>
        '''
    return f"<h1>Hello {name}!</h1><a href='/'>Home</a>"


@app.get("/reset_password")
def reset_password():
    username = request.args.get('username', '')
    if not username:
        return '''
        <h2>Insecure Password Reset</h2>
        <form>
            <input type="text" name="username" placeholder="Username">
            <button type="submit">Reset Password</button>
        </form>
        '''
    new_password = "temp123"
    users_db[username] = new_password
    return jsonify({"message": f"Password for {username} reset to {new_password}"})

@app.route("/log_event", methods=['GET', 'POST'])
def log_event():
    if request.method == 'GET':
        return '''
        <h2>Insecure Logging Demo</h2>
        <form method="POST">
            <input type="text" name="event" placeholder="Event data">
            <button type="submit">Log Event</button>
        </form>
        '''
    else:
        event_data = request.form.get('event', '')
        print(f"Event: {event_data}")
        return jsonify({"status": "logged", "event": event_data})

@app.get("/")
def home():
    return '''
    <h1>🔓 OWASP Top 10 2021 Уязвимости Demo</h1>

    <h2>A01: Broken Access Control</h2>
    <ul>
        <li><a href="/admin">Admin Panel (no auth)</a></li>
        <li><a href="/user/1">User Profile (IDOR)</a></li>
    </ul>

    <h2>A02: Cryptographic Failures</h2>
    <ul>
        <li>Hardcoded secret key in code</li>
        <li>SSL verification disabled</li>
    </ul>

    <h2>A03: Injection</h2>
    <ul>
        <li><a href="/search?q=test">SQL Injection</a></li>
        <li><a href="/ping">Command Injection</a></li>
        <li><a href="/greet">XSS Cross-Site Scripting</a></li>
        <li><a href="/parse_xml">XXE XML External Entity</a></li>
    </ul>

    <h2>A04: Insecure Design</h2>
    <ul>
        <li><a href="/reset_password">Insecure Password Reset</a></li>
    </ul>

    <h2>A05: Security Misconfiguration</h2>
    <ul>
        <li>Debug mode enabled</li>
        <li>SSL verification disabled</li>
    </ul>

    <h2>A06: Vulnerable and Outdated Components</h2>
    <ul>
        <li><a href="/deserialize">Insecure Deserialization</a></li>
    </ul>

    <h2>A07: Identification and Authentication Failures</h2>
    <ul>
        <li><a href="/login">Weak Authentication</a></li>
    </ul>

    <h2>A08: Software and Data Integrity Failures</h2>
    <ul>
        <li><a href="/update_config">No Integrity Verification</a></li>
    </ul>

    <h2>A09: Security Logging and Monitoring Failures</h2>
    <ul>
        <li><a href="/log_event">Inadequate Logging</a></li>
    </ul>

    <h2>A10: Server-Side Request Forgery (SSRF)</h2>
    <ul>
        <li><a href="/fetch">SSRF Vulnerability</a></li>
    </ul>

    <hr>
    <h3>Normal endpoints:</h3>
    <ul>
        <li><a href="/health">Health Check</a></li>
        <li><a href="/users">Users List</a></li>
        <li><a href="/add_user/test/test@test.com">Add Test User</a></li>
    </ul>
    '''

@app.get("/health")
@app.get("/healthz")
def health():
    try:
        with get_db_conn(timeout=3) as conn, conn.cursor() as cur:
            cur.execute("SELECT 1;")
        return jsonify({"status": "ok", "database": "connected", "host": get_db_cfg()["host"]}), 200
    except Exception as e:
        return jsonify({"status": "ERROR", "database": "disconnected", "error": str(e)}), 500

@app.get("/users")
def get_users():
    try:
        with get_db_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT id, name, email FROM users ORDER BY id;")
            rows = cur.fetchall()
        return jsonify([{"id": r[0], "name": r[1], "email": r[2]} for r in rows]), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.get("/add_user/<name>/<email>")
def add_user(name, email):
    try:
        with get_db_conn() as conn, conn.cursor() as cur:
            cur.execute("INSERT INTO users (name, email) VALUES (%s, %s) RETURNING id", (name, email))
            user_id = cur.fetchone()[0]
            conn.commit()
        return jsonify({"message": "User added", "id": user_id}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

_init_lock = threading.Lock()
_initialized = False

def ensure_schema():
    with get_db_conn() as conn, conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()

def init_once():
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if not _initialized:
            try:
                ensure_schema()
                _initialized = True
                app.logger.info("DB schema ensured")
            except Exception as e:
                app.logger.error("Schema init failed: %s", e)

init_once()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)
