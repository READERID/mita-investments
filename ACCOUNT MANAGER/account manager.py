"""
================================================================================
                    MITA INVESTMENT PLATFORM - COMPLETE WORKING SYSTEM
================================================================================
Version: 2.2 - FULLY FUNCTIONAL
Fixed: All click issues, admin dashboard, user interactions
================================================================================
"""

from flask import Flask, render_template_string, redirect, url_for, request, session, jsonify  # type: ignore
from datetime import datetime, timedelta
import json, os, re, secrets, hashlib, shutil, sqlite3, time
from functools import wraps

BASE_PATH = os.path.dirname(os.path.abspath(__file__))
STATIC_PATH = os.path.join(BASE_PATH, 'static')
LOGO_FILENAME = "mita-logo.png"

def robust_setup():
    """Ensures directories exist and tries to auto-fix missing logo files."""
    if not os.path.exists(STATIC_PATH):
        os.makedirs(STATIC_PATH)

    print(f"DEBUG: Checking folders for logo...")
    target_logo = os.path.join(STATIC_PATH, LOGO_FILENAME)

    if os.path.exists(target_logo):
        return True

    search_paths = [
        BASE_PATH,
        STATIC_PATH,
        os.path.join(BASE_PATH, '..', 'static'),
        os.path.join(os.path.expanduser('~'), 'static'),
        os.path.expanduser('~')
    ]

    for folder in search_paths:
        if not folder or not os.path.exists(folder):
            continue

        files = os.listdir(folder)
        print(f"DEBUG: Searching {folder} for logo files: {files}")

        for f in files:
            f_lower = f.lower()
            if ("mita" in f_lower and "logo" in f_lower) and f != LOGO_FILENAME:
                source_path = os.path.join(folder, f)
                try:
                    if any(f_lower.endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.webp']):
                        shutil.copy2(source_path, target_logo)
                        print(f"✅ AUTO-FIX: Copied '{f}' from {folder} to '{target_logo}'")
                        return True
                except Exception as e:
                    print(f"⚠️ Tried to recover '{f}' from {folder} but failed: {e}")

    return False

# Run the robust setup before starting the app
logo_found = robust_setup()

app = Flask(__name__, 
            static_folder=STATIC_PATH,
            static_url_path='/static')

# Use a stable key to prevent logging out admin on every restart
app.secret_key = os.environ.get('SECRET_KEY', 'mita-secure-static-key-2024')

# Admin credentials
ADMIN_USERNAME = "kebly237"
ADMIN_PASSWORD = "fobang33"
ADMIN_PHONE = "679993934"
ADMIN_CODE = "0645"

# Investment constants
DAILY_RETURN_RATE = 0.25
STANDARD_PLAN_DAYS = 15
VIP_PLAN_DAYS = 30
STANDARD_BONUS_DAYS = 5
VIP_BONUS_DAYS = 15
MINIMUM_WITHDRAWAL = 1000
FALLBACK_LOGO_URL = "https://via.placeholder.com/150?text=MITA+LOGO"

PLANS = {
    'std': {
        3000: {'daily': 750, 'days': 15, 'bonus': 1000, 'bonusDays': 5},
        5000: {'daily': 1250, 'days': 15, 'bonus': 1667, 'bonusDays': 5},
        10000: {'daily': 2500, 'days': 15, 'bonus': 3333, 'bonusDays': 5},
        30000: {'daily': 7500, 'days': 15, 'bonus': 10000, 'bonusDays': 5},
        50000: {'daily': 1250, 'days': 15, 'bonus': 16667, 'bonusDays': 5},
        70000: {'daily': 17500, 'days': 15, 'bonus': 23333, 'bonusDays': 5}
    },
    'vip': {
        100000: {'daily': 25000, 'days': 30, 'bonus': 33333, 'bonusDays': 15},
        300000: {'daily': 75000, 'days': 30, 'bonus': 100000, 'bonusDays': 15},
        500000: {'daily': 125000, 'days': 30, 'bonus': 166667, 'bonusDays': 15},
        750000: {'daily': 187500, 'days': 30, 'bonus': 250000, 'bonusDays': 15},
        1000000: {'daily': 250000, 'days': 30, 'bonus': 333333, 'bonusDays': 15},
        1500000: {'daily': 375000, 'days': 30, 'bonus': 500000, 'bonusDays': 15}
    }
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

DB_DIR = os.path.join(BASE_PATH, 'data')
if not os.path.exists(DB_DIR):
    os.makedirs(DB_DIR)
DB_PATH = os.path.join(DB_DIR, 'mita.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        uid TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE, password TEXT NOT NULL,
        phone TEXT UNIQUE NOT NULL, gmail TEXT UNIQUE NOT NULL, gender TEXT,
        year TEXT, region TEXT, is_deleted INTEGER DEFAULT 0,
        deleted_at INTEGER DEFAULT NULL, created_at INTEGER NOT NULL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS deposits (
        id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL, amount INTEGER NOT NULL,
        plan TEXT NOT NULL, deposit_time INTEGER NOT NULL, bonus_claimed INTEGER DEFAULT 0,
        matured_claimed INTEGER DEFAULT 0, total_earned INTEGER DEFAULT 0,
        status TEXT DEFAULT 'active', transaction_id TEXT, bonus_status TEXT DEFAULT 'none', user_notified INTEGER DEFAULT 0,
        bonus_withdrawn INTEGER DEFAULT 0, matured_withdrawn INTEGER DEFAULT 0,
        FOREIGN KEY (uid) REFERENCES users(uid))''')
    c.execute('''CREATE TABLE IF NOT EXISTS withdrawals (
        id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL, amount INTEGER NOT NULL,
        date INTEGER NOT NULL, FOREIGN KEY (uid) REFERENCES users(uid))''')
    c.execute('''CREATE TABLE IF NOT EXISTS sessions (
        token TEXT PRIMARY KEY, uid TEXT NOT NULL, created_at INTEGER NOT NULL,
        expires_at INTEGER NOT NULL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY, value TEXT)''')
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('admin_mtn', ''), ('admin_orange', '')")
    conn.commit()
    migrate_db_schema(conn)
    conn.close()


def migrate_db_schema(conn):
    def existing_columns(table):
        return [row['name'] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]

    deposits_cols = existing_columns('deposits')
    if 'uid' not in deposits_cols:
        conn.execute('ALTER TABLE deposits ADD COLUMN uid TEXT')
        if 'user_id' in deposits_cols:
            conn.execute('UPDATE deposits SET uid = user_id WHERE uid IS NULL OR uid = ""')
        print('DEBUG: Added missing deposits.uid column')
    if 'plan' not in deposits_cols:
        conn.execute('ALTER TABLE deposits ADD COLUMN plan TEXT')
        print('DEBUG: Added missing deposits.plan column')
    if 'deposit_time' not in deposits_cols:
        conn.execute('ALTER TABLE deposits ADD COLUMN deposit_time INTEGER')
        print('DEBUG: Added missing deposits.deposit_time column')
    if 'bonus_claimed' not in deposits_cols:
        conn.execute('ALTER TABLE deposits ADD COLUMN bonus_claimed INTEGER DEFAULT 0')
        print('DEBUG: Added missing deposits.bonus_claimed column')
    if 'matured_claimed' not in deposits_cols:
        conn.execute('ALTER TABLE deposits ADD COLUMN matured_claimed INTEGER DEFAULT 0')
        print('DEBUG: Added missing deposits.matured_claimed column')
    if 'total_earned' not in deposits_cols:
        conn.execute('ALTER TABLE deposits ADD COLUMN total_earned INTEGER DEFAULT 0')
        print('DEBUG: Added missing deposits.total_earned column')
    if 'status' not in deposits_cols:
        conn.execute("ALTER TABLE deposits ADD COLUMN status TEXT DEFAULT 'active'")
    if 'user_notified' not in deposits_cols:
        conn.execute("ALTER TABLE deposits ADD COLUMN user_notified INTEGER DEFAULT 0")
    if 'transaction_id' not in deposits_cols:
        conn.execute("ALTER TABLE deposits ADD COLUMN transaction_id TEXT")
    if 'bonus_status' not in deposits_cols:
        conn.execute("ALTER TABLE deposits ADD COLUMN bonus_status TEXT DEFAULT 'none'")
    if 'bonus_withdrawn' not in deposits_cols:
        conn.execute('ALTER TABLE deposits ADD COLUMN bonus_withdrawn INTEGER DEFAULT 0')
    if 'matured_withdrawn' not in deposits_cols:
        conn.execute('ALTER TABLE deposits ADD COLUMN matured_withdrawn INTEGER DEFAULT 0')
    conn.commit()

def hash_password(password):
    salt = secrets.token_hex(16)
    hashed = hashlib.sha256((salt + password).encode()).hexdigest()
    # Using pbkdf2 for better security against modern hardware
    dk = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return f"{salt}:{dk.hex()}"

def verify_password(stored, provided):
    try:
        salt, hashed = stored.split(':')
        dk = hashlib.pbkdf2_hmac('sha256', provided.encode(), salt.encode(), 100000)
        return dk.hex() == hashed
    except: return False

def generate_uid():
    conn = get_db()
    while True:
        uid = str(secrets.randbelow(90000000) + 10000000)
        if not conn.execute('SELECT 1 FROM users WHERE uid = ?', (uid,)).fetchone():
            conn.close()
            return uid

def ensure_admin_exists():
    """Ensure admin user exists in database on startup"""
    conn = get_db()
    # Include UID in the search to prevent trying to insert a duplicate ID
    admin = conn.execute('SELECT * FROM users WHERE uid = ? OR username = ? OR phone LIKE ?', 
                        ("10000001", ADMIN_USERNAME, f'%{ADMIN_PHONE[-9:]}')).fetchone()

    hashed_pwd = hash_password(ADMIN_PASSWORD)
    now = int(time.time() * 1000)

    if not admin:
        uid = "10000001"
        try:
            conn.execute('''INSERT INTO users (uid, username, password, phone, gmail, gender, year, region, created_at, is_deleted) 
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)''',
                        (uid, ADMIN_USERNAME, hashed_pwd, ADMIN_PHONE, 
                         "admin@mita.com", "male", "1990", "Littoral", now))
            conn.commit()
            print(f"✅ Created fresh admin: {ADMIN_USERNAME}")
        except Exception as e:
            print(f"❌ Error creating admin: {e}")
    else:
        # Update existing admin record and ensure it is NOT marked as deleted
        conn.execute('UPDATE users SET username=?, password=?, phone=?, is_deleted=0, deleted_at=NULL WHERE uid=?', 
                     (ADMIN_USERNAME, hashed_pwd, ADMIN_PHONE, admin['uid']))
        conn.commit()
        print(f"🔄 Admin credentials synchronized: {ADMIN_USERNAME}")
    conn.close()

def create_session_token(uid):
    token = secrets.token_hex(32)
    now = int(time.time()); expires = now + (7 * 24 * 60 * 60)
    conn = get_db()
    conn.execute('INSERT INTO sessions (token, uid, created_at, expires_at) VALUES (?,?,?,?)', (token, uid, now, expires))
    conn.commit(); conn.close()
    return token

def get_uid_from_token(token):
    if not token: return None
    now = int(time.time())
    conn = get_db()
    row = conn.execute('SELECT uid FROM sessions WHERE token = ? AND expires_at > ?', (token, now)).fetchone()
    conn.close()
    return row['uid'] if row else None

def is_admin(user_row):
    """Centralized check to identify if a user row represents the admin."""
    if not user_row: return False
    # Check by username, phone suffix, or the hardcoded admin UID
    return (user_row['username'] == ADMIN_USERNAME.lower() or 
            str(user_row['phone']).endswith(ADMIN_PHONE[-9:]) or 
            str(user_row['uid']) == '10000001')

@app.before_request
def before_request_sync():
    """Sync token-based authentication to Flask session for server-side validation"""
    if request.path.startswith('/static') or request.path == '/':
        return
    
    token = request.headers.get('X-Session-Token') or request.cookies.get('session_token')

    if token:
        uid = get_uid_from_token(token)
        if uid:
            session['uid'] = uid
            # Persistently restore admin session flag if the token belongs to the admin
            if not session.get('admin_logged_in'):
                conn = get_db()
                user = conn.execute('SELECT uid, username, phone FROM users WHERE uid = ?', (uid,)).fetchone()
                conn.close()
                if is_admin(user):
                    session['admin_logged_in'] = True

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            token = request.headers.get('X-Session-Token') or request.cookies.get('session_token')
            if token:
                uid = get_uid_from_token(token)
                if uid:
                    conn = get_db()
                    user = conn.execute('SELECT uid, username, phone FROM users WHERE uid = ?', (uid,)).fetchone()
                    conn.close()
                    if is_admin(user):
                        session['admin_logged_in'] = True
            if not session.get('admin_logged_in'):
                return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated_function

def calculate_user_balance(uid):
    conn = get_db()
    deposits = conn.execute("SELECT amount, plan, deposit_time, bonus_claimed, matured_claimed FROM deposits WHERE uid = ? AND status = 'active'", (uid,)).fetchall()
    withdrawals = conn.execute('SELECT SUM(amount) as total FROM withdrawals WHERE uid = ?', (uid,)).fetchone()
    conn.close()
    
    total_withdrawn = (withdrawals['total'] or 0)
    total_matured_earnings = 0
    now_ms = int(time.time() * 1000)

    for d in deposits:
        plan_info = PLANS.get(d['plan'], {}).get(d['amount'])
        if not plan_info: continue

        plan_days = plan_info['days']
        elapsed_days = (now_ms - d['deposit_time']) // 86400000
        
        if d['bonus_claimed']:
            total_matured_earnings += plan_info['bonus']

        # 2. Add Principal + 25% daily Interest if plan has fully matured
        if elapsed_days >= plan_days:
            if not d['matured_claimed']:
                interest = d['amount'] * 0.25 * plan_days
                total_matured_earnings += (d['amount'] + interest)

    return max(0, int(total_matured_earnings - total_withdrawn))

init_db()
ensure_admin_exists()

def get_logo_url():
    static_path = os.path.join(app.static_folder, LOGO_FILENAME)
    if os.path.exists(static_path):
        mtime = int(os.path.getmtime(static_path))
        return f"/static/{LOGO_FILENAME}?v={mtime}"
    return FALLBACK_LOGO_URL

def validate_gmail(email):
    if not email: return False
    email = email.lower().strip()
    return email.endswith('@gmail.com') and '@' in email and ' ' not in email

# ============================================================================
# COMPLETE CSS STYLES
# ============================================================================

LAYOUT = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MITA Investment Platform</title>
    <link rel="shortcut icon" href="{{ logo_url }}" type="image/png">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/tabler-icons@latest/iconfont/tabler-icons.min.css">
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800;900&display=swap');
    
    * { margin: 0; padding: 0; box-sizing: border-box; }
    
    body, html {
        margin: 0;
        padding: 0;
        height: 100%;
        font-family: 'Poppins', sans-serif;
        background: url('https://images.unsplash.com/photo-1441974231531-c6227db76b6e?ixlib=rb-1.2.1&auto=format&fit=crop&w=1351&q=80') no-repeat center center fixed;
        background-size: cover;
        color: white;
        overflow-x: hidden;
    }
    
    .overlay {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: linear-gradient(135deg, rgba(0, 0, 0, 0.75) 0%, rgba(0, 0, 0, 0.6) 100%);
        z-index: 1;
        pointer-events: none;
    }
    
    .main-content {
        position: relative;
        z-index: 10;
        padding: 100px 20px 90px 20px;
        min-height: 100vh;
    }
    
    .header {
        position: fixed;
        top: 0;
        width: 100%;
        height: 80px;
        background: rgba(0, 0, 0, 0.95);
        backdrop-filter: blur(10px);
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 0 30px;
        z-index: 100;
        border-bottom: 2px solid rgba(0, 212, 255, 0.3);
    }
    
    .search-input {
        background: rgba(255, 255, 255, 0.1);
        border: 1px solid rgba(0, 212, 255, 0.5);
        border-radius: 30px;
        padding: 10px 20px;
        color: white;
        width: 280px;
        outline: none;
    }
    
    .search-input:focus {
        border-color: #00d4ff;
        box-shadow: 0 0 15px rgba(0, 212, 255, 0.3);
    }
    
    .top-timer {
        background: linear-gradient(135deg, #00d4ff, #0099cc);
        padding: 8px 20px;
        border-radius: 40px;
        font-size: 22px;
        font-weight: bold;
        font-family: monospace;
        cursor: pointer;
    }
    
    .balance {
        background: linear-gradient(135deg, #ff9800, #f57c00);
        padding: 8px 20px;
        border-radius: 40px;
        font-weight: bold;
        font-size: 18px;
        cursor: pointer;
    }
    
    .sidebar {
        position: fixed;
        top: 80px;
        height: calc(100% - 155px);
        width: 380px;
        background: linear-gradient(135deg, rgba(10, 31, 45, 0.98), rgba(5, 20, 35, 0.98));
        backdrop-filter: blur(20px);
        transition: 0.4s cubic-bezier(0.68, -0.55, 0.265, 1.55);
        z-index: 1000;
        padding: 30px;
        overflow-y: auto;
    }

    body.white-theme .sidebar {
        background: linear-gradient(135deg, #e8f2ff, #ffffff) !important;
        color: #111;
        border: 1px solid rgba(0, 102, 204, 0.2);
    }

    body.black-theme .sidebar { background: linear-gradient(180deg, #000, #0a0a0a) !important; color: #fff; border: 1px solid rgba(255, 255, 255, 0.15); }
    
    #menu-sidebar { left: 0; border-radius: 0 25px 25px 0; }
    #profile-sidebar { right: 0; border-radius: 25px 0 0 25px; }
    
    .side-item {
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.08), rgba(255, 255, 255, 0.03));
        padding: 14px 20px;
        margin-bottom: 12px;
        border-radius: 15px;
        cursor: pointer;
        transition: all 0.3s ease;
        border: 1px solid rgba(255, 255, 255, 0.1);
    }
    
    .side-item:hover {
        background: linear-gradient(135deg, #00d4ff, #0099cc);
        transform: translateX(8px);
    }
    
    .glass-card {
        background: rgba(255, 255, 255, 0.08);
        backdrop-filter: blur(25px);
        padding: 35px;
        border-radius: 40px;
        max-width: 1100px;
        margin: 0 auto;
        border: 1px solid rgba(255, 255, 255, 0.2);
    }
    
    .btn-deposit, .btn-withdraw, .btn-logout-red {
        width: 100%;
        padding: 16px;
        border-radius: 50px;
        font-weight: bold;
        cursor: pointer;
        margin-top: 20px;
        border: none;
        font-size: 16px;
        transition: all 0.3s ease;
    }
    
    .btn-deposit { background: linear-gradient(135deg, #00d4ff, #0099cc); color: white; }
    .btn-withdraw { background: linear-gradient(135deg, #ff9800, #f57c00); color: white; }
    .btn-logout-red { background: linear-gradient(135deg, #ff0000, #cc0000); color: white; }
    
    input, select {
        width: 100%;
        padding: 14px;
        margin-top: 12px;
        border-radius: 15px;
        border: 1px solid rgba(255, 255, 255, 0.2);
        background: rgba(255, 255, 255, 0.1);
        color: white;
    }
    
    .phone-number-wrapper {
        display: flex;
        align-items: center;
        border: 1px solid rgba(255, 255, 255, 0.2);
        border-radius: 15px;
        background: rgba(255, 255, 255, 0.1);
        margin-top: 12px;
    }
    
    .phone-prefix {
        background: linear-gradient(135deg, #00d4ff, #0099cc);
        padding: 14px 18px;
        border-radius: 15px 0 0 15px;
        font-weight: bold;
    }
    
    .phone-with-prefix {
        margin-top: 0 !important;
        border-radius: 0 15px 15px 0 !important;
    }
    
    /* Plan selector */
    .plan-container {
        display: flex;
        gap: 20px;
        margin: 25px 0;
    }
    
    .plan-box {
        flex: 1;
        padding: 18px;
        border-radius: 20px;
        background: rgba(255, 255, 255, 0.1);
        cursor: pointer;
        text-align: center;
        transition: all 0.3s ease;
    }
    
    .plan-box.active {
        border: 2px solid #00d4ff;
        background: linear-gradient(135deg, rgba(0, 212, 255, 0.2), rgba(0, 153, 204, 0.1));
    }
    
    /* Price scroller */
    .price-scroller {
        background: rgba(255, 255, 255, 0.1);
        border-radius: 25px;
        margin: 20px 0;
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 15px 25px;
    }
    
    .arrow-btn {
        font-size: 28px;
        cursor: pointer;
        color: #00d4ff;
        padding: 8px 20px;
    }
    
    .price-display {
        font-size: 28px;
        font-weight: bold;
        background: linear-gradient(135deg, #00d4ff, #fff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    /* Withdrawable and bonus boxes */
    .withdrawable-amount {
        background: linear-gradient(135deg, #ff9800, #f57c00);
        padding: 20px;
        border-radius: 25px;
        margin: 25px 0;
        text-align: center;
        cursor: pointer;
    }
    
    .bonus-box {
        background: linear-gradient(135deg, #667eea, #764ba2);
        border-radius: 25px;
        padding: 25px;
        margin-top: 25px;
        text-align: center;
        cursor: pointer;
        border: 2px solid gold;
    }
    
    .bonus-box.disabled {
        opacity: 0.5;
        cursor: not-allowed;
    }
    
    .bonus-countdown {
        font-size: 12px;
        margin-top: 10px;
        background: rgba(0, 0, 0, 0.5);
        padding: 8px;
        border-radius: 15px;
    }
    
    /* Tables */
    .deposit-table-container {
        max-height: 400px;
        overflow-y: auto;
        margin-top: 25px;
    }
    
    table {
        width: 100%;
        border-collapse: collapse;
    }
    
    th, td {
        padding: 12px;
        text-align: center;
        border-bottom: 1px solid rgba(255, 255, 255, 0.1);
    }
    
    th {
        background: rgba(0, 212, 255, 0.2);
    }
    
    .countdown-badge {
        background: rgba(0, 0, 0, 0.5);
        padding: 3px 8px;
        border-radius: 20px;
        font-size: 11px;
    }
    
    /* Footer */
    .footer {
        position: fixed;
        bottom: 0;
        width: 100%;
        height: 75px;
        background: rgba(0, 0, 0, 0.95);
        backdrop-filter: blur(10px);
        display: flex;
        justify-content: space-around;
        align-items: center;
        z-index: 100;
        border-top: 2px solid rgba(0, 212, 255, 0.3);
    }
    
    .footer > div {
        cursor: pointer;
        text-align: center;
        padding: 10px;
        border-radius: 15px;
        flex: 1;
    }
    
    .footer > div:hover {
        background: rgba(0, 212, 255, 0.2);
    }
    
    .home-circle {
        width: 85px;
        height: 85px;
        background: linear-gradient(135deg, #00d4ff, #0099cc);
        border-radius: 50%;
        margin-top: -50px;
        display: flex;
        justify-content: center;
        align-items: center;
        cursor: pointer;
        border: 4px solid white;
    }
    
    .home-circle:hover {
        transform: rotate(360deg) scale(1.1);
    }
    
    /* Logo indicators */
    .logo-indicator {
        height: 50px;
        opacity: 0.4;
        transition: all 0.3s ease;
        background: rgba(255, 255, 255, 0.1);
        padding: 8px 15px;
        border-radius: 15px;
    }
    
    .logo-active {
        opacity: 1 !important;
        transform: scale(1.15);
        background: rgba(0, 212, 255, 0.2);
    }
    
    /* Auth buttons */
    .top-right-btns {
        position: fixed;
        top: 20px;
        right: 30px;
        z-index: 1000;
        display: flex;
        gap: 15px;
    }

    .search-input-wrapper {
        position: relative;
        width: 100%;
    }

    .search-input-wrapper i {
        position: absolute;
    left: 18px;
        top: 50%;
        transform: translateY(-50%);
        color: #00d4ff;
    font-size: 18px;
        pointer-events: none;
    }

    .search-input {
        width: 100%;
        padding: 18px 24px 18px 56px;
        border-radius: 20px;
        border: 1px solid rgba(0, 212, 255, 0.3);
        background: rgba(0, 0, 0, 0.4);
        color: white;
        font-size: 16px;
        outline: none;
        transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
        box-shadow: inset 0 2px 10px rgba(0,0,0,0.5);
    }

    .search-input:focus {
        border-color: #00d4ff;
        background: rgba(0, 0, 0, 0.6);
        box-shadow: 0 0 25px rgba(0, 212, 255, 0.3), inset 0 2px 10px rgba(0,0,0,0.5);
        transform: scale(1.02);
    }

    .search-suggestions {
        margin-top: 10px;
        background: rgba(0, 0, 0, 0.85);
        border: 1px solid rgba(0, 212, 255, 0.25);
        border-radius: 18px;
        overflow: hidden;
        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.3);
    }

    .search-suggestion {
        padding: 12px 18px;
        cursor: pointer;
        color: white;
        font-size: 14px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.06);
        transition: background 0.2s;
    }

    .search-suggestion:last-child { border-bottom: none; }
    .search-suggestion:hover { background: rgba(0, 212, 255, 0.16); }
    
    .auth-btn {
        background: rgba(0, 0, 0, 0.6);
        color: white;
        border: 2px solid #00d4ff;
        padding: 10px 25px;
        border-radius: 40px;
        cursor: pointer;
        font-weight: bold;
    }
    
    .lang-box, .theme-box {
        display: inline-block;
        padding: 10px 25px;
        background: rgba(255, 255, 255, 0.1);
        border: 2px solid #00d4ff;
        border-radius: 40px;
        cursor: pointer;
        margin: 10px;
    }
    
    .gender-selector {
        display: flex;
        gap: 15px;
        margin: 20px 0;
    }
    
    .gender-btn {
        flex: 1;
        padding: 12px;
        background: rgba(255, 255, 255, 0.1);
        border: 2px solid #00d4ff;
        border-radius: 15px;
        cursor: pointer;
        text-align: center;
    }
    
    .gender-btn.active {
        background: linear-gradient(135deg, #00d4ff, #0099cc);
    }
    
    .security-box {
        background: rgba(0, 212, 255, 0.1);
        border-radius: 25px;
        padding: 25px;
        margin-bottom: 25px;
        border: 2px solid rgba(0, 212, 255, 0.3);
    }
    
    .info-note {
        background: rgba(255, 152, 0, 0.15);
        border-left: 4px solid #ff9800;
        padding: 12px;
        margin: 15px 0;
        border-radius: 12px;
        font-size: 12px;
    }
    
    .email-hint {
        font-size: 11px;
        color: #00d4ff;
        margin-top: 5px;
        display: block;
    }
    
    .toast-notification {
        position: fixed;
        bottom: 30px;
        right: 15px;
        max-width: 260px;
        background: rgba(5, 12, 25, 0.95);
        backdrop-filter: blur(8px);
        border: 1px solid rgba(255,255,255,0.1);
        color: white;
        padding: 10px 16px;
        border-radius: 12px;
        z-index: 9999;
        font-weight: 600;
        box-shadow: 0 6px 20px rgba(0,0,0,0.3);
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 13px;
        line-height: 1.4;
        animation: slideInRight 0.35s ease forwards;
    }
    
    @keyframes slideInRight {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    
    @keyframes highlightPulse {
        0% { background-color: rgba(0, 212, 255, 0); }
        50% { background-color: rgba(0, 212, 255, 0.3); }
        100% { background-color: rgba(0, 212, 255, 0); }
    }
    
    .highlight-item {
        animation: highlightPulse 1s ease-in-out 3;
    }
    
    .mita-logo-small { height: 40px; border-radius: 10px; }
    .mita-logo-medium { height: 50px; border-radius: 12px; margin-bottom: 10px; }
    .mita-logo-large { height: 100px; border-radius: 20px; margin: 0 auto 20px auto; display: block; }
    .sidebar-header-brand { text-align: center; padding-bottom: 15px; border-bottom: 1px solid rgba(0, 212, 255, 0.2); margin-bottom: 20px; }

    @media (max-width: 768px) { .glass-card { padding: 20px; } .sidebar { width: 100%; } }
</style>

<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">

<script>
    function showToast(message, type) {
        document.querySelectorAll('.toast-notification').forEach(e => e.remove());
        const toast = document.createElement('div');
        toast.className = 'toast-notification';
        toast.style.background = type === 'success' 
            ? 'linear-gradient(135deg, #00d4ff, #0099cc)' 
            : 'linear-gradient(135deg, #ff4444, #cc0000)';
        toast.innerHTML = `<i class="fas ${type === 'success' ? 'fa-check-circle' : 'fa-exclamation-circle'}" style="font-size:14px;flex-shrink:0;"></i><span style="line-height:1.4;">${message}</span>`;
        document.body.appendChild(toast);
        setTimeout(() => {
            toast.style.transition = 'opacity 0.3s, transform 0.3s';
            toast.style.opacity = '0';
            toast.style.transform = 'translateX(20px)';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    // Prevent UI freezing by catching global script errors
    window.onerror = function(msg, url, line) {
        console.error("JS Error: " + msg + " at line " + line);
        return false;
    };
</script>
</head>
<body>
"""

# ============================================================================
# ADMIN DASHBOARD HTML
# ============================================================================

ADMIN_DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MITA Admin Dashboard</title>
    <link rel="shortcut icon" href="{{ logo_url }}" type="image/png">
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Inter', sans-serif;
            background: linear-gradient(135deg, #0a0f1e, #0a1a2a);
            min-height: 100vh;
            color: #fff;
        }
        .header {
            background: rgba(0, 0, 0, 0.4);
            backdrop-filter: blur(20px);
            padding: 10px 40px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 2px solid rgba(0, 212, 255, 0.3);
            position: sticky;
            top: 0;
            z-index: 100;
        }
        .logo-icon {
            width: 55px;
            height: 55px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 28px;
        }
        .title { font-size: 26px; font-weight: 800; }
        .title span { background: linear-gradient(135deg, #00d4ff, #0099cc); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .admin-badge { background: linear-gradient(135deg, #ff6b6b, #ee5a24); padding: 6px 18px; border-radius: 30px; font-size: 12px; margin-left: 12px; }
        .logout-btn { background: rgba(255, 255, 255, 0.1); color: white; padding: 12px 30px; border-radius: 40px; text-decoration: none; }
        .container { max-width: 1400px; margin: 0 auto; padding: 30px; }
        .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 25px; margin-bottom: 40px; }
        .stat-card { background: rgba(255, 255, 255, 0.05); border-radius: 25px; padding: 25px; cursor: pointer; border: 1px solid rgba(0, 212, 255, 0.2); transition: all 0.3s; }
        .stat-card:hover { transform: translateY(-8px); border-color: #00d4ff; }
        .stat-icon { font-size: 45px; color: #00d4ff; }
        .stat-value { font-size: 38px; font-weight: 800; background: linear-gradient(135deg, #fff, #00d4ff); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .section { background: rgba(255, 255, 255, 0.03); border-radius: 25px; padding: 30px; margin-bottom: 30px; }
        .section-title { font-size: 22px; font-weight: 700; display: flex; align-items: center; gap: 12px; margin-bottom: 25px; border-bottom: 2px solid rgba(0, 212, 255, 0.3); padding-bottom: 15px; }
        .search-box { position: relative; margin-bottom: 25px; }
        .search-box input { background: rgba(255, 255, 255, 0.12); border: 2px solid rgba(0, 212, 255, 0.25); padding: 14px 25px 14px 50px; border-radius: 50px; color: white; width: 100%; }
        .search-box i { position: absolute; left: 22px; top: 50%; transform: translateY(-50%); color: #00d4ff; }
        table { width: 100%; border-collapse: collapse; background: rgba(0, 0, 0, 0.15); border-radius: 20px; overflow: hidden; }
        th { text-align: left; padding: 16px; background: rgba(0, 212, 255, 0.18); color: #00d4ff; }
        td { padding: 16px; border-bottom: 1px solid rgba(255, 255, 255, 0.08); color: #f0f8ff; }
        tr:hover td { background: rgba(0, 212, 255, 0.12); }
        .password-cell { display: flex; align-items: center; gap: 10px; cursor: pointer; }
        .btn { padding: 8px 18px; border: none; border-radius: 12px; cursor: pointer; margin: 0 5px; }
        .btn-primary { background: linear-gradient(135deg, #00d4ff, #0099cc); color: white; }
        .btn-danger { background: linear-gradient(135deg, #ff6b6b, #ee5a24); color: white; }
        .charts-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(450px, 1fr)); gap: 25px; margin-bottom: 30px; }
        .chart-card { background: rgba(255, 255, 255, 0.03); border-radius: 25px; padding: 25px; }
        .fraud-section { background: linear-gradient(135deg, rgba(255, 0, 0, 0.08), rgba(255, 100, 0, 0.05)); border-left: 5px solid #ff4444; }
        .fraud-score { padding: 5px 12px; border-radius: 30px; display: inline-block; font-weight: bold; }
        .score-high { background: linear-gradient(135deg, #ff4444, #cc0000); }
        .score-medium { background: linear-gradient(135deg, #ffaa00, #ff8800); color: #333; }
        .score-low { background: linear-gradient(135deg, #00cc44, #009933); }
        .modal { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0, 0, 0, 0.95); z-index: 1000; justify-content: center; align-items: center; }
        .modal-content { background: linear-gradient(135deg, #0a1f2d, #0a1525); border-radius: 30px; max-width: 600px; width: 90%; padding: 35px; border: 2px solid rgba(0, 212, 255, 0.3); }
        .close { float: right; font-size: 32px; cursor: pointer; color: #ff6b6b; }
        @media (max-width: 768px) { .charts-row { grid-template-columns: 1fr; } .stats-grid { grid-template-columns: 1fr; } }
    </style>
</head>
<body>
    <div class="header">
        <div style="display: flex; align-items: center; gap: 15px;">
            <div class="logo-icon"><img src="{{ logo_url }}" style="height:50px; border-radius:12px;"></div>
            <div class="title">MITA <span>Investment</span><span class="admin-badge">ADMIN</span></div>
        </div>
        <a href="/admin/logout" class="logout-btn"><i class="fas fa-sign-out-alt"></i> Logout</a>
    </div>
    <div class="container">
        <div class="stats-grid">
            <div class="stat-card"><div class="stat-icon"><i class="fas fa-users"></i></div><div class="stat-value" id="totalUsers">0</div><div>Total Users</div></div>
            <div class="stat-card"><div class="stat-icon"><i class="fas fa-wallet"></i></div><div class="stat-value" id="totalDeposits">0 FCFA</div><div>Total Deposits</div></div>
            <div class="stat-card"><div class="stat-icon"><i class="fas fa-money-bill-wave"></i></div><div class="stat-value" id="totalWithdrawals">0 FCFA</div><div>Total Withdrawals</div></div>
            <div class="stat-card"><div class="stat-icon"><i class="fas fa-chart-line"></i></div><div class="stat-value" id="activeInvestments">0</div><div>Active Investments</div></div>
        </div>

    <div class="section" style="border-left: 5px solid #00d4ff; background: rgba(0, 212, 255, 0.05);">
        <div class="section-title"><i class="fas fa-hourglass-half"></i> Pending Deposit Verifications</div>
        <table><thead><tr><th>User</th><th>Amount</th><th>Plan</th><th>Transaction ID</th><th>Date</th><th>Actions</th></tr></thead><tbody id="pendingDepBody"></tbody></table>
    </div>

    <div class="section" style="border-left: 5px solid #a78bfa; background: rgba(167, 139, 250, 0.05);">
        <div class="section-title"><i class="fas fa-gift"></i> Bonus Claim Requests</div>
        <table><thead><tr><th>User</th><th>Phone</th><th>Bonus Amount</th><th>Deposit Details</th><th>Actions</th></tr></thead><tbody id="pendingBonBody"></tbody></table>
    </div>

        <div class="section"><div class="section-title"><i class="fas fa-shield-alt"></i> Admin Payment Numbers</div>
            <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 20px;">
                <div style="background: rgba(0, 212, 255, 0.08); padding: 20px; border-radius: 15px; border-left: 4px solid #00d4ff;">
                    <label style="font-weight: bold; color: #00d4ff;">MTN Number</label>
                    <div style="display: flex; gap: 10px; margin-top: 10px;">
                        <input type="text" id="adminMTN" placeholder="+237 6XX XXX XXX" maxlength="15" style="flex: 1;">
                        <button class="btn btn-primary" onclick="saveAdminMTN()">Save</button>
                    </div>
                    <small style="color: #aaa;">Users paying via MTN will use this number</small>
                </div>
                <div style="background: rgba(255, 152, 0, 0.08); padding: 20px; border-radius: 15px; border-left: 4px solid #ff9800;">
                    <label style="font-weight: bold; color: #ff9800;">ORANGE Number</label>
                    <div style="display: flex; gap: 10px; margin-top: 10px;">
                        <input type="text" id="adminORANGE" placeholder="+237 6XX XXX XXX" maxlength="15" style="flex: 1;">
                        <button class="btn btn-primary" onclick="saveAdminORANGE()">Save</button>
                    </div>
                    <small style="color: #aaa;">Users paying via ORANGE will use this number</small>
                </div>
            </div>
        </div>
        <div class="charts-row">
            <div class="chart-card"><div class="section-title"><i class="fas fa-chart-pie"></i> Investment Distribution</div><canvas id="investmentChart"></canvas></div>
            <div class="chart-card"><div class="section-title"><i class="fas fa-chart-bar"></i> Top 5 Users</div><canvas id="topUsersChart"></canvas></div>
        </div>
        <div class="section fraud-section"><div class="section-title"><i class="fas fa-exclamation-triangle"></i> Fraud Detection</div>
            <table><thead><tr><th>Username</th><th>Phone</th><th>Gmail</th><th>Invested</th><th>Withdrawn</th><th>Risk</th><th>Flags</th><th>Action</th></tr></thead><tbody id="fraudBody"></tbody></table>
        </div>
        <div class="section"><div class="section-title"><i class="fas fa-users"></i> User Management</div>
            <div class="search-box"><i class="fas fa-search"></i><input type="text" id="userSearch" placeholder="Search users..." onkeyup="loadUsers()"></div>
            <table><thead><tr><th>Username</th><th>Password</th><th>UID</th><th>Phone</th><th>Gmail</th><th>Region</th><th>Invested</th><th>Actions</th></tr></thead><tbody id="usersBody"></tbody></table>
        </div>
        <div class="section"><div class="section-title"><i class="fas fa-trash-alt"></i> Deleted Accounts Management</div>
            <table><thead><tr><th>Username</th><th>Phone</th><th>Deleted Date</th><th>Actions</th></tr></thead><tbody id="deletedUsersBody"></tbody></table>
        </div>
        <div class="section"><div class="section-title"><i class="fas fa-history"></i> Recent Transactions</div>
            <table><thead><tr><th>Date</th><th>User</th><th>Type</th><th>Amount</th></tr></thead><tbody id="transBody"></tbody></table>
        </div>
    </div>
    <div id="userModal" class="modal"><div class="modal-content"><span class="close" onclick="closeModal()">&times;</span><div id="modalContent"></div></div></div>
    <script>
        let investmentChart, topUsersChart;
        
        async function apiAdminCall(endpoint, method = 'GET', body = null) {
            const token = localStorage.getItem('session_token');
            try {
                const res = await fetch('/api/admin' + endpoint, {
                    method: method,
                    headers: { 'Content-Type': 'application/json', 'X-Session-Token': token || '' },
                    credentials: 'include',
                    body: body ? JSON.stringify(body) : null
                });
                if (res.status === 401) { window.location.href = '/'; return { success: false }; }
                return await res.json();
            } catch (e) {
                console.error("Admin API Error:", e);
                return { success: false };
            }
        }

        function copyToClipboard(text) { navigator.clipboard.writeText(text); alert('Copied!'); }
        function togglePassword(el, pwd) { 
            let span = el.parentElement.querySelector('.password-text');
            if (span.innerText === '••••') { span.innerText = pwd; el.innerHTML = '<i class="fas fa-eye-slash"></i>'; }
            else { span.innerText = '••••'; el.innerHTML = '<i class="fas fa-eye"></i>'; }
        }
        
        async function loadUsers() {
            const search = (document.getElementById('userSearch')?.value || '').toLowerCase();
            const data = await apiAdminCall('/all-data?search=' + search);
            if (!data.success) return;

            const users = data.users;
            const deletedUsers = data.deleted_users;

            if(document.getElementById('totalUsers')) document.getElementById('totalUsers').innerText = users.length + deletedUsers.length;
            document.getElementById('totalDeposits').innerText = data.stats.total_deposits.toLocaleString() + ' FCFA';
            document.getElementById('totalWithdrawals').innerText = data.stats.total_withdrawals.toLocaleString() + ' FCFA';
            document.getElementById('activeInvestments').innerText = data.stats.active_investments;
            
            document.getElementById('pendingDepBody').innerHTML = data.pending_deposits.map(d => `<tr><td><strong>${d.username}</strong></td><td>${d.amount.toLocaleString()}</td><td>${d.plan}</td><td><code style="background:#222;padding:4px 8px;border-radius:6px;">${d.transaction_id}</code></td><td>${new Date(d.date).toLocaleString()}</td><td><button class="btn btn-primary" onclick="verifyDeposit(${d.id},'success')">Approve</button><button class="btn btn-danger" onclick="verifyDeposit(${d.id},'fail')">Reject</button></td></tr>`).join('');
            document.getElementById('pendingBonBody').innerHTML = data.pending_bonuses.map(b => `<tr><td><strong>${b.username}</strong></td><td>${b.phone}</td><td style="color:#4ade80;font-weight:bold;">${b.bonus_amount.toLocaleString()} FCFA</td><td>${b.plan} - ${b.amount.toLocaleString()} FCFA</td><td><button class="btn btn-primary" onclick="verifyBonus(${b.id})">Bonus Paid & Claimed</button></td></tr>`).join('');

            let tbody = document.getElementById('usersBody');
            tbody.innerHTML = users.map(u => `<tr><td><strong>${u.username}</strong></td><td class="password-cell"><span class="password-text">••••</span><i class="fas fa-eye" onclick="togglePassword(this,'${u.password}')"></i></td><td>${u.uid}</td><td>${u.phone}</td><td>${u.gmail}</td><td>${u.region}</td><td>${(u.invested || 0).toLocaleString()} FCFA</td><td><button class="btn btn-primary" onclick="viewUser('${u.uid}')"><i class="fas fa-eye"></i></button> <button class="btn btn-danger" onclick="deleteUser('${u.uid}')"><i class="fas fa-trash"></i></button></td></tr>`).join('');
            
            let dtbody = document.getElementById('deletedUsersBody');
            dtbody.innerHTML = deletedUsers.map(u => `<tr><td><strong>${u.username}</strong></td><td>${u.phone}</td><td>${new Date(u.deleted_at).toLocaleString()}</td><td><button class="btn btn-primary" onclick="restoreUser('${u.uid}')">Restore</button></td></tr>`).join('');

            updateCharts(users);
            analyzeFraud(users);
            loadTransactions(data.transactions);
        }

        async function verifyDeposit(id, status) {
            const res = await apiAdminCall('/verify-deposit', 'POST', { id, status });
            if(res.success) { alert(status === 'success' ? 'Payment Approved!' : 'Payment Rejected'); loadUsers(); }
            else alert('Error processing request');
        }

        async function verifyBonus(id) {
            if(!confirm('Confirm that this bonus has been manually paid?')) return;
            const res = await apiAdminCall('/verify-bonus', 'POST', { id });
            if(res.success) { alert('Bonus marked as claimed!'); loadUsers(); }
            else alert('Error processing request');
        }
        
        function updateCharts(users) {
            let standard = 0, vip = 0, userDeposits = [];
            users.forEach(u => {
                standard += (u.std_invested || 0);
                vip += (u.vip_invested || 0);
                if (u.invested > 0) userDeposits.push({ username: u.username, total: u.invested });
            });
            if (investmentChart) investmentChart.destroy();
            investmentChart = new Chart(document.getElementById('investmentChart'), { type: 'pie', data: { labels: ['Standard', 'VIP'], datasets: [{ data: [standard, vip], backgroundColor: ['#00d4ff', '#ff9800'] }] } });
            let top = userDeposits.sort((a,b)=>b.total-a.total).slice(0,5);
            if (topUsersChart) topUsersChart.destroy();
            topUsersChart = new Chart(document.getElementById('topUsersChart'), { type: 'bar', data: { labels: top.map(t=>t.username), datasets: [{ label: 'Deposits (FCFA)', data: top.map(t=>t.total), backgroundColor: '#00d4ff' }] } });
        }
        
        function analyzeFraud(users) {
            let phoneMap = new Map();
            users.forEach(u => { 
                if(!phoneMap.has(u.phone)) phoneMap.set(u.phone, []); 
                phoneMap.get(u.phone).push(u.username); 
            });
            let results = users.map(u => {
                let score = 0, flags = [];
                if (phoneMap.get(u.phone).length > 1) { score += 30; flags.push('Duplicate phone'); }
                if (u.withdrawn > u.invested) { score += 50; flags.push('Withdrawn > Invested'); }
                return { ...u, score: Math.min(100, score), flags };
            }).sort((a,b) => b.score - a.score);
            document.getElementById('fraudBody').innerHTML = results.map(r => `<tr><td>${r.username}</td><td>${r.phone}</td><td>${r.gmail}</td><td>${(r.invested||0).toLocaleString()}</td><td>${(r.withdrawn||0).toLocaleString()}</td><td><span class="fraud-score ${r.score>=70?'score-high':r.score>=30?'score-medium':'score-low'}">${r.score}</span></td><td>${r.flags.join(', ') || '✓'}</td><td><button class="btn btn-primary" onclick="viewUser('${r.uid}')">View</button></td>`).join('');
        }
        
        function loadTransactions(transactions) {
            document.getElementById('transBody').innerHTML = transactions.map(t => `<tr><td>${new Date(t.date).toLocaleString()}</td><td><strong>${t.username}</strong></td><td style="color:${t.type==='WITHDRAW'?'#ff6b6b':'#00d4ff'}">${t.type}</td><td>${t.amount.toLocaleString()} FCFA</td>`).join('');
        }
        
        async function viewUser(uid) {
            const res = await apiAdminCall('/user-details/' + uid);
            if (!res.success) return;
            const u = res.user;
            document.getElementById('modalContent').innerHTML = `
                <h3><i class="fas fa-user"></i> ${u.username}</h3>
                <p><strong>UID:</strong> ${u.uid}</p>
                <p><strong>Phone:</strong> ${u.phone}</p>
                <p><strong>Gmail:</strong> ${u.gmail}</p>
                <p><strong>Gender:</strong> ${u.gender || '—'}</p>
                <p><strong>Year of Birth:</strong> ${u.year || '—'}</p>
                <p><strong>Region:</strong> ${u.region || '—'}</p>
                <p><strong>Total Invested:</strong> ${(u.invested || 0).toLocaleString()} FCFA</p>
                <button class="btn btn-danger" onclick="deleteUser('${u.uid}')">Delete User</button>`;
            document.getElementById('userModal').style.display = 'flex';
        }
        
        async function deleteUser(uid) {
            if(!confirm('Delete user?')) return;
            const res = await apiAdminCall('/delete-user', 'POST', { uid });
            if(res.success) { loadUsers(); closeModal(); }
        }

        async function restoreUser(uid) {
            const res = await apiAdminCall('/restore-user', 'POST', { uid });
            if(res.success) loadUsers();
        }
        
        function closeModal() { document.getElementById('userModal').style.display = 'none'; }
        
        async function saveAdminMTN() {
            const val = document.getElementById('adminMTN').value;
            const res = await apiAdminCall('/update-settings', 'POST', { key: 'admin_mtn', value: val });
            if(res.success) alert('MTN Saved');
        }
        
        async function saveAdminORANGE() {
            const val = document.getElementById('adminORANGE').value;
            const res = await apiAdminCall('/update-settings', 'POST', { key: 'admin_orange', value: val });
            if(res.success) alert('Orange Saved');
        }
        
        async function loadAdminNumbers() {
            const res = await apiAdminCall('/settings');
            if(res.success) {
                document.getElementById('adminMTN').value = res.settings.admin_mtn || '';
                document.getElementById('adminORANGE').value = res.settings.admin_orange || '';
            }
        }
        
        window.onload = function() { loadAdminNumbers(); loadUsers(); setInterval(loadUsers, 5000); };
    </script>
</body>
</html>
"""

# ============================================================================
# REGISTRATION AND LOGIN ROUTE
# ============================================================================

@app.route("/api/register", methods=['POST'])
def api_register():
    data = request.get_json()
    u, p, ph, g = (data.get('username') or '').strip().lower(), (data.get('password') or '').strip(), (data.get('phone') or '').strip(), (data.get('gmail') or '').strip().lower()
    gen, y, r = (data.get('gender') or 'male').strip(), (data.get('year') or '').strip(), (data.get('region') or '').strip()
    if not all([u, p, ph, g, y, r]): return jsonify({'success': False, 'error': 'missing_fields'})
    if len(p) < 4: return jsonify({'success': False, 'error': 'password_short'})
    if len(ph) != 9 or not ph.isdigit(): return jsonify({'success': False, 'error': 'phone_invalid'})
    if not g.endswith('@gmail.com'): return jsonify({'success': False, 'error': 'gmail_invalid'})
    
    conn = get_db()
    if conn.execute('SELECT uid FROM users WHERE username = ?', (u,)).fetchone():
        return jsonify({'success': False, 'error': 'username_taken'})
    if conn.execute('SELECT uid FROM users WHERE phone = ?', (ph,)).fetchone(): return jsonify({'success': False, 'error': 'phone_taken'})
    if conn.execute('SELECT uid FROM users WHERE gmail = ?', (g,)).fetchone(): return jsonify({'success': False, 'error': 'gmail_taken'})
    
    uid = generate_uid(); hashed = hash_password(p); now = int(time.time() * 1000)
    conn.execute('INSERT INTO users (uid, username, password, phone, gmail, gender, year, region, created_at) VALUES (?,?,?,?,?,?,?,?,?)', (uid, u, hashed, ph, g, gen, y, r, now))
    conn.commit(); token = create_session_token(uid); conn.close()
    session['uid'] = uid
    resp = jsonify({'success': True, 'uid': uid, 'token': token})
    resp.set_cookie('session_token', token, httponly=True, samesite='Lax')
    return resp

@app.route("/api/login", methods=['POST'])
def api_login():
    data = request.get_json()
    raw_id = (data.get('username') or '').strip()
    login_id = raw_id.lower()
    password = (data.get('password') or '').strip()
    admin_code = (data.get('admin_code') or '').strip()
    
    conn = get_db()
    # 1. Try to find the user by exact username or phone suffix
    user = conn.execute('SELECT * FROM users WHERE username = ?', (raw_id,)).fetchone()
    
    if not user:
        user = conn.execute('SELECT * FROM users WHERE username = ?', (login_id,)).fetchone()

    if not user:
        # 2. Flexible phone matching (looks at last 9 digits)
        digits = re.sub(r'\D', '', raw_id)
        if len(digits) >= 9:
            user = conn.execute('SELECT * FROM users WHERE phone LIKE ?', (f'%{digits[-9:]}',)).fetchone()

    # 3. Identify if this is a hardcoded admin login attempt
    is_hardcoded_admin = (login_id == ADMIN_USERNAME.lower() and password == ADMIN_PASSWORD)

    # 4. If still not found but credentials match admin, force sync and re-fetch
    if not user and is_hardcoded_admin:
        ensure_admin_exists()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (ADMIN_USERNAME,)).fetchone()

    if not user: return jsonify({'success': False, 'error': 'not_found'})
    if user['is_deleted']: return jsonify({'success': False, 'error': 'deleted', 'deleted_at': user['deleted_at'] or int(time.time()*1000)})
    if not verify_password(user['password'], password): return jsonify({'success': False, 'error': 'wrong_password'})
    
    # Determine admin status (either by username or phone)
    is_admin_login = is_admin(user)
    if is_admin_login:
        if admin_code != ADMIN_CODE:
            return jsonify({'success': False, 'error': 'invalid_admin_code'})
        session['admin_logged_in'] = True

    token = create_session_token(user['uid']); conn.close()
    session['uid'] = user['uid']

    resp = jsonify({'success': True, 'uid': user['uid'], 'username': user['username'], 'token': token, 'is_admin': is_admin_login})
    resp.set_cookie('session_token', token, httponly=True, samesite='Lax')
    return resp

@app.route("/api/debug/user/<phone>")
def debug_user(phone):
    conn = get_db()
    user = conn.execute('SELECT uid, username, phone, is_deleted, deleted_at FROM users WHERE phone = ?', (phone,)).fetchone()
    conn.close()
    if user:
        return jsonify({'exists': True, 'uid': user['uid'], 'username': user['username'], 'phone': user['phone'], 'is_deleted': bool(user['is_deleted']), 'deleted_at': user['deleted_at']})
    return jsonify({'exists': False})

@app.route('/api/validate-session', methods=['GET'])
def api_validate_session():
    token = request.headers.get('X-Session-Token')
    uid = get_uid_from_token(token)
    if uid:
        return jsonify({'success': True, 'uid': uid})
    return jsonify({'success': False, 'error': 'unauthorized'}), 401

@app.route("/api/user-data", methods=['GET'])
def api_user_data():
    uid = get_uid_from_token(request.headers.get('X-Session-Token'))
    if not uid: return jsonify({'success': False, 'error': 'unauthorized'}), 401
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE uid = ?', (uid,)).fetchone()
    deps = [dict(d) for d in conn.execute('SELECT * FROM deposits WHERE uid = ? AND status != "failed" ORDER BY deposit_time DESC', (uid,)).fetchall()]
    wits = [dict(w) for w in conn.execute('SELECT * FROM withdrawals WHERE uid = ? ORDER BY date DESC', (uid,)).fetchall()]
    settings = {s['key']: s['value'] for s in conn.execute('SELECT * FROM settings').fetchall()}
    conn.close()
    return jsonify({
        'success': True, 
        'user': dict(user), 'deposits': deps, 'withdrawals': wits, 'settings': settings
    })

@app.route("/api/deposit", methods=['POST'])
def api_deposit():
    uid = get_uid_from_token(request.headers.get('X-Session-Token'))
    if not uid: return jsonify({'success': False, 'error': 'unauthorized'}), 401
    data = request.get_json()
    conn = get_db()
    # Initial deposit is set to 'pending' until admin verifies
    conn.execute('''INSERT INTO deposits (uid, amount, plan, deposit_time, status, transaction_id) 
                   VALUES (?, ?, ?, ?, ?, ?)''', 
                (uid, data.get('amount'), data.get('plan'), int(time.time() * 1000), 
                 'pending', data.get('transaction_id')))
    conn.commit(); conn.close()
    return jsonify({'success': True})

@app.route("/api/claim-bonus", methods=['POST'])
def api_claim_bonus():
    uid = get_uid_from_token(request.headers.get('X-Session-Token'))
    if not uid: return jsonify({'success': False}), 401
    data = request.get_json()
    conn = get_db()
    conn.execute("UPDATE deposits SET bonus_status = 'requesting' WHERE id = ? AND uid = ?", (data.get('deposit_id'), uid))
    conn.commit(); conn.close()
    return jsonify({'success': True})

@app.route("/api/acknowledge-deposit", methods=['POST'])
def api_acknowledge_deposit():
    uid = get_uid_from_token(request.headers.get('X-Session-Token'))
    if not uid: return jsonify({'success': False}), 401
    data = request.get_json()
    conn = get_db()
    conn.execute("UPDATE deposits SET user_notified = 1 WHERE id = ? AND uid = ?", (data.get('id'), uid))
    conn.commit(); conn.close()
    return jsonify({'success': True})

@app.route("/api/withdraw", methods=['POST'])
def api_withdraw():
    uid = get_uid_from_token(request.headers.get('X-Session-Token'))
    if not uid: return jsonify({'success': False, 'error': 'unauthorized'}), 401
    data = request.get_json(); amt = data.get('amount')
    if not amt or amt < 1000: return jsonify({'success': False, 'error': 'amount_too_low'})
    
    # Secure Server-side balance check
    balance = calculate_user_balance(uid)
    if amt > balance: return jsonify({'success': False, 'error': 'insufficient_funds'})

    conn = get_db()
    remaining = amt
    deposits = conn.execute('SELECT id, amount, plan, deposit_time, bonus_claimed, matured_claimed, bonus_withdrawn, matured_withdrawn FROM deposits WHERE uid = ?', (uid,)).fetchall()
    
    for d in deposits:
        if remaining <= 0: break
        plan_info = PLANS.get(d['plan'], {}).get(d['amount'])
        if not plan_info: continue

        plan_days = plan_info['days']
        elapsed_days = (int(time.time() * 1000) - d['deposit_time']) // 86400000
        
        if d['bonus_claimed'] and not d['bonus_withdrawn']:
            bonus = plan_info['bonus']
            if remaining >= bonus:
                conn.execute('UPDATE deposits SET bonus_withdrawn = 1 WHERE id = ?', (d['id'],))
                remaining -= bonus
        
        # Withdraw matured principal + interest
        if remaining > 0 and elapsed_days >= plan_days and not d['matured_withdrawn']:
            interest = d['amount'] * 0.25 * plan_days
            total_matured = d['amount'] + interest
            if remaining >= total_matured:
                conn.execute('UPDATE deposits SET matured_withdrawn = 1 WHERE id = ?', (d['id'],))
                remaining -= total_matured
    
    conn.execute('INSERT INTO withdrawals (uid, amount, date) VALUES (?,?,?)', (uid, amt, int(time.time() * 1000)))
    conn.commit(); conn.close()
    return jsonify({'success': True})

@app.route("/api/change-password", methods=['POST'])
def api_change_password():
    uid = get_uid_from_token(request.headers.get('X-Session-Token'))
    if not uid: return jsonify({'success': False, 'error': 'unauthorized'}), 401
    data = request.get_json(); curr, newp = data.get('current_password', ''), data.get('new_password', '')
    if len(newp) < 4: return jsonify({'success': False, 'error': 'password_short'})
    conn = get_db()
    user = conn.execute('SELECT password FROM users WHERE uid = ?', (uid,)).fetchone()
    if not verify_password(user['password'], curr): return jsonify({'success': False, 'error': 'wrong_password'})
    conn.execute('UPDATE users SET password = ? WHERE uid = ?', (hash_password(newp), uid))
    conn.commit(); conn.close()
    return jsonify({'success': True})

@app.route("/")
def index():
    logo_url = get_logo_url()
    return render_template_string(LAYOUT + """
<div class="overlay"></div>
<div class="top-right-btns">
    <button type="button" class="auth-btn" onclick="showAuth('reg')"><i class="fas fa-user-plus"></i> <span id="btn-reg-text">REGISTER</span></button>
    <button type="button" class="auth-btn" onclick="showAuth('log')"><i class="fas fa-sign-in-alt"></i> <span id="btn-log-text">LOGIN</span></button>
</div>
<div class="main-content">
    <div class="glass-card" style="max-width: 480px;">
        <div class="logo-text-group">
            <img src="{{ logo_url }}" class="mita-logo-large">
            <div style="text-align:center; margin-bottom:20px;"><h1 style="color:white; margin:0;">MITA</h1><p id="premium-text">Premium Investment Platform</p></div>
        </div>
        <div style="text-align:center;"><div class="lang-box" onclick="setLang('en')">ENGLISH</div><div class="lang-box" onclick="setLang('fr')">FRANCAIS</div></div>
        <div style="display:flex; justify-content:center; gap:20px; margin:10px 0;">
            <div><img id="mtn-logo-reg" src="https://upload.wikimedia.org/wikipedia/commons/a/af/MTN_Logo.svg" class="logo-indicator" style="height:45px;"><div>MTN</div></div>
            <div><img id="orange-logo-reg" src="https://upload.wikimedia.org/wikipedia/commons/c/c8/Orange_logo.svg" class="logo-indicator" style="height:45px;"><div>ORANGE</div></div>
        </div>
        <div id="auth-fields">
            <input type="text" id="reg-username" placeholder="Username or Email">
            <input type="password" id="reg-pass" placeholder="Password">
            <div id="reg-extra-fields">
                <div class="gender-selector"><div class="gender-btn" type="button" onclick="selectGender('male')" id="gender-male">MALE</div><div class="gender-btn" type="button" onclick="selectGender('female')" id="gender-female">FEMALE</div></div>
                <div class="phone-number-wrapper"><div class="phone-prefix">+237</div><input type="tel" id="reg-phone" class="phone-with-prefix" maxlength="9" placeholder="Phone Number" oninput="detectNetwork(this.value, 'mtn-logo-reg', 'orange-logo-reg')"></div>
                <input type="email" id="reg-gmail" placeholder="Gmail (username@gmail.com)"><small class="email-hint">Must end with @gmail.com</small>
                <select id="reg-year"><option value="">Year of Birth</option></select>
                <select id="reg-region"><option value="">Select Region</option></select>
            </div>
            <button type="button" class="btn-deposit" id="reg-btn" onclick="handleAuth()">CONTINUE</button>
        </div>
    </div>
</div>
<script>
    let mode = 'reg', selectedGender = 'male';
    const regionsEn = ["Adamawa","Central","East","Far North","Littoral","North","North West","South","South West","West"];
    const regionsFr = ["Adamaoua","Centre","Est","Extreme-Nord","Littoral","Nord","Nord-Ouest","Sud","Sud-Ouest","Ouest"];
    const translations = {
        en: {
            premiumText: 'Premium Investment Platform',
            register: 'REGISTER',
            login: 'LOGIN',
            continue: 'CONTINUE',
            username: 'Username',
            password: 'Password',
            phoneNumber: 'Phone Number',
            gmailPlaceholder: 'Gmail (username@gmail.com)',
            emailHint: 'Must end with @gmail.com',
            yearOfBirth: 'Year of Birth',
            selectRegion: 'Select Region',
            male: 'MALE',
            female: 'FEMALE',
            spamMsg1: "your account has been spam",
            spamMsg2: "you will have to wait for 24 hours for account verification and retrievement",
            spamMsg3: "we are sorry for this issue please kindly wait for your account to be retrived in number of hours predicted",
            waitMsg1: "please wait for 1 minute for verification",
            failMsg1: "sorry we were unable to retrieve your account .",
            failMsg2: "we are sorry for this issue please register another account for more security purpose",
            userNotFound: "User not found"
        },
        fr: {
            premiumText: "Plateforme d'investissement premium",
            register: "S'INSCRIRE",
            login: 'CONNEXION',
            continue: 'CONTINUER',
            username: "Nom d'utilisateur",
            password: 'Mot de passe',
            phoneNumber: 'Numéro de téléphone',
            gmailPlaceholder: 'Gmail (utilisateur@gmail.com)',
            emailHint: 'Doit se terminer par @gmail.com',
            yearOfBirth: 'Année de naissance',
            selectRegion: 'Sélectionner région',
            male: 'HOMME',
            female: 'FEMME',
            spamMsg1: "votre compte a été marqué comme spam",
            spamMsg2: "vous devrez attendre 24 heures pour la vérification et la récupération du compte",
            spamMsg3: "nous sommes désolés, veuillez attendre la récupération du compte dans le délai prévu",
            waitMsg1: "veuillez patienter 1 minute pour la vérification",
            failMsg1: "désolé, nous n'avons pas pu récupérer votre compte.",
            failMsg2: "nous sommes désolés, veuillez créer un nouveau compte pour plus de sécurité",
            userNotFound: "Utilisateur non trouvé"
        }
    };
    
    function selectGender(g) { selectedGender=g; document.getElementById('gender-male').classList.toggle('active',g==='male'); document.getElementById('gender-female').classList.toggle('active',g==='female'); showToast('Gender: '+g,'success'); }
    function setLang(l) { localStorage.setItem('user_lang',l); updateUI(); showToast('Language: '+l,'success'); }
    function showAuth(m) { mode=m; document.getElementById('reg-extra-fields').style.display=m==='reg'?'block':'none'; updateUI(); }
    function validateGmail(g) { return g && g.toLowerCase().endsWith('@gmail.com'); }
    function detectNetwork(v, mtnId, oraId) {
        let m=document.getElementById(mtnId), o=document.getElementById(oraId);
        if(!m||!o) return;
        m.classList.remove('logo-active'); o.classList.remove('logo-active');
        let prefixes={mtn:['650','651','652','653','654','670','671','672','673','674','675','676','677','678','679','680','681','682','683'], orange:['655','656','657','658','659','690','691','692','693','694','695','696','697','698','699','640','686','687','688','689']};
        let p=v.substring(0,3);
        if(prefixes.mtn.includes(p)) m.classList.add('logo-active');
        else if(prefixes.orange.includes(p)) o.classList.add('logo-active');
    }
    function generateUID() { return Math.floor(10000000+Math.random()*89999999); }
    function updateLanguageButtons(activeLang) {
        document.querySelectorAll('.lang-box').forEach(el => {
            el.classList.toggle('active', el.innerText.toLowerCase().includes(activeLang));
        });
    }
    function updateUI() {
        let lang=localStorage.getItem('user_lang')||'en';
        document.getElementById('premium-text').innerText = translations[lang].premiumText;
        document.getElementById('btn-reg-text').innerText = translations[lang].register;
        document.getElementById('btn-log-text').innerText = translations[lang].login;
        document.getElementById('reg-username').placeholder = mode === 'reg' ? translations[lang].username : translations[lang].username;
        document.getElementById('reg-pass').placeholder = translations[lang].password;
        document.getElementById('reg-phone').placeholder = translations[lang].phoneNumber;
        document.getElementById('reg-gmail').placeholder = translations[lang].gmailPlaceholder;
        document.querySelector('.email-hint').innerText = translations[lang].emailHint;
        document.getElementById('reg-btn').innerText = translations[lang].continue;
        document.getElementById('gender-male').innerText = translations[lang].male;
        document.getElementById('gender-female').innerText = translations[lang].female;
        let sel=document.getElementById('reg-region');
        sel.innerHTML='<option value="">'+translations[lang].selectRegion+'</option>';
        (lang==='en'?regionsEn:regionsFr).forEach(r=>{let o=document.createElement('option'); o.value=r; o.innerHTML=r; sel.appendChild(o);});
        document.getElementById('reg-year').options[0].text=translations[lang].yearOfBirth;
        updateLanguageButtons(lang);
    }
    async function checkSavedSession() {
        const uid = localStorage.getItem('session_uid');
        const token = localStorage.getItem('session_token');
        if (!uid || !token) return;

        try {
            const res = await fetch('/api/validate-session', {
                method: 'GET',
                headers: { 'Content-Type': 'application/json', 'X-Session-Token': token }
            }).then(r => r.json());

            if (res.success && res.uid === uid) {
                window.location.href = '/dashboard/' + encodeURIComponent(uid);
            } else {
                localStorage.removeItem('session_token');
                localStorage.removeItem('session_uid');
            }
        } catch (err) {
            localStorage.removeItem('session_token');
            localStorage.removeItem('session_uid');
        }
    }

    document.addEventListener('DOMContentLoaded', function() {
        for(let i=2026;i>=1950;i--) {
            let opt=document.createElement('option');
            opt.value=i;
            opt.innerHTML=i;
            document.getElementById('reg-year').appendChild(opt);
        }
        updateUI();
        selectGender('male');
    });

    function showDeletedSequence(ud) {
        const overlay = document.createElement('div');
        overlay.style = "position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(0,0,0,0.98); z-index:10000; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; padding:40px; color:#ff4444; font-family: 'Poppins', sans-serif; border: 8px solid #ff4444;";
        document.body.appendChild(overlay);

        const msgBox = document.createElement('h2');
        msgBox.style = "font-weight: 800; max-width: 80%; line-height: 1.6; text-transform: uppercase; font-size: 22px; text-shadow: 2px 2px 10px rgba(255,0,0,0.3);";
        overlay.appendChild(msgBox);

        const lang = localStorage.getItem('user_lang') || 'en';
        const sleep = ms => new Promise(res => setTimeout(res, ms));
        const setMsg = async (txt, ms) => { msgBox.innerText = txt; await sleep(ms); };
        const now = Date.now(), deletedAt = ud.deletedAt || now, diff = now - deletedAt, hour24 = 24 * 60 * 60 * 1000;
        (async () => {
            try {
                if (diff < hour24) { await setMsg(translations[lang].spamMsg1, 5000); await setMsg(translations[lang].spamMsg2, 5000); await setMsg(translations[lang].spamMsg3, 5000); }
                else { await setMsg(translations[lang].waitMsg1, 60000); await setMsg(translations[lang].failMsg1, 5000); await setMsg(translations[lang].failMsg2, 5000); }
            } finally {
                overlay.remove();
                showToast(translations[lang].userNotFound, 'error');
            }
        })();
    }

    async function apiCall(url, method, body) {
        const token = localStorage.getItem('session_token');
        return fetch(url, { 
            method: method || 'GET', 
            headers: { 'Content-Type': 'application/json', 'X-Session-Token': token || '' }, 
            body: body ? JSON.stringify(body) : undefined,
            credentials: 'include'
        }).then(r => r.json());
    }

    async function handleAuth() {
        const username = document.getElementById('reg-username').value.trim();
        const password = document.getElementById('reg-pass').value;
        if (!username || !password) { showToast('Fill all fields', 'error'); return; }

        if (mode === 'reg') {
            const ph = document.getElementById('reg-phone').value, g = document.getElementById('reg-gmail').value, y = document.getElementById('reg-year').value, r = document.getElementById('reg-region').value;
            const res = await apiCall('/api/register', 'POST', { username: username, password: password, phone: ph, gmail: g, gender: selectedGender, year: y, region: r });
            if (res.success) {
                localStorage.setItem('session_token', res.token); localStorage.setItem('session_uid', res.uid);
                showToast('Account created! Redirecting...', 'success');
                setTimeout(() => window.location.href = '/dashboard/' + encodeURIComponent(res.uid), 500);
            } else {
                const errors = { missing_fields: 'Fill all fields', password_short: 'Password min 4 chars', phone_invalid: 'Phone must be 9 digits', gmail_invalid: 'Valid Gmail required', username_taken: 'Username already taken', phone_taken: 'Phone taken', gmail_taken: 'Gmail taken' };
                showToast(errors[res.error] || 'Registration failed', 'error');
            }
        } else {
            let adminCode = '';
            const cleanInput = username.replace(/\D/g, '').slice(-9);
            const isAdminID = username.toLowerCase() === 'kebly237' || cleanInput === '679993934';
            
            if (isAdminID) {
                adminCode = prompt('🔐 ADMIN VERIFICATION\\n\\nPlease enter your 4-digit security code:');
                if (adminCode === null) return; 
                if (!adminCode) { showToast('Admin code is required', 'error'); return; }
            }
            const res = await apiCall('/api/login', 'POST', { username: username, password: password, admin_code: adminCode });
            if (res.success) {
                localStorage.setItem('session_token', res.token); localStorage.setItem('session_uid', res.uid);
                showToast(res.is_admin ? 'Admin Access Granted!' : 'Welcome back ' + username + '!', 'success');
                setTimeout(() => {
                    if (res.is_admin) window.location.href = '/admin/dashboard';
                    else window.location.href = '/dashboard/' + encodeURIComponent(res.uid);
                }, 500);
            } else if (res.error === 'invalid_admin_code') {
                showToast('❌ Invalid admin security code! Access denied.', 'error');
            } else if (res.error === 'deleted') { showDeletedSequence({ deletedAt: res.deleted_at }); }
            else if (res.error === 'wrong_password') { showToast('Wrong password', 'error'); }
            else {
                showToast('User not found. Please check your username.', 'error');
            }
        }
    }
</script>
</body>
</html>""", logo_url=logo_url)

# ============================================================================
# DASHBOARD ROUTE - COMPLETE WITH ALL FUNCTIONALITY
# ============================================================================

@app.route("/dashboard/<uid>")
def dashboard(uid):
    if session.get('uid') != uid:
        return redirect(url_for('index'))
    logo_url = get_logo_url()
    return render_template_string("""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MITA Dashboard</title>
    <link rel="shortcut icon" href="{{ logo_url }}" type="image/png">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/tabler-icons@latest/iconfont/tabler-icons.min.css">
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@300;400;500;600;700;800&family=Inter:wght@400;600&display=swap');

* { font-family: 'Sora', 'Poppins', sans-serif; box-sizing: border-box; }
body { margin:0; background: url('https://images.unsplash.com/photo-1441974231531-c6227db76b6e?ixlib=rb-1.2.1&auto=format&fit=crop&w=1351&q=80') no-repeat center center fixed !important; background-size: cover !important; color:#fff; overflow-x: hidden; -webkit-font-smoothing: antialiased; background-color: #050b14 !important; }
button, input, select { font-family:'Sora',sans-serif; }

/* HEADER */
.header {
    position:fixed; top:0; left:0; width:100%; height:70px;
    background:rgba(2,10,24,0.95); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
    display:flex; justify-content:space-between; align-items:center;
    padding:0 18px; z-index:1000; border-bottom:1px solid rgba(0,212,255,0.14);
}

/* THEMES */
body.white-theme .dash-body { background: transparent !important; }
body.white-theme .page-title, body.white-theme .section-title { color: #ffffff !important; text-shadow: 0 2px 4px rgba(0,0,0,0.5) !important; }
body.white-theme .page-title, body.white-theme .section-title { color: #ffffff !important; text-shadow: 0 2px 4px rgba(0,0,0,0.7) !important; }

body.white-theme .goals-card, body.white-theme .activity-card, body.white-theme .mini-card, body.white-theme .metric-card, body.white-theme .portfolio-card, body.white-theme .rewards-summary-card, body.white-theme .portfolio-bar-chart, body.white-theme .tier-card, body.white-theme .claim-tile, body.white-theme .reward-history-list, body.white-theme .holdings-list {
    background: rgba(255, 255, 255, 0.96) !important; border-color: #ddd !important; box-shadow: 0 4px 15px rgba(0,0,0,0.05);
    background: rgba(255, 255, 255, 0.94) !important; border-color: #ddd !important; box-shadow: 0 4px 15px rgba(0,0,0,0.05);
}

body.white-theme .activity-card div[style*="rgba(255,255,255,0.35)"],
body.white-theme #goals-list div[style*="rgba(255,255,255,0.35)"],
body.white-theme #holdings-list div[style*="rgba(255,255,255,0.35)"],
body.white-theme #reward-history-list div[style*="rgba(255,255,255,0.35)"] { color: #666 !important; }

body.white-theme .rewards-card { background: linear-gradient(135deg, rgba(102,126,234,0.18), rgba(118,75,162,0.14)) !important; border-color: rgba(255,255,255,0.15) !important; }
body.white-theme .rewards-card .rewards-label, body.white-theme .rewards-card .gift-label { color: rgba(255,255,255,0.7) !important; }
body.white-theme .rewards-card .rewards-label, 
body.white-theme .rewards-card .gift-label,
body.white-theme .rewards-card .rewards-sub { color: rgba(255,255,255,0.85) !important; }

body.white-theme .goal-name, body.white-theme .goal-amount, body.white-theme .goal-days, body.white-theme .mini-card-value, body.white-theme .metric-value, body.white-theme .activity-name, body.white-theme .activity-amount, body.white-theme .rewards-val, body.white-theme .gift-val, body.white-theme .holding-name, body.white-theme .holding-value, body.white-theme .claim-value, body.white-theme .history-label, body.white-theme .history-amount, body.white-theme .prev-reward-title, body.white-theme .prev-reward-amount, body.white-theme .bdr-name, body.white-theme .bdr-amount, body.white-theme .bmc-val { color: #111 !important; }

body.white-theme .goal-pct, body.white-theme .mini-card-label, body.white-theme .mini-card-sub, body.white-theme .metric-label, body.white-theme .metric-sub, body.white-theme .activity-date, body.white-theme .activity-sub, body.white-theme .rewards-label, body.white-theme .rewards-sub, body.white-theme .gift-label, body.white-theme .holding-sub, body.white-theme .balance-change, body.white-theme .maturation-pct-text, body.white-theme .claim-label, body.white-theme .history-sub, body.white-theme .history-date, body.white-theme .prev-reward-sub, body.white-theme .bdr-date, body.white-theme .bmc-label, body.white-theme .bmc-sub, body.white-theme .tier-row { color: #555 !important; }

body.white-theme .action-pill.secondary { background: rgba(0,0,0,0.06) !important; color: #111 !important; border: 1px solid #bbb !important; }
body.white-theme .goal-bar-wrap, body.white-theme .tier-bar-wrap { background: #dcdcdc !important; border: 1px solid #ccc; }

body.white-theme .header { background: rgba(255, 255, 255, 0.95) !important; border-bottom-color: #ccc !important; }
body.white-theme .header .username, body.white-theme .header .good-morning, body.white-theme .header #hdr-clock { color: #111111 !important; }

body.white-theme .balance-card { background: linear-gradient(135deg, #ffffff, #f0f7ff) !important; border-color: #ccc !important; box-shadow: 0 8px 32px rgba(0,0,0,0.12); }
body.white-theme .balance-card .balance-label, body.white-theme .balance-card .balance-amount, body.white-theme .balance-card .balance-subline, body.white-theme .balance-card .balance-change, body.white-theme .balance-card .maturation-pct-text { color: #111111 !important; }

body.white-theme .sidebar { background: #ffffff !important; color: #111111 !important; border-left: 1px solid #ddd; }
body.white-theme .sidebar .sidebar-title, body.white-theme .sidebar .mtitle, body.white-theme .sidebar .info-row-value, body.white-theme .sidebar .good-morning, body.white-theme .sidebar .profile-name, body.white-theme .sidebar .info-row-label, body.white-theme .sidebar .profile-sub, body.white-theme .sidebar .msub, body.white-theme .sidebar .bmc-label, body.white-theme .sidebar .bmc-val, body.white-theme .sidebar .sidebar-body p, body.white-theme .sidebar .bdr-name, body.white-theme .sidebar .prev-reward-title, body.white-theme .sidebar .bdr-amount, body.white-theme .sidebar .prev-reward-amount, body.white-theme .sidebar .sidebar-body div { color: #111 !important; }
body.white-theme .sidebar .bmc-sub, body.white-theme .sidebar .tier-row, body.white-theme .sidebar .status-wait, body.white-theme .sidebar .status-claimed, body.white-theme .sidebar .bdr-date, body.white-theme .sidebar .prev-reward-sub, body.white-theme .sidebar .sidebar-body span { color: #555 !important; }
body.white-theme .sidebar { background: #ffffff !important; color: #111 !important; border-left: 1px solid #ddd; }
body.white-theme .sidebar .sidebar-title, body.white-theme .sidebar .mtitle, body.white-theme .sidebar .info-row-value, body.white-theme .sidebar .good-morning, body.white-theme .sidebar .profile-name, body.white-theme .sidebar .info-row-label, body.white-theme .sidebar .profile-sub, body.white-theme .sidebar .msub, body.white-theme .sidebar .bmc-label, body.white-theme .sidebar .bmc-val, body.white-theme .sidebar .sidebar-body p, body.white-theme .sidebar .bdr-name, body.white-theme .sidebar .prev-reward-title, body.white-theme .sidebar .bdr-amount, body.white-theme .sidebar .prev-reward-amount, body.white-theme .sidebar .sidebar-body div:not([style*="background:#111"]):not([style*="background:#111"] *) { color: #111 !important; }
body.white-theme .sidebar .bmc-sub, body.white-theme .sidebar .tier-row, body.white-theme .sidebar .status-wait, body.white-theme .sidebar .status-claimed, body.white-theme .sidebar .bdr-date, body.white-theme .sidebar .prev-reward-sub, body.white-theme .sidebar .sidebar-body span:not([style*="background:#111"] *) { color: #555 !important; }
body.white-theme .sidebar .sidebar-body strong:not([style*="background:#111"] *) { color: #000 !important; }
/* Ensure investment card content remains visible */
body.white-theme .sidebar .sidebar-body div[style*="background:#111"] strong { color: #fff !important; }
body.white-theme .sidebar .sidebar-body div[style*="background:#111"] span { color: #bbb !important; }
body.white-theme .sidebar .menu-item, body.white-theme .sidebar .info-row, body.white-theme .sidebar .bonus-mini-card, body.white-theme .sidebar .bonus-deposit-row, body.white-theme .sidebar .prev-reward-row { background: #f8f9fa !important; border-color: #eee !important; }
body.white-theme .sidebar input, body.white-theme .sidebar select { background: #f8f9fa !important; color: #111 !important; border-color: #ddd !important; }
body.white-theme .sidebar .menu-item, body.white-theme .sidebar .info-row, body.white-theme .sidebar .bonus-mini-card, body.white-theme .sidebar .bonus-deposit-row, body.white-theme .sidebar .prev-reward-row { background: #f5f7f9 !important; border-color: #e0e0e0 !important; }
body.white-theme .sidebar input, body.white-theme .sidebar select { background: #f0f2f5 !important; color: #111 !important; border-color: #00d4ff !important; box-shadow: inset 0 1px 3px rgba(0,0,0,0.08); }
body.white-theme .sidebar .input-field::placeholder { color: #888 !important; }
body.white-theme .sidebar .big-btn:not(.cyan):not(.orange):not(.purple):not(.red) { background: #eee !important; color: #111 !important; border: 1px solid #ccc !important; }
body.white-theme .sidebar .big-btn[onclick*="setTheme"] { color: #111 !important; }
body.white-theme .sidebar .big-btn[onclick*="setTheme"].active,
body.white-theme .sidebar .big-btn[onclick*="setLang"].active { border-color: #00d4ff !important; background: rgba(0, 212, 255, 0.1) !important; color: #00d4ff !important; }

body.black-theme .sidebar .big-btn.active { border-color: #00d4ff !important; background: rgba(0, 212, 255, 0.15) !important; }

body.white-theme .bottom-nav { background: rgba(255, 255, 255, 0.98) !important; border-top-color: #ddd !important; }
body.white-theme .nav-item { color: #666 !important; }
body.white-theme .nav-item.active { color: #00d4ff !important; }

body.black-theme { color: #fff !important; }
body.black-theme .dash-body { background: rgba(0, 0, 0, 0.75) !important; }
body.black-theme .header { background: rgba(0, 0, 0, 0.95) !important; border-bottom-color: #333 !important; }
body.black-theme .balance-card { background: linear-gradient(135deg, rgba(0,0,0,0.9), rgba(10,10,20,0.95)) !important; border-color: #333 !important; }
body.black-theme .sidebar { background: linear-gradient(180deg, #000, #0a0a0a) !important; }
body.black-theme .bottom-nav { background: rgba(0, 0, 0, 0.95) !important; border-top-color: #333 !important; }
/* END THEMES */

.header-left { display:flex; align-items:center; gap:12px; }
.avatar-circle {
    width:44px; height:44px; border-radius:14px;
    width:42px; height:42px; border-radius:50%;
    background: linear-gradient(135deg,#00d4ff,#0066aa);
    display:flex; align-items:center; justify-content:center;
    font-size:16px; font-weight:700; color:#fff;
    border:2px solid rgba(0,212,255,0.35);
}
.greeting-block { display:flex; flex-direction:column; }
.good-morning { font-size:11px; color:rgba(255,255,255,0.5); text-transform:uppercase; letter-spacing:0.12em; }
.username { font-size:15px; font-weight:700; color:#fff; }
.header-right { display:flex; align-items:center; gap:10px; }
.icon-btn {
    width:38px; height:38px; border-radius:50%; display:flex; align-items:center; justify-content:center;
    background:rgba(255,255,255,0.08); border:1px solid rgba(255,255,255,0.12); cursor:pointer; color:#00d4ff;
    box-shadow:0 12px 24px rgba(0,0,0,0.12); transition:transform .2s, background .2s, border-color .2s;
}
.icon-btn:hover { transform:translateY(-2px); background:rgba(255,255,255,0.14); border-color:rgba(0,212,255,0.22); }
.icon-btn.menu { color:#fff; background:linear-gradient(135deg,#00d4ff,#0099cc); border-color:transparent; box-shadow:0 16px 30px rgba(0,212,255,0.25); }
.icon-btn.profile { color:#fff; background:linear-gradient(135deg,#00d4ff,#28c76f); border-color:transparent; box-shadow:0 16px 30px rgba(0,212,255,0.25); }

/* BODY */
.dash-body {
    padding:90px 16px 100px; min-height:100vh; position:relative; z-index:10;
}

/* BALANCE CARD */
.balance-card {
    background: linear-gradient(135deg, rgba(0,20,40,0.95), rgba(0,10,25,0.98));
    border:1px solid rgba(0,212,255,0.2); border-radius:24px; padding:22px; margin-bottom:16px; position:relative; overflow:hidden;
}
.balance-card::before {
    content:''; position:absolute; right:-40px; top:-50px; width:170px; height:170px;
    border-radius:50%; background: radial-gradient(circle, rgba(0,212,255,0.14), transparent 70%);
}
.balance-label { font-size:10px; letter-spacing:0.12em; text-transform:uppercase; color:rgba(255,255,255,0.45); margin-bottom:6px; }
.balance-amount { font-size:34px; line-height:1; font-weight:800; color:#fff; margin-bottom:6px; }
.balance-amount.pending { font-size:22px; color:rgba(255,255,255,0.5); font-weight:500; }
.balance-pending-label { display:inline-flex; align-items:center; gap:6px; background:rgba(255,152,0,0.15); border:1px solid rgba(255,152,0,0.35); border-radius:18px; padding:5px 12px; font-size:10px; font-weight:700; color:#ff9800; margin-bottom:10px; }
.balance-subline { font-size:11px; color:rgba(255,255,255,0.38); margin-bottom:14px; }
.balance-row { display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap; }
.balance-donut-wrap { 
    width:140px; height:140px; position: relative; 
    display: flex; align-items: center; justify-content: center;
}
#balanceDonut { width: 120px !important; height: 120px !important; }
.maturation-pct-text { 
    position: absolute; left: 50%; top: 50%; 
    transform: translate(-50%, -50%); 
    font-size: 14px; font-weight: 800; color: #00d4ff; 
    text-align: center; line-height: 1.3;
    text-shadow: 0 0 10px rgba(0,212,255,0.3); 
    white-space: nowrap;
}
.balance-actions { display:flex; flex-wrap:wrap; gap:10px; }
.action-pill { padding:10px 16px; border-radius:999px; font-size:12px; font-weight:700; border:none; cursor:pointer; transition:transform .2s, opacity .2s; }
.action-pill.primary { background:linear-gradient(135deg,#00d4ff,#0099cc); color:#fff; }
.action-pill.orange { background:linear-gradient(135deg,#ff9800,#f57c00); color:#fff; }
.action-pill.secondary { background:rgba(255,255,255,0.05); color:#fff; border:1px solid rgba(255,255,255,0.1); }
.action-pill.secondary { background:rgba(255,255,255,0.08); color:#fff; border:1px solid rgba(255,255,255,0.12); }
.action-pill:hover { transform:translateY(-1px); }

.section-title { font-size:12px; text-transform:uppercase; letter-spacing:0.12em; color:rgba(255,255,255,0.45); margin:20px 0 10px; }

.goals-card, .activity-card, .rewards-card, .mini-card, .sidebar { background:rgba(0,0,0,0.65); border:1px solid rgba(255,255,255,0.08); border-radius:20px; }

.goal-row, .activity-row, .bonus-deposit-row, .prev-reward-row { display:flex; align-items:center; gap:12px; padding:14px 16px; border-bottom:1px solid rgba(255,255,255,0.05); }
.goal-row:last-child, .activity-row:last-child, .bonus-deposit-row:last-child, .prev-reward-row:last-child { border-bottom:none; }
.goal-icon { width:40px; height:40px; border-radius:14px; display:flex; align-items:center; justify-content:center; font-size:18px; }
.goal-icon.std { background:rgba(0,212,255,0.15); }
.goal-icon.vip { background:rgba(255,152,0,0.15); }
.goal-info { flex:1; min-width:0; }
.goal-name { font-size:13px; font-weight:700; color:#fff; margin-bottom:4px; }
.goal-bar-wrap { height:4px; border-radius:4px; background:rgba(255,255,255,0.1); margin-bottom:5px; }
.goal-bar { height:4px; border-radius:4px; background:linear-gradient(90deg,#00d4ff,#0066ff); }
.goal-bar.vip { background:linear-gradient(90deg,#ff9800,#ff5722); }
.goal-pct { font-size:10px; color:rgba(255,255,255,0.4); }
.goal-amount { font-size:13px; font-weight:700; color:#fff; text-align:right; }
.goal-days { font-size:10px; color:rgba(0,212,255,0.7); text-align:right; margin-top:2px; }

.two-col { display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-bottom:16px; }
.mini-card { padding:16px; }
.mini-card-label { font-size:10px; text-transform:uppercase; letter-spacing:0.1em; color:rgba(255,255,255,0.45); margin-bottom:8px; }
.mini-card-value { font-size:20px; font-weight:800; color:#fff; }
.mini-card-value.green { color:#4cff91; }
.mini-card-sub { font-size:10px; color:rgba(255,255,255,0.5); margin-top:6px; }

.dashboard-metrics { display:grid; grid-template-columns:1fr 1fr; gap:12px; margin:18px 0; }
.metric-card { background:rgba(255,255,255,0.07); border:1px solid rgba(255,255,255,0.12); border-radius:20px; padding:20px; }
.metric-label { font-size:10px; text-transform:uppercase; letter-spacing:0.12em; color:rgba(255,255,255,0.55); margin-bottom:10px; }
.metric-value { font-size:24px; font-weight:800; color:#fff; line-height:1.1; }
.metric-sub { font-size:11px; color:rgba(255,255,255,0.45); margin-top:8px; }

@media(max-width:620px) { .dashboard-metrics { grid-template-columns:1fr; } }

.activity-row { justify-content:space-between; }
.activity-icon { width:38px; height:38px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:16px; flex-shrink:0; }
.activity-icon.dep { background:rgba(0,212,255,0.15); }
.activity-icon.wit { background:rgba(255,100,100,0.15); }
.activity-icon.bon { background:rgba(102,126,234,0.15); }
.activity-info { flex:1; min-width:0; }
.activity-name { font-size:12px; font-weight:700; color:#fff; }
.activity-date { font-size:10px; color:rgba(255,255,255,0.38); margin-top:2px; }
.activity-amount { font-size:13px; font-weight:700; }
.activity-amount.pos { color:#4cff91; }
.activity-amount.neg { color:#ff6b6b; }
.activity-sub { font-size:10px; color:rgba(255,255,255,0.35); text-align:right; }

.rewards-card { padding:18px; display:flex; justify-content:space-between; align-items:center; gap:12px; background:linear-gradient(135deg, rgba(102,126,234,0.18), rgba(118,75,162,0.14)); }
.rewards-left .rewards-label, .bmc-label, .bmc-sub { font-size:10px; color:rgba(255,255,255,0.45); text-transform:uppercase; letter-spacing:0.08em; }
.rewards-left .rewards-val, .gift-val { font-size:24px; font-weight:800; color:#fff; }
.rewards-right { text-align:right; }
.rewards-right .gift-label { font-size:10px; color:rgba(255,255,255,0.4); }
.claim-btn-small { margin-top:10px; padding:9px 18px; border:none; border-radius:20px; background:linear-gradient(135deg,#667eea,#764ba2); color:#fff; cursor:pointer; font-size:11px; font-weight:700; }

.bottom-nav { 
    position:fixed; bottom:0; left:0; width:100%; height:75px; 
    background:rgba(2, 10, 24, 0.92); backdrop-filter:blur(20px); -webkit-backdrop-filter:blur(20px);
    display:flex; justify-content:space-around; align-items:center; z-index:1000; 
    border-top:1px solid rgba(0, 212, 255, 0.2);
    box-shadow: 0 -10px 30px rgba(0,0,0,0.5);
}
.nav-item { 
    display:flex; flex-direction:column; align-items:center; justify-content:center; 
    gap:4px; color:rgba(255,255,255,0.4); font-size:10px; font-weight:700; 
    letter-spacing:0.05em; cursor:pointer; width:20%; transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1); 
}
.nav-item i { font-size:22px; transition: transform 0.3s ease; }
.nav-item.active { color:#00d4ff; }
.nav-item.active i { 
    transform: translateY(-4px); 
    filter: drop-shadow(0 0 8px rgba(0, 212, 255, 0.6));
}
.nav-center-btn {
    width: 58px; height: 58px; background: linear-gradient(135deg, #00d4ff, #0066cc);
    border-radius: 50%; display: flex; align-items: center; justify-content: center;
    margin-top: -35px; border: 4px solid #050b14; color: white !important;
    box-shadow: 0 10px 20px rgba(0, 212, 255, 0.4);
    animation: navPulse 2s infinite;
}
@keyframes navPulse {
    0% { box-shadow: 0 10px 20px rgba(0, 212, 255, 0.4); }
    50% { box-shadow: 0 10px 30px rgba(0, 212, 255, 0.7); }
    100% { box-shadow: 0 10px 20px rgba(0, 212, 255, 0.4); }
}

.screen { display:none; }
.screen.active { display:block; }
.page-title { font-size:22px; font-weight:700; color:#ffffff; margin-bottom:1rem; }
.live-badge { display:inline-flex; align-items:center; justify-content:center; background:rgba(74,222,128,0.15); color:#4ade80; font-size:10px; border-radius:20px; padding:2px 8px; }
.balance-change { font-size:12px; color:rgba(255,255,255,0.65); }
.portfolio-card, .rewards-summary-card, .promo-row, .tier-card, .claim-tile { background:rgba(255,255,255,0.06); border-radius:20px; border:1px solid rgba(255,255,255,0.1); padding:18px; }
.portfolio-card { display:flex; flex-wrap:wrap; justify-content:space-between; gap:16px; align-items:center; }
.portfolio-main { min-width:220px; }
.portfolio-chart { width:90px; height:90px; border-radius:50%; background:rgba(255,255,255,0.04); display:flex; align-items:center; justify-content:center; }
.portfolio-chart { width:80px; height:80px; border-radius:50%; background:rgba(255,255,255,0.04); display:flex; align-items:center; justify-content:center; }
.portfolio-legend { display:grid; gap:10px; }
.portfolio-legend-row { display:flex; align-items:center; gap:8px; }
.portfolio-legend-dot { width:8px; height:8px; border-radius:50%; }
.market-grid { display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-bottom:16px; }
.portfolio-bar-chart { background:rgba(255,255,255,0.04); border-radius:16px; padding:16px; }
.bar-filter-row { display:flex; gap:10px; flex-wrap:wrap; margin-bottom:12px; }
.filter-pill { padding:6px 12px; border-radius:999px; font-size:11px; color:rgba(255,255,255,0.55); background:rgba(255,255,255,0.08); border:1px solid rgba(255,255,255,0.12); cursor:pointer; }
.filter-pill.active { color:#4ade80; background:rgba(74,222,128,0.15); border-color:rgba(74,222,128,0.25); }
.chart-bars { display:flex; align-items:flex-end; gap:8px; height:90px; }
.chart-bar { flex:1; border-radius:8px 8px 0 0; background:rgba(74,222,128,0.3); position:relative; }
.chart-bar.current { background:#4ade80; }
.chart-labels { display:flex; justify-content:space-between; margin-top:10px; font-size:12px; color:rgba(255,255,255,0.5); }
.holdings-list { border-radius:20px; overflow:hidden; }
.holding-row { display:flex; align-items:center; gap:12px; padding:16px; border-bottom:1px solid rgba(255,255,255,0.08); }
.holding-row:last-child { border-bottom:none; }
.holding-icon { width:36px; height:36px; border-radius:14px; display:flex; align-items:center; justify-content:center; font-size:16px; }
.holding-info { flex:1; min-width:0; }
.holding-name { font-size:13px; font-weight:500; color:#ffffff; margin-bottom:4px; }
.holding-sub { font-size:12px; color:rgba(255,255,255,0.5); }
.holding-value { font-size:13px; font-weight:600; color:#ffffff; text-align:right; }
.holding-change { font-size:11px; margin-top:4px; }
.reward-summary-grid { display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-bottom:16px; }
.promo-row { display:flex; gap:10px; align-items:center; margin-top:12px; }
.promo-row input { flex:1; background:rgba(255,255,255,0.08); border:0.5px solid rgba(255,255,255,0.15); border-radius:12px; color:#ffffff; padding:10px 14px; font-size:13px; outline:none; }
.promo-row button { border:none; border-radius:12px; background:#4ade80; color:#0f1117; font-size:13px; font-weight:600; padding:10px 16px; cursor:pointer; }
.tier-card .tier-row { display:flex; justify-content:space-between; font-size:10px; color:rgba(255,255,255,0.4); margin-top:8px; }
.tier-bar-wrap { background:rgba(255,255,255,0.1); border-radius:6px; height:6px; overflow:hidden; margin:10px 0; }
.tier-bar-fill { height:6px; width:0%; background:linear-gradient(90deg,#4ade80,#fbbf24,#a78bfa,#f87171); transition:width .4s ease; }
.claim-grid { display:grid; grid-template-columns:1fr 1fr; gap:12px; }
.claim-tile { padding:18px; }
.claim-label { font-size:11px; color:rgba(255,255,255,0.5); margin-bottom:8px; text-transform:uppercase; letter-spacing:0.08em; }
.claim-value { font-size:22px; font-weight:700; color:#ffffff; }
.claim-value.gift { color:#fbbf24; }
.reward-history-list { background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.08); border-radius:20px; padding:14px; }
.history-entry { display:flex; align-items:center; gap:12px; padding:12px 0; border-bottom:1px solid rgba(255,255,255,0.08); }
.history-entry:last-child { border-bottom:none; }
.history-icon { width:32px; height:32px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:13px; }
.history-info { flex:1; min-width:0; }
.history-label { font-size:12px; font-weight:500; color:#ffffff; }
.history-sub { font-size:12px; color:rgba(255,255,255,0.5); }
.history-date { font-size:12px; color:rgba(255,255,255,0.5); margin-top:4px; }
.history-amount { font-size:13px; font-weight:600; color:#4ade80; text-align:right; }
@media(max-width:620px){ .dashboard-metrics, .reward-summary-grid, .claim-grid, .market-grid { grid-template-columns:1fr; } .portfolio-card { flex-direction:column; align-items:flex-start; } .promo-row { flex-direction:column; align-items:stretch; } .promo-row button { width:100%; } .holding-row { flex-direction:column; align-items:flex-start; } .holding-value { width:100%; text-align:left; margin-top:8px; } .history-entry { flex-direction:column; align-items:flex-start; } }

.sidebar-overlay { position:fixed; inset:0; background:rgba(0,0,0,0.7); opacity:0; pointer-events:none; transition:opacity .3s; z-index:998; }
.sidebar-overlay.open { opacity:1; pointer-events:all; }
.sidebar { 
    position:fixed; top:0; height:100%; width:100%; max-width:420px; 
    background:linear-gradient(180deg,#050d1a 0%,#020810 100%); 
    transition:transform .35s cubic-bezier(0.4,0,0.2,1); 
    z-index:1002; overflow-y:auto; box-shadow:0 0 60px rgba(0,0,0,0.35);
}
#menu-sidebar { left: 0; transform: translateX(-110%); border-radius: 0 24px 24px 0; }
#menu-sidebar.open { transform: translateX(0); }
.sidebar:not(#menu-sidebar) { right: 0; transform: translateX(110%); border-radius: 24px 0 0 24px; }
.sidebar:not(#menu-sidebar).open { transform: translateX(0); }

.sidebar-header { display:flex; align-items:center; justify-content:space-between; padding:48px 20px 20px; border-bottom:1px solid rgba(255,255,255,0.08); background:rgba(0,0,0,0.32); }
.sidebar-title { font-size:18px; font-weight:700; color:#fff; }
.sidebar-close { width:36px; height:36px; border-radius:50%; border:none; background:rgba(255,255,255,0.08); color:#fff; cursor:pointer; display:flex; align-items:center; justify-content:center; }
.sidebar-close:hover { background: rgba(255,107,107,0.2); color: #ff6b6b; }
.sidebar-body { padding:24px 20px; }

.menu-item { display:flex; align-items:center; justify-content:space-between; padding:16px; border-radius:16px; background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.07); margin-bottom:10px; cursor:pointer; transition:all .2s; }
.menu-item:hover { background:rgba(0,212,255,0.08); border-color:rgba(0,212,255,0.18); }
.menu-item-left { display:flex; align-items:center; gap:12px; }
.menu-icon { 
    width:46px; height:46px; border-radius:14px; display:flex; align-items:center; justify-content:center; font-size:20px; 
    color:#fff; background:linear-gradient(135deg, #00d4ff, #0066aa); box-shadow: 0 6px 15px rgba(0, 212, 255, 0.3); border: 1px solid rgba(255,255,255,0.1);
}
.menu-icon.orange { background:linear-gradient(135deg, #ff9800, #f57c00); box-shadow: 0 6px 15px rgba(255, 152, 0, 0.3); }
.menu-icon.purple { background:linear-gradient(135deg, #667eea, #764ba2); box-shadow: 0 6px 15px rgba(102, 126, 234, 0.3); }
.menu-icon.green { background:linear-gradient(135deg, #4ade80, #22c55e); box-shadow: 0 6px 15px rgba(74, 222, 128, 0.3); }
.menu-icon.red { background:linear-gradient(135deg, #ff6b6b, #ee5a24); box-shadow: 0 6px 15px rgba(255, 107, 107, 0.3); }

.menu-text .mtitle { font-size:13px; font-weight:700; color:#fff; }
.menu-text .msub { font-size:11px; color:rgba(255,255,255,0.4); }
.menu-chevron { color:rgba(255,255,255,0.25); font-size:14px; }

.profile-avatar-big { width:72px; height:72px; border-radius:50%; margin:0 auto 10px; background:linear-gradient(135deg,#00d4ff,#0066aa); display:flex; align-items:center; justify-content:center; color:#fff; font-size:28px; font-weight:800; border:3px solid rgba(0,212,255,0.35); }
.profile-name { text-align:center; font-size:18px; font-weight:700; margin-bottom:4px; }
.profile-sub { text-align:center; color:rgba(255,255,255,0.45); font-size:12px; margin-bottom:20px; }
.info-row { display:flex; justify-content:space-between; align-items:center; padding:12px 0; border-bottom:1px solid rgba(255,255,255,0.08); }
.info-row-label { font-size:12px; color:rgba(255,255,255,0.45); }
.info-row-value { font-size:12px; font-weight:700; color:#fff; }

.input-field { width:100%; padding:14px 16px; border-radius:14px; background:rgba(255,255,255,0.07); border:1px solid rgba(255,255,255,0.12); color:#fff; font-size:14px; outline:none; margin:8px 0; }
.input-field:focus { border-color:#00d4ff; background:rgba(0,212,255,0.06); }
.input-field::placeholder { color:rgba(255,255,255,0.35); }
.phone-row { display:flex; gap:0; margin:8px 0; }
.phone-prefix-new { background:linear-gradient(135deg,#00d4ff,#0099cc); color:#fff; padding:14px 16px; border-radius:14px 0 0 14px; font-weight:700; font-size:14px; }
.phone-input-new { flex:1; padding:14px 16px; border-radius:0 14px 14px 0; border:1px solid rgba(255,255,255,0.12); border-left:none; background:rgba(255,255,255,0.07); color:#fff; font-size:14px; }
.phone-input-new:focus { border-color:#00d4ff; }
.network-row { display:flex; gap:10px; margin:8px 0; }
.net-logo { height:36px; opacity:0.35; border-radius:8px; padding:4px 10px; background:rgba(255,255,255,0.06); cursor:pointer; transition:all .2s; }
.net-logo.active { opacity:1; background:rgba(0,212,255,0.1); border:1px solid rgba(0,212,255,0.25); }

.deposit-plan-row { display:flex; gap:10px; margin:12px 0; }
.dep-plan-btn { flex:1; padding:14px; border-radius:16px; background:rgba(255,255,255,0.06); border:1px solid rgba(255,255,255,0.1); color:#fff; text-align:center; cursor:pointer; transition:all .2s; }
.dep-plan-btn.active { background:rgba(0,212,255,0.15); border-color:#00d4ff; color:#00d4ff; }
.price-scroller-new { display:flex; align-items:center; justify-content:space-between; background:rgba(255,255,255,0.06); border-radius:16px; padding:14px 18px; margin:12px 0; }
.price-arrow { font-size:24px; color:#00d4ff; cursor:pointer; }
.price-center { text-align:center; }
.price-center span { display:block; }
.price-center .price-display { font-size:24px; font-weight:800; color:#fff; }
.price-sub { font-size:11px; color:rgba(255,255,255,0.45); margin-top:3px; }
.big-btn { width:100%; padding:16px; border:none; border-radius:16px; font-size:15px; font-weight:700; cursor:pointer; transition:opacity .2s, transform .2s; }
.big-btn:hover { transform:translateY(-1px); opacity:.95; }
.big-btn.cyan { background:linear-gradient(135deg,#00d4ff,#0099cc); color:#fff; }
.big-btn.orange { background:linear-gradient(135deg,#ff9800,#f57c00); color:#fff; }
.big-btn.purple { background:linear-gradient(135deg,#667eea,#764ba2); color:#fff; }
.big-btn.red { background:linear-gradient(135deg,#ff4444,#cc0000); color:#fff; }
.big-btn.secondary { background:rgba(255,255,255,0.08); color:rgba(255,255,255,0.75); border:1px solid rgba(255,255,255,0.12); }
.maturity-note, .withdraw-note { border-radius:14px; padding:12px; margin:12px 0; font-size:12px; line-height:1.5; }
.maturity-note { background:rgba(0,212,255,0.08); border:1px solid rgba(0,212,255,0.2); color:rgba(0,212,255,0.8); }
.withdraw-note { background:rgba(255,152,0,0.1); border:1px solid rgba(255,152,0,0.3); color:#ff9800; }

.bonus-header-card, .bonus-mini-card { background:rgba(255,255,255,0.05); border:1px solid rgba(255,255,255,0.08); border-radius:18px; padding:16px; }
.bonus-header-card { background:linear-gradient(135deg,rgba(102,126,234,0.25),rgba(118,75,162,0.18)); border-color:rgba(102,126,234,0.28); }
.bonus-total-label { font-size:10px; color:rgba(255,255,255,0.45); text-transform:uppercase; letter-spacing:0.08em; margin-bottom:8px; }
.bonus-total-val { font-size:32px; font-weight:800; color:#fff; }
.bonus-split { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-bottom:16px; }
.bonus-mini-card .bmc-label { margin-bottom:8px; }
.bmc-val { font-size:20px; font-weight:800; color:#fff; }
.bmc-val.cyan { color:#00d4ff; }
.bmc-val.orange { color:#ff9800; }
.bonus-deposit-row { background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.07); border-radius:16px; }
.bdr-icon { width:36px; height:36px; border-radius:12px; display:flex; align-items:center; justify-content:center; font-size:16px; background:rgba(255,255,255,0.08); }
.bdr-amount { font-size:13px; font-weight:700; }
.bdr-status { font-size:10px; margin-top:4px; }
.status-ready { color:#4cff91; }
.status-wait { color:rgba(255,255,255,0.35); }
.status-claimed { color:rgba(255,255,255,0.35); }
.tier-bar-wrap { background:rgba(255,255,255,0.07); border-radius:20px; height:8px; overflow:hidden; margin:10px 0; }
.tier-bar-fill { height:8px; width:0; background:linear-gradient(90deg,#667eea,#764ba2); }
.tier-row { display:flex; justify-content:space-between; font-size:10px; color:rgba(255,255,255,0.35); }
.prev-reward-row { border-bottom:1px solid rgba(255,255,255,0.05); }
.prev-reward-row:last-child { border-bottom:none; }
.prev-reward-icon { font-size:20px; margin-right:10px; }
.prev-reward-title { font-size:12px; font-weight:700; color:#fff; }
.prev-reward-sub { font-size:10px; color:rgba(255,255,255,0.4); }
.prev-reward-amount { font-size:13px; font-weight:700; color:#4cff91; }

#balanceDonut { width:70px; height:70px; }

@media(max-width:420px){ .two-col{grid-template-columns:1fr;} .header{padding:0 12px;} .dash-body{padding:88px 12px 90px;} }
@media(max-width:480px){ 
    .two-col, .dashboard-metrics, .market-grid, .reward-summary-grid, .claim-grid { grid-template-columns:1fr !important; } 
    .header{padding:0 12px;} 
    .dash-body{padding:85px 12px 100px;} 
    .balance-amount { font-size: 28px; }
    .balance-row { flex-direction: column; align-items: flex-start; }
    .balance-donut-wrap { margin: 10px auto; }
    .action-pill { padding: 8px 12px; font-size: 11px; }
}

#hdr-clock {
    font-family: 'Courier New', monospace;
    font-weight: 700;
    background: rgba(0, 212, 255, 0.1);
    padding: 4px 10px;
    border-radius: 12px;
    text-align: center;
    line-height: 1.3;
    margin-top: 4px;
}

body.white-theme #hdr-clock {
    background: rgba(0, 0, 0, 0.05);
    color: #000;
}

body.black-theme #hdr-clock {
    background: rgba(0, 212, 255, 0.15);
    color: #00d4ff;
}

/* Investment Table Specific White Theme Fixes */
body.white-theme #invest-table-sidebar table {
    background: #f8f9fa;
    border-radius: 12px;
    overflow: hidden;
}
body.white-theme #invest-table-sidebar th {
    background: #e3f2fd;
    color: #0066cc;
    font-weight: 700;
    padding: 12px;
}
body.white-theme #invest-table-sidebar td {
    background: #ffffff;
    color: #333333;
    border-bottom: 1px solid #e0e0e0;
}
body.white-theme #invest-table-sidebar tr:hover td {
    background: #f5f5f5;
}
body.white-theme #invest-table-sidebar .sidebar-body > div[style*="color:#00d4ff"] {
    color: #0066cc !important;
    background: rgba(0,102,204,0.1);
    padding: 8px 12px;
    border-radius: 12px;
    display: inline-block;
}
body.white-theme #invest-table-sidebar .sidebar-body > div[style*="color:#ff9800"] {
    color: #e65100 !important;
    background: rgba(230,81,0,0.1);
    padding: 8px 12px;
    border-radius: 12px;
    display: inline-block;
}

/* Enhanced Search Bar Styling */
.search-container { transition: all 0.3s ease; }
.search-container:focus-within { border-color: #00d4ff !important; box-shadow: 0 0 20px rgba(0,212,255,0.2); background: rgba(255,255,255,0.12) !important; }
body.white-theme .search-container { background: #f0f2f5 !important; border-color: #0066cc !important; }
body.white-theme .search-container:focus-within { background: #ffffff !important; box-shadow: 0 0 20px rgba(0,102,204,0.15); }
body.white-theme .search-container input { color: #1a1a1a !important; }
body.white-theme .search-container input::placeholder { color: #666666 !important; }
.search-suggestion { padding: 12px 18px; cursor: pointer; transition: all 0.2s ease; border-left: 3px solid transparent; }
.search-suggestion:hover { background: rgba(0,212,255,0.15); border-left-color: #00d4ff; transform: translateX(5px); }
body.white-theme .search-suggestion { color: #1a1a1a !important; border-bottom: 1px solid #e0e0e0; }
body.white-theme .search-suggestion:hover { background: rgba(0,102,204,0.08); border-left-color: #0066cc; }

/* Smooth Animations & Hover Effects */
.glass-card, .balance-card, .sidebar { transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1); }
.action-pill, .big-btn { transition: all 0.2s ease; position: relative; overflow: hidden; }
.action-pill:active, .big-btn:active { transform: scale(0.97); }
.premium-text {
    background: linear-gradient(135deg, #00d4ff, #ff9800);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-weight: 800;
}
.portfolio-card, .metric-card, .rewards-card { transition: transform 0.2s ease, box-shadow 0.2s ease; }
.portfolio-card:hover, .metric-card:hover, .rewards-card:hover { transform: translateY(-4px); box-shadow: 0 20px 40px rgba(0,0,0,0.2); }
body.white-theme .portfolio-card:hover, body.white-theme .metric-card:hover, body.white-theme .rewards-card:hover { box-shadow: 0 20px 40px rgba(0,0,0,0.1); }
@keyframes spin { to { transform: rotate(360deg); } }
.loading-spinner { animation: spin 1s linear infinite; }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
.notification-badge { animation: pulse 2s ease-in-out infinite; }

/* Tier System Modernization */
body.white-theme .tier-badge div:last-child { color: #555 !important; }
body.white-theme #next-tier-info { background: rgba(0,102,204,0.08) !important; color: #0066cc !important; }
.toast-notification {
    position: fixed; bottom: 85px; right: 15px; padding: 8px 14px; border-radius: 10px;
    color: white; z-index: 9999; display: flex; align-items: center; gap: 8px;
    font-size: 11px; font-weight: 600; box-shadow: 0 4px 15px rgba(0,0,0,0.3);
    animation: slideInRight 0.4s cubic-bezier(0.4, 0, 0.2, 1) forwards;
    max-width: 240px; backdrop-filter: blur(8px); border: 1px solid rgba(255,255,255,0.1);
}

.ussd-floater {
    position: fixed; top: 20px; left: 50%; transform: translateX(-50%);
    width: 90%; max-width: 420px; background: rgba(0, 10, 20, 0.98);
    border: 2px solid #00d4ff; border-radius: 24px; padding: 22px;
    z-index: 10005; box-shadow: 0 25px 50px rgba(0,0,0,0.7);
    animation: slideDownToast 0.45s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards;
    backdrop-filter: blur(15px); -webkit-backdrop-filter: blur(15px); color: white;
}
@keyframes slideDownToast { from { top: -200px; opacity: 0; } to { top: 20px; opacity: 1; } }
</style>

<div class="sidebar-overlay" id="overlay" onclick="closeAll()"></div>
<div class="header">
    <div class="header-left">
        <div class="avatar-circle" id="hdr-avatar">?</div>
        <div class="greeting-block">
            <div class="good-morning" id="hdr-greeting">Good Morning!</div>
            <div class="username" id="hdr-username">Loading...</div>
            <div id="hdr-clock">--:--:--</div>
        </div>
    </div>
    <div class="header-right">
        <button class="icon-btn" onclick="openSB('bonus-sidebar')"><i class="ti ti-bell"></i></button>
        <button class="icon-btn menu" onclick="openSB('menu-sidebar')"><i class="ti ti-menu-2"></i></button>
    </div>
</div>

<div class="dash-body">
    <div class="screen active" id="screen-dashboard">
        <div class="page-title">Dashboard</div>
        <div class="balance-card">
            <div class="balance-label">Available balance</div>
            <div id="bal-display"></div>
            <div style="display:flex; align-items:center; flex-wrap:wrap; gap:10px; margin-top:10px;">
                <span class="live-badge">Live</span>
                <span class="balance-change">+$0.00 (0.0% Today)</span>
            </div>
            <div class="balance-row" style="margin-top:16px;">
                <div class="balance-actions">
                    <div style="display:none;">
                        <div id="pending-count">0</div>
                        <div id="pending-count-sub"></div>
                        <div id="bonus-countdown"></div>
                        <div id="bonus-count-sub"></div>
                    </div>
                    <button class="action-pill primary" onclick="openSB('deposit-sidebar')"><i class="ti ti-plus"></i> Top Up</button>
                    <button class="action-pill secondary" onclick="openWithdraw()"><i class="ti ti-wallet"></i> Withdraw</button>
                    <button class="action-pill primary" onclick="openSB('invest-table-sidebar')"><i class="ti ti-chart-line"></i> Invest</button>
                </div>
                <div class="balance-donut-wrap">
                    <canvas id="balanceDonut"></canvas>
                    <div id="maturation-pct" class="maturation-pct-text">0%</div>
                </div>
            </div>
            <div style="display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin-top:18px;">
                <div style="font-size:12px;color:rgba(255,255,255,0.5); line-height:1.4;"><strong style="color:#ffffff; font-size:13px;">Savings</strong><br>40%</div>
                <div style="font-size:12px;color:rgba(255,255,255,0.5); line-height:1.4;"><strong style="color:#ffffff; font-size:13px;">Investments</strong><br>35%</div>
                <div style="font-size:12px;color:rgba(255,255,255,0.5); line-height:1.4;"><strong style="color:#ffffff; font-size:13px;">Crypto</strong><br>25%</div>
            </div>
        </div>

        <div class="section-title">Investment goals</div>
        <div class="goals-card" id="goals-list">
            <div class="goal-row">
                <div class="goal-icon" style="background:rgba(251,191,36,0.2);color:#fbbf24;">☀</div>
                <div class="goal-info">
                    <div class="goal-name">Original Fund</div>
                    <div class="goal-bar-wrap"><div class="goal-bar" style="width:0%;background:#fbbf24;"></div></div>
                    <div class="goal-pct">Status: -- | Amount: 0 FCFA</div>
                </div>
                <div class="goal-amount">0 FCFA</div>
            </div>
            <div class="goal-row">
                <div class="goal-icon" style="background:rgba(248,113,113,0.2);color:#f87171;">🛡</div>
                <div class="goal-info">
                    <div class="goal-name">Daily Fund</div>
                    <div class="goal-bar-wrap"><div class="goal-bar" style="width:0%;background:#f87171;"></div></div>
                    <div class="goal-pct">0 FCFA | 0 FCFA per day</div>
                </div>
                <div class="goal-amount">0 FCFA</div>
            </div>
            <div class="goal-row">
                <div class="goal-icon" style="background:rgba(167,139,250,0.2);color:#a78bfa;">💻</div>
                <div class="goal-info">
                    <div class="goal-name">Reward Goals</div>
                    <div class="goal-bar-wrap"><div class="goal-bar" style="width:0%;background:#a78bfa;"></div></div>
                    <div class="goal-pct">0 FCFA | 0 FCFA bonus</div>
                </div>
                <div class="goal-amount">0 FCFA</div>
            </div>
        </div>

        <div class="dashboard-metrics">
            <div class="metric-card">
                <div class="metric-label">Investment performance</div>
                <div class="metric-value" id="perf-invested">0 FCFA</div>
                <div class="metric-sub">Total value across plans</div>
                <div class="mini-card" style="margin-top:16px; padding:14px; background:rgba(255,255,255,0.05);">
                    <div class="mini-card-label">Active funds return</div>
                    <div class="mini-card-value green" id="perf-withdraw">0 FCFA</div>
                    <div class="mini-card-sub">Expected daily growth</div>
                </div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Performance chart</div>
                <div class="portfolio-bar-chart">
                    <div class="bar-filter-row">
                        <span class="filter-pill active">1M</span>
                        <span class="filter-pill">6M</span>
                        <span class="filter-pill">1Y</span>
                    </div>
                    <div class="chart-bars">
                        <div class="chart-bar" style="height:30%;"></div>
                        <div class="chart-bar" style="height:45%;"></div>
                        <div class="chart-bar" style="height:55%;"></div>
                        <div class="chart-bar current" style="height:70%;"></div>
                        <div class="chart-bar" style="height:50%;"></div>
                    </div>
                    <div class="chart-labels"><span>Mar</span><span>Apr</span><span>May</span><span>Jun</span><span>Jul</span></div>
                </div>
            </div>
        </div>

        <div class="section-title">Recent activity</div>
        <div class="activity-card" id="activity-list">
            <div class="activity-row"><div style="color:rgba(255,255,255,0.35);font-size:13px;padding:10px;">No recent activity</div></div>
        </div>

        <div class="section-title">Rewards and gifts</div>
        <div class="rewards-card">
            <div class="rewards-left">
                <div class="rewards-label">Claimed rewards</div>
                <div class="rewards-val" id="rwd-claimed">0 FCFA</div>
                <div class="rewards-sub">Available for withdrawal</div>
            </div>
            <div class="rewards-right">
                <div class="rewards-label">Gift received</div>
                <div class="gift-val" id="rwd-gift">0 FCFA</div>
                <div class="gift-label">Milestone bonus</div>
            </div>
        </div>
    </div>

    <div class="screen" id="screen-portfolio">
        <div class="page-title">Investment Portfolio</div>
        <div class="portfolio-card">
            <div class="portfolio-main">
                <div class="metric-label">Total portfolio value</div>
                <div class="metric-value" id="portfolio-value">0 FCFA</div>
                <div class="metric-sub" id="portfolio-change">+0.00% this month</div>
            </div>
            <div class="portfolio-chart"><canvas id="portfolioDonut" width="80" height="80"></canvas></div>
            <div class="portfolio-legend">
                <div class="portfolio-legend-row"><span class="portfolio-legend-dot" style="background:#4ade80"></span><span>Holiday</span></div>
                <div class="portfolio-legend-row"><span class="portfolio-legend-dot" style="background:#60a5fa"></span><span>Emergency</span></div>
                <div class="portfolio-legend-row"><span class="portfolio-legend-dot" style="background:#fbbf24"></span><span>Crypto</span></div>
            </div>
        </div>
        <div class="market-grid">
            <div class="mini-card"><div class="mini-card-label">Market gains</div><div class="mini-card-value green">+4.2%</div><div class="mini-card-sub">Portfolio movement</div></div>
            <div class="mini-card"><div class="mini-card-label">Bonus available</div><div class="mini-card-value green" id="portfolio-bonus">0 FCFA</div><div class="mini-card-sub">Ready to claim</div></div>
        </div>
        <div class="portfolio-bar-chart">
            <div class="bar-filter-row">
                <span class="filter-pill active">1M</span>
                <span class="filter-pill">6M</span>
                <span class="filter-pill">1Y</span>
            </div>
            <div class="chart-bars">
                <div class="chart-bar" style="height:20%;"></div>
                <div class="chart-bar" style="height:35%;"></div>
                <div class="chart-bar" style="height:55%;"></div>
                <div class="chart-bar current" style="height:78%;"></div>
                <div class="chart-bar" style="height:60%;"></div>
            </div>
            <div class="chart-labels"><span>Jan</span><span>Feb</span><span>Mar</span><span>Apr</span><span>May</span></div>
        </div>
        <div class="section-title">Holdings</div>
        <div class="holdings-list" id="holdings-list">
            <div class="holding-row"><div style="color:rgba(255,255,255,0.35);font-size:13px;padding:10px;">No holdings yet</div></div>
        </div>
    </div>

    <div class="screen" id="screen-rewards">
        <div class="page-title">Rewards Center</div>
        <div class="reward-summary-grid">
            <div class="rewards-summary-card"><div class="claim-label">Claimed rewards</div><div class="claim-value" id="reward-summary-claimed">0 FCFA</div></div>
            <div class="rewards-summary-card"><div class="claim-label">Gifts received</div><div class="claim-value gift" id="reward-summary-gifts">0 FCFA</div></div>
        </div>
        <div class="promo-row">
            <input type="text" placeholder="Enter promo code" aria-label="Promo code">
            <button type="button">Entry</button>
        </div>
        <div class="tier-card" style="margin-top:16px;">
            <div class="claim-label">Tiered rewards program</div>
            <div style="display:flex; gap:12px; justify-content:space-between; margin-top:12px; flex-wrap:wrap;">
                <div style="text-align:center;"><div class="goal-icon" style="width:36px;height:36px;background:rgba(55,138,221,0.2);color:#60a5fa;">🥉</div><div style="font-size:10px;color:rgba(255,255,255,0.5);margin-top:8px;">Bronze</div></div>
                <div style="text-align:center;"><div class="goal-icon" style="width:36px;height:36px;background:rgba(74,222,128,0.2);color:#4ade80;">🥈</div><div style="font-size:10px;color:rgba(255,255,255,0.5);margin-top:8px;">Silver</div></div>
                <div style="text-align:center;"><div class="goal-icon" style="width:36px;height:36px;background:rgba(251,191,36,0.2);color:#fbbf24;">🏆</div><div style="font-size:10px;color:rgba(255,255,255,0.5);margin-top:8px;">Gold</div></div>
                <div style="text-align:center;"><div class="goal-icon" style="width:36px;height:36px;background:rgba(167,139,250,0.2);color:#a78bfa;">👑</div><div style="font-size:10px;color:rgba(255,255,255,0.5);margin-top:8px;">Platinum</div></div>
            </div>
            <div class="tier-bar-wrap"><div class="tier-bar-fill" id="reward-tier-bar" style="width:0%;"></div></div>
            <div class="tier-row"><span>500</span><span>1000</span><span>1500</span><span>2500</span></div>
            <div style="font-size:12px;color:rgba(255,255,255,0.5);text-align:center;margin-top:6px;">Earn more points by investing and claiming rewards.</div>
        </div>
        <div class="claim-grid" style="margin-top:16px;">
            <div class="claim-tile"><div class="claim-label">Claimed rewards amount</div><div class="claim-value" id="reward-claimed-amount">0 FCFA</div><div class="claim-label" style="margin-top:8px;">Milestone 0%</div></div>
            <div class="claim-tile"><div class="claim-label">Gifts received amount</div><div class="claim-value gift" id="reward-gift-amount">0 FCFA</div><div class="claim-label" style="margin-top:8px;">Next gift in 30d</div></div>
        </div>
        <div class="section-title">Previous details</div>
        <div class="reward-history-list" id="reward-history-list">
            <div style="color:rgba(255,255,255,0.35);font-size:13px;padding:10px;">No reward history yet</div>
        </div>
    </div>
</div>

<div class="bottom-nav">
    <div class="nav-item" onclick="openSB('invest-table-sidebar')"><i class="ti ti-trending-up"></i><span>Invest</span></div>
    <div class="nav-item" data-screen="portfolio" onclick="setActiveScreen('portfolio')"><i class="ti ti-wallet"></i><span>Portfolio</span></div>
    <div class="nav-item nav-center-btn active" data-screen="dashboard" onclick="setActiveScreen('dashboard')"><i class="ti ti-home"></i></div>
    <div class="nav-item" data-screen="rewards" onclick="setActiveScreen('rewards')"><i class="ti ti-gift"></i><span>Rewards</span></div>
    <div class="nav-item" onclick="openSB('profile-sidebar')"><i class="ti ti-user"></i><span>Profile</span></div>
</div>

<div class="sidebar" id="menu-sidebar">
    <div class="sidebar-header">
        <span class="sidebar-title"><i class="fa fa-bars" style="color:#00d4ff;margin-right:8px;"></i> Menu</span>
        <button class="sidebar-close" onclick="closeSB('menu-sidebar')"><i class="fa fa-times"></i></button>
    </div>
    <div class="sidebar-body">
        <div class="search-wrapper" style="position: relative; margin-bottom: 20px;">
            <div class="search-container" style="display: flex; align-items: center; background: rgba(255,255,255,0.08); border-radius: 30px; border: 1px solid rgba(0,212,255,0.3);">
                <i class="fa fa-search" style="position: absolute; left: 18px; color: #00d4ff; font-size: 16px; z-index: 1;"></i>
                <input id="menu-search" type="text" placeholder="🔍 Search actions..." oninput="menuSearch()"
                    style="width: 100%; padding: 14px 18px 14px 48px; background: transparent; border: none; color: inherit; font-size: 14px; border-radius: 30px; outline: none;">
                <div id="search-clear" onclick="clearSearch()" style="position: absolute; right: 18px; cursor: pointer; opacity: 0.6; display: none;">
                    <i class="fa fa-times-circle"></i>
                </div>
            </div>
            <div id="menu-search-suggestions" class="search-suggestions" style="position: absolute; width: 100%; top: 55px; display: none; z-index: 100; background: rgba(0,0,0,0.95); border-radius: 16px; overflow: hidden; box-shadow: 0 20px 40px rgba(0,0,0,0.3); backdrop-filter: blur(10px);">
            </div>
        </div>
        <div class="menu-item" onclick="openSB('profile-sidebar');closeSB('menu-sidebar')">
            <div class="menu-item-left"><div class="menu-icon"><i class="fa fa-user-circle"></i></div><div class="menu-text"><div class="mtitle">Profile</div><div class="msub">View your account info</div></div></div>
            <i class="fa fa-chevron-right menu-chevron"></i>
        </div>
        <div class="menu-item" onclick="openSB('security-sidebar');closeSB('menu-sidebar')">
            <div class="menu-item-left"><div class="menu-icon"><i class="fa fa-shield-alt"></i></div><div class="menu-text"><div class="mtitle">Security Center</div><div class="msub">Change password</div></div></div>
            <i class="fa fa-chevron-right menu-chevron"></i>
        </div>
        <div class="menu-item" onclick="openSB('settings-sidebar');closeSB('menu-sidebar')">
            <div class="menu-item-left"><div class="menu-icon orange"><i class="fa fa-cog"></i></div><div class="menu-text"><div class="mtitle">Settings</div><div class="msub">Theme & language</div></div></div>
            <i class="fa fa-chevron-right menu-chevron"></i>
        </div>
        <div class="menu-item" onclick="openSB('bonus-sidebar');closeSB('menu-sidebar')">
            <div class="menu-item-left"><div class="menu-icon purple"><i class="fa fa-gift"></i></div><div class="menu-text"><div class="mtitle">Claim Bonus</div><div class="msub">View & collect rewards</div></div></div>
            <i class="fa fa-chevron-right menu-chevron"></i>
        </div>
        <div class="menu-item" onclick="openSharePanel();closeSB('menu-sidebar')">
            <div class="menu-item-left"><div class="menu-icon green"><i class="fa fa-share-alt"></i></div><div class="menu-text"><div class="mtitle">Share & Invite</div><div class="msub">Refer friends</div></div></div>
            <i class="fa fa-chevron-right menu-chevron"></i>
        </div>
        <div class="menu-item" onclick="window.location.href='/logout'">
            <div class="menu-item-left"><div class="menu-icon red"><i class="fa fa-sign-out-alt"></i></div><div class="menu-text"><div class="mtitle">Logout</div><div class="msub">Sign out of account</div></div></div>
            <i class="fa fa-chevron-right menu-chevron"></i>
        </div>
    </div>
</div>

<div class="sidebar" id="profile-sidebar">
    <div class="sidebar-header">
        <span class="sidebar-title"><i class="fa fa-user" style="color:#00d4ff;margin-right:8px;"></i> Profile</span>
        <button class="sidebar-close" onclick="closeSB('profile-sidebar')"><i class="fa fa-times"></i></button>
    </div>
    <div class="sidebar-body">
        <div id="profile-loading" style="text-align: center; padding: 20px;">
            <i class="fa fa-spinner fa-spin"></i> Loading profile...
        </div>
        <div id="profile-content" style="display: none;">
            <div class="profile-avatar-big" id="prof-avatar">?</div>
            <div class="profile-name" id="prof-name">—</div>
            <div class="profile-sub" id="prof-uid">UID: —</div>
            <div class="info-row"><span class="info-row-label"><i class="fa fa-phone"></i> Phone</span><span class="info-row-value" id="pi-phone">—</span></div>
            <div class="info-row"><span class="info-row-label"><i class="fa fa-envelope"></i> Gmail</span><span class="info-row-value" id="pi-gmail">—</span></div>
            <div class="info-row"><span class="info-row-label"><i class="fa fa-venus-mars"></i> Gender</span><span class="info-row-value" id="pi-gender">—</span></div>
            <div class="info-row"><span class="info-row-label"><i class="fa fa-calendar"></i> Year of Birth</span><span class="info-row-value" id="pi-year">—</span></div>
            <div class="info-row"><span class="info-row-label"><i class="fa fa-map-marker-alt"></i> Region</span><span class="info-row-value" id="pi-region">—</span></div>
            <div class="info-row"><span class="info-row-label"><i class="fa fa-chart-line"></i> Total Invested</span><span class="info-row-value" id="pi-invested" style="color:#00d4ff;">0 FCFA</span></div>
            <div class="info-row"><span class="info-row-label"><i class="fa fa-trophy"></i> Total Earned</span><span class="info-row-value" id="pi-earned" style="color:#4cff91;">0 FCFA</span></div>
            <button class="big-btn red" style="margin-top:20px; width:100%;" onclick="window.location.href='/logout'">
                <i class="fa fa-sign-out-alt"></i> Logout
            </button>
        </div>
    </div>
</div>

<div class="sidebar" id="deposit-sidebar">
    <div class="sidebar-header">
        <span class="sidebar-title" id="dep-title">Investment List</span>
        <button class="sidebar-close" onclick="closeSB('deposit-sidebar')"><i class="fa fa-times"></i></button>
    </div>
    <div class="sidebar-body">
        <div style="font-size:12px;color:rgba(255,255,255,0.85);margin-bottom:14px;font-weight:700;display:flex;align-items:center;gap:10px;">📱 <span id="dep-phone-label">Your Registered Phone</span></div>
        <div class="phone-row">
            <div class="phone-prefix-new">+237</div>
            <input type="tel" class="phone-input-new" id="dep-phone" maxlength="9" placeholder="6XXXXXXXX" oninput="detectDepNetwork(this.value)">
        </div>
        <div class="network-row" style="margin-top:12px;">
            <img src="https://upload.wikimedia.org/wikipedia/commons/a/af/MTN_Logo.svg" class="net-logo" id="dep-mtn">
            <img src="https://upload.wikimedia.org/wikipedia/commons/c/c8/Orange_logo.svg" class="net-logo" id="dep-orange">
        </div>
        <div class="deposit-plan-row" style="margin-top:18px; gap:12px;">
            <div class="dep-plan-btn active" id="dp-std" onclick="setDepPlan('std')">STANDARD<div style="font-size:10px;font-weight:400;opacity:0.8;margin-top:4px;">15 Days · 25%/day</div></div>
            <div class="dep-plan-btn" id="dp-vip" onclick="setDepPlan('vip')">VIP<div style="font-size:10px;font-weight:400;opacity:0.8;margin-top:4px;">30 Days · 25%/day</div></div>
        </div>
        <div id="dep-amount-cards" style="display:grid;grid-template-columns:1fr;gap:18px;margin-top:18px;">
        </div>
        <div id="dep-confirm-overlay" style="display:none; position:relative; margin-top:20px;">
            <div style="display:flex;flex-direction:column;gap:16px;padding:18px;border:1px solid rgba(255,255,255,0.12);border-radius:22px;background:rgba(255,255,255,0.05);backdrop-filter:blur(10px);">
                <div style="display:flex;align-items:center;gap:10px;color:#4cff91;font-weight:700;font-size:14px;">
                    <span>✅</span>
                    <div>
                        <div style="font-size:15px;font-weight:800;" id="conf-inv-title">Confirm Investment</div>
                        <div style="font-size:12px;color:rgba(255,255,255,0.65);" id="conf-inv-sub">Review details before confirming</div>
                    </div>
                </div>
                <div style="display:grid;gap:12px;">
                    <div style="display:flex;justify-content:space-between;font-size:13px;color:#fff;"><span id="conf-label-plan">Plan</span><strong id="conf-plan">—</strong></div>
                    <div style="display:flex;justify-content:space-between;font-size:13px;color:#fff;"><span id="conf-label-amount">Prix unitaire</span><strong id="conf-amount">—</strong></div>
                    <div style="display:flex;justify-content:space-between;font-size:13px;color:#fff;"><span id="conf-label-days">Durée</span><strong id="conf-days">—</strong></div>
                    <div style="display:flex;justify-content:space-between;font-size:13px;color:#fff;"><span id="conf-label-daily">Revenus quotidiens</span><strong id="conf-daily">—</strong></div>
                    <div style="display:flex;justify-content:space-between;font-size:13px;color:#fff;"><span id="conf-label-total">Revenu total</span><strong id="conf-total">—</strong></div>
                    <div style="display:flex;justify-content:space-between;font-size:13px;color:#fff;"><span id="conf-label-bonus">Bonus</span><strong id="conf-bonus">—</strong></div>
                </div>
                <button class="big-btn cyan" onclick="makeDepositNew()" style="margin-top:4px;" id="btn-confirm-invest">Confirm & Invest</button>
                <button class="big-btn secondary" onclick="closeDepConfirm()" style="margin-top:0px;" id="btn-cancel">Cancel</button>
            </div>
        </div>
    </div>
</div>

<div class="sidebar" id="bonus-sidebar">
    <div class="sidebar-header">
        <span class="sidebar-title"><i class="fa fa-gift" style="color:#667eea;margin-right:8px;"></i> Rewards Center</span>
        <button class="sidebar-close" onclick="closeSB('bonus-sidebar')"><i class="fa fa-times"></i></button>
    </div>
    <div class="sidebar-body">
        <div class="bonus-split">
            <div class="bonus-mini-card">
                <div class="bmc-label">Claimed Rewards</div>
                <div class="bmc-val cyan" id="bon-claimed-val">0 FCFA</div>
                <div class="bmc-sub" id="bon-claimed-pct">0%</div>
            </div>
            <div class="bonus-mini-card">
                <div class="bmc-label">Gifts Received</div>
                <div class="bmc-val orange" id="bon-gift-val">0 FCFA</div>
                <div class="bmc-sub" id="bon-gift-date">—</div>
            </div>
        </div>
        <div style="background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.07); border-radius: 20px; padding: 18px; margin-bottom: 20px;">
            <div style="font-size: 12px; font-weight: 700; color: rgba(255,255,255,0.7); text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 15px; display: flex; align-items: center; gap: 8px;">
                <i class="fa fa-chart-line"></i> 
                <span id="tier-title">TIERED REWARDS PROGRAM</span>
                <span id="tier-points-badge" style="margin-left: auto; background: linear-gradient(135deg,#667eea,#764ba2); padding: 4px 10px; border-radius: 20px; font-size: 10px; color:#fff;">0 pts</span>
            </div>
            
            <div style="display: flex; justify-content: space-between; margin-bottom: 20px; flex-wrap: wrap; gap: 8px;">
                <div class="tier-badge" data-tier="bronze" style="text-align: center; flex: 1; opacity: 0.4; transition: all 0.3s;">
                    <div style="font-size: 28px;">🥉</div>
                    <div style="font-size: 10px; margin-top: 4px; font-weight:700;">BRONZE</div>
                    <div style="font-size: 9px; color: rgba(255,255,255,0.5);">500 pts</div>
                </div>
                <div class="tier-badge" data-tier="silver" style="text-align: center; flex: 1; opacity: 0.4; transition: all 0.3s;">
                    <div style="font-size: 28px;">🥈</div>
                    <div style="font-size: 10px; margin-top: 4px; font-weight:700;">SILVER</div>
                    <div style="font-size: 9px; color: rgba(255,255,255,0.5);">1000 pts</div>
                </div>
                <div class="tier-badge" data-tier="gold" style="text-align: center; flex: 1; opacity: 0.4; transition: all 0.3s;">
                    <div style="font-size: 28px;">🏆</div>
                    <div style="font-size: 10px; margin-top: 4px; font-weight:700;">GOLD</div>
                    <div style="font-size: 9px; color: rgba(255,255,255,0.5);">1500 pts</div>
                </div>
                <div class="tier-badge" data-tier="platinum" style="text-align: center; flex: 1; opacity: 0.4; transition: all 0.3s;">
                    <div style="font-size: 28px;">💎</div>
                    <div style="font-size: 10px; margin-top: 4px; font-weight:700;">PLATINUM</div>
                    <div style="font-size: 9px; color: rgba(255,255,255,0.5);">2000 pts</div>
                </div>
                <div class="tier-badge" data-tier="diamond" style="text-align: center; flex: 1; opacity: 0.4; transition: all 0.3s;">
                    <div style="font-size: 28px;">👑</div>
                    <div style="font-size: 10px; margin-top: 4px; font-weight:700;">DIAMOND</div>
                    <div style="font-size: 9px; color: rgba(255,255,255,0.5);">2500 pts</div>
                </div>
            </div>
            
            <div style="position: relative; margin: 20px 0 12px;">
                <div style="background: rgba(255,255,255,0.1); border-radius: 12px; height: 12px; overflow: hidden; position: relative;">
                    <div id="tier-progress-fill" style="height: 100%; width: 0%; background: linear-gradient(90deg, #cd7f32, #c0c0c0, #ffd700, #b9f2ff, #e5c9ff); border-radius: 12px; transition: width 0.6s cubic-bezier(0.4, 0, 0.2, 1);"></div>
                </div>
                <div style="position: absolute; top: 0; left: 0; width: 100%; height: 12px; pointer-events: none;">
                    <div style="position: absolute; left: 20%; height: 12px; width: 2px; background: rgba(0,0,0,0.3);"></div>
                    <div style="position: absolute; left: 40%; height: 12px; width: 2px; background: rgba(0,0,0,0.3);"></div>
                    <div style="position: absolute; left: 60%; height: 12px; width: 2px; background: rgba(0,0,0,0.3);"></div>
                    <div style="position: absolute; left: 80%; height: 12px; width: 2px; background: rgba(0,0,0,0.3);"></div>
                </div>
            </div>
            
            <div style="display: flex; justify-content: space-between; font-size: 10px; color: rgba(255,255,255,0.5); margin-bottom: 15px;">
                <span>0</span><span>500</span><span>1000</span><span>1500</span><span>2000</span><span>2500</span>
            </div>
            
            <div id="next-tier-info" style="background: rgba(0,212,255,0.1); border-radius: 14px; padding: 12px; text-align: center; font-size: 12px;">
                <i class="fa fa-arrow-up"></i> <span id="next-tier-text">0 pts to next tier</span>
            </div>
        </div>
        <div style="font-size:11px;font-weight:600;color:rgba(255,255,255,0.5);text-transform:uppercase;letter-spacing:0.08em;margin-bottom:10px;">Your Bonus Details</div>
        <div id="bonus-dep-rows"><div style="color:rgba(255,255,255,0.35);font-size:13px;padding:10px 0;">No investments yet</div></div>
        <button class="big-btn purple" onclick="claimBonusNew()" style="margin-top:8px;"><i class="fa fa-gift"></i> Claim All Ready Bonuses</button>
        <div style="font-size:11px;font-weight:600;color:rgba(255,255,255,0.5);text-transform:uppercase;letter-spacing:0.08em;margin:16px 0 10px;">Previous Details</div>
        <div style="background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.07);border-radius:16px;overflow:hidden;" id="prev-rewards-list">
            <div class="prev-reward-row"><div style="color:rgba(255,255,255,0.35);font-size:13px;">No history yet</div></div>
        </div>
    </div>
</div>

<div class="sidebar" id="withdraw-sidebar">
    <div class="sidebar-header">
        <span class="sidebar-title"><i class="fa fa-arrow-circle-down" style="color:#ff9800;margin-right:8px;"></i> Withdraw</span>
        <button class="sidebar-close" onclick="closeSB('withdraw-sidebar')"><i class="fa fa-times"></i></button>
    </div>
    <div class="sidebar-body">
        <div class="withdraw-note"><i class="fa fa-exclamation-triangle"></i> You can only withdraw funds that have <strong>matured</strong> (bonus after bonus days, principal after plan days). Minimum: 1,000 FCFA.</div>
        <div style="font-size:12px;color:rgba(255,255,255,0.5);margin:12px 0 6px;font-weight:600;">Available to Withdraw</div>
        <div style="font-size:28px;font-weight:800;color:#ff9800;margin-bottom:16px;" id="wdw-available">0 FCFA</div>
        <input type="number" class="input-field" id="wdw-amount" placeholder="Enter amount (min 1,000)">
        <button class="big-btn orange" onclick="doWithdraw()"><i class="fa fa-check-circle"></i> Confirm Withdrawal</button>
        <button class="big-btn secondary" onclick="closeSB('withdraw-sidebar')">Cancel</button>
    </div>
</div>

<div class="sidebar" id="history-sidebar">
    <div class="sidebar-header">
        <span class="sidebar-title"><i class="fa fa-history" style="color:#00d4ff;margin-right:8px;"></i> Transaction History</span>
        <button class="sidebar-close" onclick="closeSB('history-sidebar')"><i class="fa fa-times"></i></button>
    </div>
    <div class="sidebar-body" id="hist-list"><div style="color:rgba(255,255,255,0.35);font-size:13px;">No transactions yet</div></div>
</div>

<div class="sidebar" id="security-sidebar">
    <div class="sidebar-header">
        <span class="sidebar-title"><i class="fa fa-shield-alt" style="color:#00d4ff;margin-right:8px;"></i> Security Center</span>
        <button class="sidebar-close" onclick="closeSB('security-sidebar')"><i class="fa fa-times"></i></button>
    </div>
    <div class="sidebar-body">
        <p style="font-size:13px;color:rgba(255,255,255,0.5);margin-bottom:20px;">Change your account password below.</p>
        <input type="password" class="input-field" id="sec-curr" placeholder="Current Password">
        <input type="password" class="input-field" id="sec-new" placeholder="New Password">
        <input type="password" class="input-field" id="sec-conf" placeholder="Confirm New Password">
        <button class="big-btn cyan" onclick="doChangePassword()"><i class="fa fa-lock"></i> Update Password</button>
    </div>
</div>

<div class="sidebar" id="settings-sidebar">
    <div class="sidebar-header">
        <span class="sidebar-title"><i class="fa fa-cog" style="color:#ff9800;margin-right:8px;"></i> Settings</span>
        <button class="sidebar-close" onclick="closeSB('settings-sidebar')"><i class="fa fa-times"></i></button>
    </div>
    <div class="sidebar-body">
        <div style="font-size:12px;color:rgba(255,255,255,0.5);margin-bottom:10px;font-weight:600;">Language</div>
        <div style="display:flex;gap:10px;margin-bottom:20px;">
            <button class="big-btn" style="flex:1;background:rgba(0,212,255,0.1);border:1px solid rgba(0,212,255,0.3);color:#00d4ff;margin-top:0;" onclick="setLang('en')">ENGLISH</button>
            <button class="big-btn" style="flex:1;background:rgba(255,152,0,0.1);border:1px solid rgba(255,152,0,0.3);color:#ff9800;margin-top:0;" onclick="setLang('fr')">FRANCAIS</button>
        </div>
        <div style="font-size:12px;color:rgba(255,255,255,0.5);margin-bottom:10px;font-weight:600;">Theme</div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button class="big-btn" style="flex:1;background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.1);color:#fff;margin-top:0;" onclick="setTheme('standard')">Standard</button>
            <button class="big-btn" style="flex:1;background:rgba(255,255,255,0.9);border:1px solid rgba(255,255,255,0.3);color:#000;margin-top:0;" onclick="setTheme('white')">White</button>
            <button class="big-btn" style="flex:1;background:rgba(0,0,0,0.8);border:1px solid rgba(255,255,255,0.2);color:#fff;margin-top:0;" onclick="setTheme('black')">Black</button>
        </div>
    </div>
</div>

<div class="sidebar" id="invest-table-sidebar">
    <div class="sidebar-header">
        <span class="sidebar-title"><i class="fa fa-chart-line" style="color:#00d4ff;margin-right:8px;"></i> Investment Plans</span>
        <button class="sidebar-close" onclick="closeSB('invest-table-sidebar')"><i class="ti ti-x"></i></button>
    </div>
    <div class="sidebar-body">
        <div style="font-size:13px;font-weight:700;color:#00d4ff;margin-bottom:10px;">STANDARD PLAN (15 Days)</div>
        <table style="width:100%;border-collapse:collapse;font-size:12px;color:#fff;">
            <thead><tr style="background:rgba(0,212,255,0.08);"><th style="padding:10px;text-align:left;">Amount</th><th style="padding:10px;text-align:center;">Daily</th><th style="padding:10px;text-align:right;">Bonus</th></tr></thead>
            <tbody>
                <tr style="border-bottom:1px solid rgba(255,255,255,0.05);"><td style="padding:10px;">3,000</td><td style="padding:10px;text-align:center;">750</td><td style="padding:10px;text-align:right;">1,000</td></tr>
                <tr style="border-bottom:1px solid rgba(255,255,255,0.05);"><td style="padding:10px;">5,000</td><td style="padding:10px;text-align:center;">1,250</td><td style="padding:10px;text-align:right;">1,667</td></tr>
                <tr style="border-bottom:1px solid rgba(255,255,255,0.05);"><td style="padding:10px;">10,000</td><td style="padding:10px;text-align:center;">2,500</td><td style="padding:10px;text-align:right;">3,333</td></tr>
                <tr style="border-bottom:1px solid rgba(255,255,255,0.05);"><td style="padding:10px;">30,000</td><td style="padding:10px;text-align:center;">7,500</td><td style="padding:10px;text-align:right;">10,000</td></tr>
                <tr style="border-bottom:1px solid rgba(255,255,255,0.05);"><td style="padding:10px;">50,000</td><td style="padding:10px;text-align:center;">12,500</td><td style="padding:10px;text-align:right;">16,667</td></tr>
                <tr><td style="padding:10px;">70,000</td><td style="padding:10px;text-align:center;">17,500</td><td style="padding:10px;text-align:right;">23,333</td></tr>
            </tbody>
        </table>
        <div style="font-size:13px;font-weight:700;color:#ff9800;margin:20px 0 10px;">VIP PLAN (30 Days)</div>
        <table style="width:100%;border-collapse:collapse;font-size:12px;color:#fff;">
            <thead><tr style="background:rgba(255,152,0,0.12);"><th style="padding:10px;text-align:left;">Amount</th><th style="padding:10px;text-align:center;">Daily</th><th style="padding:10px;text-align:right;">Bonus</th></tr></thead>
            <tbody>
                <tr style="border-bottom:1px solid rgba(255,255,255,0.05);"><td style="padding:10px;">100,000</td><td style="padding:10px;text-align:center;">25,000</td><td style="padding:10px;text-align:right;">33,333</td></tr>
                <tr style="border-bottom:1px solid rgba(255,255,255,0.05);"><td style="padding:10px;">300,000</td><td style="padding:10px;text-align:center;">75,000</td><td style="padding:10px;text-align:right;">100,000</td></tr>
                <tr style="border-bottom:1px solid rgba(255,255,255,0.05);"><td style="padding:10px;">500,000</td><td style="padding:10px;text-align:center;">125,000</td><td style="padding:10px;text-align:right;">166,667</td></tr>
                <tr style="border-bottom:1px solid rgba(255,255,255,0.05);"><td style="padding:10px;">750,000</td><td style="padding:10px;text-align:center;">187,500</td><td style="padding:10px;text-align:right;">250,000</td></tr>
                <tr style="border-bottom:1px solid rgba(255,255,255,0.05);"><td style="padding:10px;">1,000,000</td><td style="padding:10px;text-align:center;">250,000</td><td style="padding:10px;text-align:right;">333,333</td></tr>
                <tr><td style="padding:10px;">1,500,000</td><td style="padding:10px;text-align:center;">375,000</td><td style="padding:10px;text-align:right;">500,000</td></tr>
            </tbody>
        </table>
    </div>
</div>

<div id="share-panel" style="display:none; position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(0,0,0,0.92); z-index:9999; overflow-y:auto; padding:20px;">
    <div style="max-width:500px; margin:0 auto; padding-top:60px;">
        <div style="text-align:center; margin-bottom:30px;">
            <div style="font-size:50px; margin-bottom:10px;">🔗</div>
            <h2 style="color:#00d4ff; font-size:24px; font-weight:800;">SHARE & INVITE</h2>
        </div>
        <div style="background:rgba(255,255,255,0.08); border:1px solid rgba(0,212,255,0.3); border-radius:20px; padding:18px; margin-bottom:25px; display:flex; align-items:center; gap:12px;">
            <div id="share-link-text" style="flex:1; font-size:13px; color:#00d4ff; word-break:break-all; font-family:monospace;"></div>
            <button onclick="copyShareLink()" style="background:linear-gradient(135deg,#00d4ff,#0099cc); border:none; border-radius:12px; padding:10px 16px; color:white; cursor:pointer; font-weight:bold; white-space:nowrap; font-size:13px;"><i class="fa fa-copy"></i> COPY</button>
        </div>
        <div style="display:flex; flex-direction:column; gap:14px;">
            <div onclick="shareVia('whatsapp')" style="background:linear-gradient(135deg,#25D366,#128C7E); border-radius:20px; padding:18px 22px; display:flex; align-items:center; gap:16px; cursor:pointer; box-shadow:0 12px 30px rgba(37,211,102,0.2);"><div style="width:48px;height:48px;background:white;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:24px;color:#25D366;"><i class="fab fa-whatsapp"></i></div><div><div style="font-weight:800;font-size:17px;color:white;">WhatsApp</div><div style="font-size:12px;color:rgba(255,255,255,0.85);">Share with contacts & groups</div></div></div>
            <div onclick="shareVia('telegram')" style="background:linear-gradient(135deg,#0088cc,#33a3ef); border-radius:20px; padding:18px 22px; display:flex; align-items:center; gap:16px; cursor:pointer; box-shadow:0 12px 30px rgba(0,136,204,0.2);"><div style="width:48px;height:48px;background:white;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:24px;color:#0088cc;"><i class="fab fa-telegram-plane"></i></div><div><div style="font-weight:800;font-size:17px;color:white;">Telegram</div><div style="font-size:12px;color:rgba(255,255,255,0.85);">Share to chats & channels</div></div></div>
            <div onclick="shareVia('facebook')" style="background:linear-gradient(135deg,#1877F2,#4267B2); border-radius:20px; padding:18px 22px; display:flex; align-items:center; gap:16px; cursor:pointer; box-shadow:0 12px 30px rgba(24,119,242,0.2);"><div style="width:48px;height:48px;background:white;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:24px;color:#1877F2;"><i class="fab fa-facebook-f"></i></div><div><div style="font-weight:800;font-size:17px;color:white;">Facebook</div><div style="font-size:12px;color:rgba(255,255,255,0.85);">Share a join link</div></div></div>
            <div onclick="shareVia('instagram')" style="background:linear-gradient(135deg,#feda75,#fa7e1e,#d62976,#962fbf); border-radius:20px; padding:18px 22px; display:flex; align-items:center; gap:16px; cursor:pointer; box-shadow:0 12px 30px rgba(230,72,115,0.2);"><div style="width:48px;height:48px;background:white;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:24px;color:#E1306C;"><i class="fab fa-instagram"></i></div><div><div style="font-weight:800;font-size:17px;color:white;">Instagram</div><div style="font-size:12px;color:rgba(255,255,255,0.85);">Copy link and open Instagram</div></div></div>
            <div onclick="shareVia('tiktok')" style="background:linear-gradient(135deg,#69C9D0,#010101); border-radius:20px; padding:18px 22px; display:flex; align-items:center; gap:16px; cursor:pointer; box-shadow:0 12px 30px rgba(0,0,0,0.25);"><div style="width:48px;height:48px;background:white;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:24px;color:#010101;"><i class="fab fa-tiktok"></i></div><div><div style="font-weight:800;font-size:17px;color:white;">TikTok</div><div style="font-size:12px;color:rgba(255,255,255,0.85);">Copy link and open TikTok</div></div></div>
        </div>
        <button onclick="closeSharePanel()" style="width:100%; margin-top:25px; margin-bottom:40px; padding:16px; background:rgba(255,255,255,0.08); border:1px solid rgba(255,255,255,0.15); border-radius:20px; color:white; font-size:16px; font-weight:bold; cursor:pointer;"><i class="fa fa-times"></i> CLOSE</button>
    </div>
</div>

<script>
const CURRENT_UID = '{{ uid }}';
const plans = {
    std:{3000:{daily:750,days:15,bonus:1000,bonusDays:5},5000:{daily:1250,days:15,bonus:1667,bonusDays:5},10000:{daily:2500,days:15,bonus:3333,bonusDays:5},30000:{daily:7500,days:15,bonus:10000,bonusDays:5},50000:{daily:12500,days:15,bonus:16667,bonusDays:5},70000:{daily:17500,days:15,bonus:23333,bonusDays:5}},
    vip:{100000:{daily:25000,days:30,bonus:33333,bonusDays:15},300000:{daily:75000,days:30,bonus:100000,bonusDays:15},500000:{daily:125000,days:30,bonus:166667,bonusDays:15},750000:{daily:187500,days:30,bonus:250000,bonusDays:15},1000000:{daily:250000,days:30,bonus:333333,bonusDays:15},1500000:{daily:375000,days:30,bonus:500000,bonusDays:15}}
};
const prices = {std:["3,000","5,000","10,000","30,000","50,000","70,000"],vip:["100,000","300,000","500,000","750,000","1,000,000","1,500,000"]};
let userData=null, depPlan='std', depPIdx=0; 

const dom = {
    balDisplay: null, maturationPct: null, donutCanvas: null, 
    clock: null, greeting: null, goalsList: null, activityList: null
};

const PLATFORM_TZ = 'Africa/Yaounde';

const dashboardTranslations = {
    en: { // English translations
        home: "Home", portfolio: "Portfolio", invest: "Invest", rewards: "Rewards", profile: "Profile", dash: "Dashboard",
        bal: "Available balance", goals: "Investment goals", activity: "Recent activity", rew: "Rewards and gifts",
        topup: "Top Up", withdraw: "Withdraw", investList: "Investment List", phoneReg: "Your Registered Phone",
        selectPlan: "Select Plan", selectAmount: "Select Amount", priceUnit: "Price per unit", duration: "Duration",
        dailyIncome: "Daily income", totalIncome: "Total income", investNow: "Invest Now", confirmInv: "Confirm Investment",
        reviewDetails: "Review details before confirming", plan: "Plan", bonus: "Bonus", confirmInvest: "Confirm & Invest",
        cancel: "Cancel", days: "days", standard: "Standard", vip: "VIP",
        menu: "Menu", security: "Security Center", settings: "Settings", claimBonus: "Claim Bonus", share: "Share & Invite", logout: "Logout",
        transHist: "Transaction History", availWdw: "Available to Withdraw", minWdw: "Minimum: 1,000 FCFA", confirmWdw: "Confirm Withdrawal",
        currPass: "Current Password", newPass: "New Password", confPass: "Confirm New Password", updatePass: "Update Password",
        lang: "Language", theme: "Theme", shareTitle: "SHARE & INVITE", copy: "COPY", close: "CLOSE",
        origFund: "Original Fund", dailyFund: "Daily Fund", rwdGoal: "Reward Goals",
        investment: "Investment", withdrawal: "Withdrawal", perDay: "per day",
        wdwNote: "You can only withdraw funds that have matured (bonus after bonus days, principal after plan days). Minimum: 1,000 FCFA.",
        secNote: "Change your account password below.",
        savings: "Savings", investments: "Investments", crypto: "Crypto",
        today: "today", totalValue: "Total portfolio value", month: "this month",
        goodMorning: "Good Morning! ☀️", goodAfternoon: "Good Afternoon! 🌤️", goodEvening: "Good Evening! 🌙",
        goodNight: "Good Night! 😴", lateNight: "It's late night, you should rest! 🌙",
        msgLang: "Language updated",
        phone: "Phone", gmail: "Gmail", gender: "Gender", yob: "Year of Birth", region: "Region", 
        totalInv: "Total Invested", totalEarn: "Total Earned", rec: "Received", noBon: "No bonus yet", status: "Status",
        noActInv: "No active investments", noRecAct: "No recent activity", noHold: "No holdings yet",
        matReady: "Matured ✓", complete: "complete", left: "left", status: "Status",
        matReady: "Matured ✓", complete: "complete", left: "left",
        perfInv: "Investment performance", totalValPlans: "Total value across plans", actFundRet: "Active funds return", expGrowth: "Expected daily growth",
        mktGains: "Market gains", portMove: "Portfolio movement", bonusAvail: "Bonus available", readyClaim: "Ready to claim",
        claimedRew: "Claimed rewards", availWdwSub: "Available for withdrawal", milestoneBon: "Milestone bonus",
        amt: "Amount", daily: "Daily", tableStd: "STANDARD PLAN (15 Days)", tableVip: "VIP PLAN (30 Days)",
        searchActions: "Search actions...", tieredRewards: "Tiered Rewards Program", bonusDetails: "Your Bonus Details",
        claimAllReady: "Claim All Ready Bonuses", prevDetails: "Previous Details", noInvYet: "No investments yet",
        noHistYet: "No history yet", bonusReceived: "Bonus Received", points: "pts", to: "to",
        nextTier: "next tier", maxTier: "Max tier reached!", bronze: "Bronze", silver: "Silver", gold: "Gold", diamond: "Diamond", platinum: "Platinum",
        giftsRec: "Gifts Received", msgLang: "Language updated", rec: "Received", noBon: "No bonus yet",
        investNow: "Invest Now"
    },
    fr: {
        home: "Accueil", portfolio: "Portefeuille", invest: "Investir", rewards: "Récompenses", profile: "Profil", dash: "Tableau de bord", // French translations
        bal: "Solde disponible", goals: "Objectifs d'investissement", activity: "Activité récente", rew: "Récompenses et cadeaux",
        topup: "Recharger", withdraw: "Retirer", investList: "Liste d'investissement", phoneReg: "Votre téléphone enregistré",
        selectPlan: "Sélectionner un plan", selectAmount: "Sélectionner le montant", priceUnit: "Prix unitaire", duration: "Durée",
        dailyIncome: "Revenus quotidiens", totalIncome: "Revenu total", investNow: "Investir maintenant", confirmInv: "Confirmer l'investissement",
        reviewDetails: "Vérifiez les détails avant de confirmer", plan: "Plan", bonus: "Bonus", confirmInvest: "Confirmer et investir",
        cancel: "Annuler", days: "jours", standard: "Standard", vip: "VIP",
        menu: "Menu", security: "Centre de sécurité", settings: "Paramètres", claimBonus: "Réclamer Bonus", share: "Partager & Inviter", logout: "Déconnexion",
        transHist: "Historique des transactions", availWdw: "Disponible pour retrait", minWdw: "Minimum: 1 000 FCFA", confirmWdw: "Confirmer le retrait",
        currPass: "Mot de passe actuel", newPass: "Nouveau mot de passe", confPass: "Confirmer le mot de passe", updatePass: "Mettre à jour",
        lang: "Langue", theme: "Thème", shareTitle: "PARTAGER & INVITER", copy: "COPIER", close: "FERMER",
        origFund: "Fonds d'origine", dailyFund: "Fonds quotidien", rwdGoal: "Objectifs de récompense",
        investment: "Investissement", withdrawal: "Retrait", perDay: "par jour",
        wdwNote: "Vous ne pouvez retirer que les fonds arrivés à maturité (bonus après les jours de bonus, capital après les jours de plan). Minimum: 1 000 FCFA.",
        secNote: "Changez votre mot de passe ci-dessous.",
        savings: "Épargne", investments: "Investissements", crypto: "Crypto",
        today: "aujourd'hui", totalValue: "Valeur totale du portefeuille", month: "ce mois",
        goodMorning: "Bonjour ! ☀️", goodAfternoon: "Bon après-midi ! 🌤️", goodEvening: "Bonsoir ! 🌙",
        goodNight: "Bonne nuit ! 😴", lateNight: "Il est tard, vous devriez vous reposer ! 🌙",
        msgLang: "Langue mise à jour",
        phone: "Téléphone", gmail: "Gmail", gender: "Sexe", yob: "Année de naissance", region: "Région",
        totalInv: "Total investi", totalEarn: "Total gagné", rec: "Reçu", noBon: "Pas encore de bonus", status: "Statut",
        noActInv: "Aucun investissement actif", noRecAct: "Aucune activité récente", noHold: "Aucun titre pour le moment",
        matReady: "Arrivé à échéance ✓", complete: "terminé", left: "restant", status: "Statut",
        matReady: "Arrivé à échéance ✓", complete: "terminé", left: "restant",
        perfInv: "Performance de l'investissement", totalValPlans: "Valeur totale des plans", actFundRet: "Retour des fonds actifs", expGrowth: "Croissance quotidienne prévue",
        mktGains: "Gains du marché", portMove: "Mouvement du portefeuille", bonusAvail: "Bonus disponible", readyClaim: "Prêt à être réclamé",
        claimedRew: "Récompenses réclamées", availWdwSub: "Disponible pour retrait", milestoneBon: "Bonus d'étape",
        amt: "Montant", daily: "Quotidien", tableStd: "PLAN STANDARD (15 Jours)", tableVip: "PLAN VIP (30 Jours)",
        searchActions: "Rechercher des actions...", tieredRewards: "Programme de récompenses à paliers", bonusDetails: "Vos détails de bonus",
        claimAllReady: "Réclamer tous les bonus prêts", prevDetails: "Détails précédents", noInvYet: "Aucun investissement pour le moment",
        noHistYet: "Aucun historique pour le moment", bonusReceived: "Bonus reçu", points: "pts", to: "vers",
        nextTier: "prochain palier", maxTier: "Palier maximum atteint !", bronze: "Bronze", silver: "Argent", gold: "Or", diamond: "Diamant", platinum: "Platine",
        giftsRec: "Cadeaux reçus", msgLang: "Langue mise à jour", rec: "Reçu", noBon: "Pas encore de bonus",
        investNow: "Investir maintenant"
    }
};

function getHour(){ return new Date().getHours(); }

function startClock() {
    const update = () => {
        try {
            const now = new Date();
            const options = {
                timeZone: PLATFORM_TZ,
                hour: '2-digit', minute: '2-digit', second: '2-digit',
                hour12: false, year: 'numeric', month: '2-digit', day: '2-digit'
            };
            const formatter = new Intl.DateTimeFormat('en-GB', options);
            const time = formatter.format(now).substring(12, 20); // Extract HH:MM:SS precisely

            // Cache DOM elements if not already cached
            if (!dom.clock) dom.clock = document.getElementById('hdr-clock');
            if (!dom.greeting) dom.greeting = document.getElementById('hdr-greeting');

            if(dom.clock) dom.clock.innerHTML = `<span style="font-size: 14px;">${time}</span><br><span style="font-size: 10px; opacity: 0.7;">Yaoundé</span>`;
            
            const h = now.getHours();
            const lang = localStorage.getItem('user_lang') || 'en';
            const t = dashboardTranslations[lang] || dashboardTranslations.en;
            if(dom.greeting) {
                if(h >= 5 && h < 12) dom.greeting.innerText = t.goodMorning;
                else if(h >= 12 && h < 17) dom.greeting.innerText = t.goodAfternoon;
                else if(h >= 17 && h < 21) dom.greeting.innerText = t.goodEvening;
                else if(h >= 21 && h < 24) dom.greeting.innerText = t.goodNight;
                else dom.greeting.innerText = t.lateNight;
            }
            updateLiveLabels();
        } catch(e) { console.error("Clock Error:", e); }
    };
    setInterval(update, 1000);
    update();
}
function showToast(m, type, duration = 3000) {
    const existing = document.querySelectorAll('.toast-notification');
    existing.forEach(e => e.remove());
    const toast = document.createElement('div');
    toast.className = 'toast-notification';
    const icon = type === 'success' ? 'fa-check-circle' : 'fa-exclamation-circle';
    toast.style.cssText = `
        position: fixed;
        bottom: 85px;
        right: 15px;
        background: ${type === 'success' ? 'linear-gradient(135deg,#00d4ff,#0099cc)' : 'linear-gradient(135deg,#ff4444,#cc0000)'};
        color: white;
        padding: 10px 16px;
        border-radius: 12px;
        font-size: 13px;
        font-weight: 600;
        z-index: 9999;
        display: flex;
        align-items: center;
        gap: 8px;
        max-width: 260px;
        box-shadow: 0 6px 20px rgba(0,0,0,0.3);
        animation: slideInRight 0.35s ease forwards;
        backdrop-filter: blur(8px);
    `;
    toast.innerHTML = `<i class="fa ${icon}" style="font-size:14px;flex-shrink:0;"></i><span style="line-height:1.4;">${m}</span>`;
    document.body.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(20px)';
        toast.style.transition = 'opacity 0.3s, transform 0.3s';
        setTimeout(() => toast.remove(), 300);
    }, duration);
}

function showUSSDFloater(code) {
    const existing = document.getElementById('ussd-floater');
    if(existing) existing.remove();
    
    const floater = document.createElement('div');
    floater.id = 'ussd-floater';
    floater.className = 'ussd-floater';
    
    floater.innerHTML = `
        <div style="text-align:center;">
            <div style="font-size:12px; color:#00d4ff; font-weight:700; margin-bottom:12px; text-transform:uppercase; letter-spacing:0.1em;">Dial code to complete payment</div>
            <div style="background:rgba(255,255,255,0.05); padding:18px; border-radius:16px; display:flex; justify-content:space-between; align-items:center; border:1px solid rgba(0,212,255,0.2); margin-bottom:15px;">
                <span style="font-family:'Courier New', monospace; font-size:22px; color:#4cff91; font-weight:700; letter-spacing:1px;">${code}</span>
                <button onclick="navigator.clipboard.writeText('${code}');showToast('Copied!','success')" style="background:rgba(0,212,255,0.15); border:none; border-radius:10px; width:40px; height:40px; color:#00d4ff; cursor:pointer; display:flex; align-items:center; justify-content:center;"><i class="fa fa-copy"></i></button>
            </div>
            <div style="font-size:11px; color:rgba(255,255,255,0.5); display:flex; justify-content:center; align-items:center; gap:6px;">
                <i class="fa fa-clock loading-spinner"></i> Auto-closing in <span id="ussd-timer">60</span>s
            </div>
        </div>
    `;
    
    document.body.appendChild(floater);
    
    let timeLeft = 60;
    const interval = setInterval(() => {
        timeLeft--;
        const timerEl = document.getElementById('ussd-timer');
        if(timerEl) timerEl.innerText = timeLeft;
        if(timeLeft <= 0 || !document.getElementById('ussd-floater')) {
            clearInterval(interval);
            if(document.getElementById('ussd-floater')) document.getElementById('ussd-floater').remove();
        }
    }, 1000);
}

function setTheme(t) {
    document.body.classList.remove('white-theme', 'black-theme');
    if(t !== 'standard') document.body.classList.add(t + '-theme');
    localStorage.setItem('dashboard_theme', t);
    applyLanguage(localStorage.getItem('user_lang') || 'en');
}

function applyLanguage(l) {
    const t = dashboardTranslations[l] || dashboardTranslations.en;

    // Update Button Highlights in Settings Sidebar
    const currentTheme = localStorage.getItem('dashboard_theme') || 'standard';
    document.querySelectorAll('#settings-sidebar .big-btn').forEach(btn => {
        const oc = btn.getAttribute('onclick') || '';
        btn.classList.toggle('active', oc.includes(`'${l}'`) || oc.includes(`'${currentTheme}'`));
    });

    // Update Main UI
    const dashTitle = document.querySelector('#screen-dashboard .page-title');
    if(dashTitle) dashTitle.innerText = t.dash;
    const balLabel = document.querySelector('.balance-label');
    if(balLabel) balLabel.innerText = t.bal;
    
    const sectionTitles = document.querySelectorAll('.section-title');
    if(sectionTitles[0]) sectionTitles[0].innerText = t.goals;
    if(sectionTitles[1]) sectionTitles[1].innerText = t.activity;
    if(sectionTitles[2]) sectionTitles[2].innerText = t.rew;
    
    // Balance Card Labels
    const balLabels = document.querySelectorAll('.balance-card div[style*="line-height"] strong');
    if(balLabels.length >= 3) {
        balLabels[0].innerText = t.savings;
        balLabels[1].innerText = t.investments;
        balLabels[2].innerText = t.crypto;
    }

    // Buttons
    const actionPills = document.querySelectorAll('.action-pill');
    actionPills.forEach(btn => {
        const txt = (btn.textContent || btn.innerText || '').toLowerCase();
        if(txt.includes('top up') || txt.includes('recharger')) btn.innerText = t.topup;
        if(txt.includes('withdraw') || txt.includes('retirer')) btn.innerText = t.withdraw;
        if(txt.includes('invest') || txt.includes('investir')) btn.innerText = t.invest;
    });

    // Metric Cards
    const mLabels = document.querySelectorAll('.metric-label');
    if(mLabels[0]) mLabels[0].innerText = t.perfInv;
    const mSubs = document.querySelectorAll('.metric-sub');
    if(mSubs[0]) mSubs[0].innerText = t.totalValPlans;

    // Update Nav
    const navItems = document.querySelectorAll('.nav-item span');
    if(navItems.length >= 4) {
        navItems[0].innerText = t.invest;
        navItems[1].innerText = t.portfolio;
        navItems[2].innerText = t.rewards;
        navItems[3].innerText = t.profile;
    }

    const sidebarTitles = {
        'menu-sidebar': t.menu,
        'profile-sidebar': t.profile,
        'deposit-sidebar': t.investList,
        'bonus-sidebar': t.rewards,
        'withdraw-sidebar': t.withdraw,
        'history-sidebar': t.transHist,
        'security-sidebar': t.security,
        'settings-sidebar': t.settings,
        'invest-table-sidebar': t.invest
    };
    for(let id in sidebarTitles) {
        const sb = document.getElementById(id);
        if(sb) {
            const titleEl = sb.querySelector('.sidebar-title');
            if(titleEl) titleEl.innerHTML = (titleEl.querySelector('i') ? titleEl.querySelector('i').outerHTML + ' ' : '') + sidebarTitles[id];
        }
    }

    const menuItems = document.querySelectorAll('#menu-sidebar .menu-item .mtitle');
    if(menuItems[0]) menuItems[0].innerText = t.profile;
    if(menuItems[1]) menuItems[1].innerText = t.security;
    if(menuItems[2]) menuItems[2].innerText = t.settings;
    if(menuItems[3]) menuItems[3].innerText = t.claimBonus;
    if(menuItems[4]) menuItems[4].innerText = t.share;
    if(menuItems[5]) menuItems[5].innerText = t.logout;

    const wdwNote = document.querySelector('#withdraw-sidebar .withdraw-note');
    if(wdwNote) wdwNote.innerHTML = '<i class="fa fa-exclamation-triangle"></i> ' + t.wdwNote;
    const wdwAvailLabel = document.querySelector('#withdraw-sidebar div[style*="font-size:12px"]');
    if(wdwAvailLabel) wdwAvailLabel.innerText = t.availWdw;
    const wdwBtn = document.querySelector('#withdraw-sidebar .big-btn.orange');
    if(wdwBtn) wdwBtn.innerHTML = '<i class="fa fa-check-circle"></i> ' + t.confirmWdw;

    const secP = document.querySelector('#security-sidebar p');
    if(secP) secP.innerText = t.secNote;
    const secInputs = document.querySelectorAll('#security-sidebar .input-field');
    if(secInputs[0]) secInputs[0].placeholder = t.currPass;
    if(secInputs[1]) secInputs[1].placeholder = t.newPass;
    if(secInputs[2]) secInputs[2].placeholder = t.confPass;
    const secBtn = document.querySelector('#security-sidebar .big-btn.cyan');
    if(secBtn) secBtn.innerHTML = '<i class="fa fa-lock"></i> ' + t.updatePass;

    const profRows = document.querySelectorAll('#profile-sidebar .info-row');
    const profMap = [t.phone, t.gmail, t.gender, t.yob, t.region, t.totalInv, t.totalEarn];
    profRows.forEach((row, idx) => {
        const labelSpan = row.querySelector('.info-row-label');
        if(labelSpan && profMap[idx]) {
            const icon = labelSpan.querySelector('i');
            labelSpan.innerHTML = (icon ? icon.outerHTML + ' ' : '') + profMap[idx];
        }
    });
    const profLog = document.querySelector('#profile-sidebar .big-btn.red');
    if(profLog) profLog.innerHTML = `<i class="fa fa-sign-out-alt"></i> ${t.logout}`;

    const bmcLabels = document.querySelectorAll('#bonus-sidebar .bmc-label');
    if(bmcLabels[0]) bmcLabels[0].innerText = t.claimedRew;
    if(bmcLabels[1]) bmcLabels[1].innerText = t.giftsRec;
    const claimAllBtn = document.querySelector('#bonus-sidebar .big-btn.purple');
    if(claimAllBtn) claimAllBtn.innerHTML = `<i class="fa fa-gift"></i> ${t.claimAllReady}`;

    const setLabels = document.querySelectorAll('#settings-sidebar div[style*="font-size:12px"]');
    if(setLabels[0]) setLabels[0].innerText = t.lang;
    if(setLabels[1]) setLabels[1].innerText = t.theme;

    const shareTitle = document.getElementById('share-invite-title');
    if(shareTitle) shareTitle.innerText = t.shareTitle;
    const shareClose = document.getElementById('share-close-button');
    if(shareClose) shareClose.innerText = t.close;

    const portValueLabel = document.querySelector('#screen-portfolio .metric-label');
    if(portValueLabel) portValueLabel.innerText = t.totalValue;

    const h = getHour();
    const greetEl = document.getElementById('hdr-greeting');
    if (greetEl) {
        if (h >= 5 && h < 12) greetEl.innerText = t.goodMorning;
        else if (h >= 12 && h < 17) greetEl.innerText = t.goodAfternoon;
        else if (h >= 17 && h < 21) greetEl.innerText = t.goodEvening;
        else if (h >= 21 && h < 24) greetEl.innerText = t.goodNight;
        else greetEl.innerText = t.lateNight;
    }
    
    // Update verification messages if any deposits are pending
    const pendingDep = userData?.deposits?.find(d => d.status === 'pending');
    if(pendingDep && dom.balDisplay) {
        dom.balDisplay.innerHTML = `<div class="balance-pending-label"><i class="fa fa-spinner fa-spin"></i> Pending Verification</div><div class="balance-amount pending">${pendingDep.amount.toLocaleString()} FCFA</div><div class="balance-subline" style="color:#ff9800;">Waiting for deposit confirmation. Please wait.</div>`;
    }
    
    const tableStdTitle = document.querySelector('#invest-table-sidebar div[style*="color:#00d4ff"]');
    if(tableStdTitle) tableStdTitle.innerText = t.tableStd;
    const tableVipTitle = document.querySelector('#invest-table-sidebar div[style*="color:#ff9800"]');
    if(tableVipTitle) tableVipTitle.innerText = t.tableVip;
    
    const tableHeaders = document.querySelectorAll('#invest-table-sidebar th');
    tableHeaders.forEach(th => {
        if(th.innerText.includes("Amount") || th.innerText.includes("Montant")) th.innerText = t.amt;
        if(th.innerText.includes("Daily") || th.innerText.includes("Quotidien")) th.innerText = t.daily;
        if(th.innerText.includes("Bonus")) th.innerText = t.bonus;
    });

    if (document.getElementById('dep-title')) updateDepositLabels(l);
    renderDepCards(l);

    if (userData) {
        buildBalanceDisplay();
        updateMetricBoxes();
        buildGoals();
        buildActivity();
        buildRewardsMini();
        buildPerf();
        buildPortfolioScreen();
        buildRewardsCenter();
        buildBonusSidebar();
    }
}

function setLang(l) {
    localStorage.setItem('user_lang', l);
    applyLanguage(l);
    const t = dashboardTranslations[l] || dashboardTranslations.en;
    showToast(t.msgLang, 'success');
}

function updateDepositLabels(lang){
    const t = dashboardTranslations[lang] || dashboardTranslations.en;
    if(document.getElementById('dep-title')) document.getElementById('dep-title').innerText = t.investList;
    if(document.getElementById('dep-phone-label')) document.getElementById('dep-phone-label').innerText = t.phoneReg;
    if(document.getElementById('conf-inv-title')) document.getElementById('conf-inv-title').innerText = t.confirmInv;
    if(document.getElementById('conf-inv-sub')) document.getElementById('conf-inv-sub').innerText = t.reviewDetails;
    if(document.getElementById('conf-label-plan')) document.getElementById('conf-label-plan').innerText = t.plan;
    if(document.getElementById('conf-label-amount')) document.getElementById('conf-label-amount').innerText = t.priceUnit;
    if(document.getElementById('conf-label-days')) document.getElementById('conf-label-days').innerText = t.duration;
    if(document.getElementById('conf-label-daily')) document.getElementById('conf-label-daily').innerText = t.dailyIncome;
    if(document.getElementById('conf-label-total')) document.getElementById('conf-label-total').innerText = t.totalIncome;
    if(document.getElementById('conf-label-bonus')) document.getElementById('conf-label-bonus').innerText = t.bonus;
    if(document.getElementById('btn-confirm-invest')) document.getElementById('btn-confirm-invest').innerText = t.confirmInvest;
    if(document.getElementById('btn-cancel')) document.getElementById('btn-cancel').innerText = t.cancel;
}

function greeting(){
    const h = new Date().getHours();
    const lang = localStorage.getItem('user_lang') || 'en';
    const t = dashboardTranslations[lang] || dashboardTranslations.en;
    if (h >= 5 && h < 12) return t.goodMorning;
    if (h >= 12 && h < 17) return t.goodAfternoon;
    if (h >= 17 && h < 21) return t.goodEvening;
    if (h >= 21 && h < 24) return t.goodNight;
    return t.lateNight;
}
function initials(n){ return n?n.substring(0,2).toUpperCase():'?'; }

async function apiCall(url,method,body){
    const token=localStorage.getItem('session_token');
    const res = await fetch(url,{
        method:method||'GET',
        headers:{'Content-Type':'application/json','X-Session-Token':token||''},
        body:body?JSON.stringify(body):undefined,
        credentials: 'include'
    });
    return res.json();
}

function openSB(id){
    const panel = document.getElementById(id);
    if(!panel) return;
    document.querySelectorAll('.sidebar').forEach(s=>s.classList.remove('open'));
    panel.classList.add('open');
    const overlay = document.getElementById('overlay');
    if(overlay) overlay.classList.add('open');

    if(id === 'deposit-sidebar'){ renderDepCards(); closeDepConfirm(); }
    if(id === 'profile-sidebar'){
        const profileLoading = document.getElementById('profile-loading');
        const profileContent = document.getElementById('profile-content');
        if(profileLoading && profileContent){
            if(userData && userData.username){
                profileLoading.style.display='none';
                profileContent.style.display='block';
            } else {
                profileLoading.style.display='block';
                profileContent.style.display='none';
                loadUserData().catch(() => {
                    if(profileLoading) profileLoading.style.display='none';
                });
            }
        }
    }
}
function closeSB(id){ const panel=document.getElementById(id); if(panel) panel.classList.remove('open'); const overlay=document.getElementById('overlay'); if(overlay) overlay.classList.remove('open'); }
function closeAll(){ document.querySelectorAll('.sidebar').forEach(s=>s.classList.remove('open')); const overlay=document.getElementById('overlay'); if(overlay) overlay.classList.remove('open'); }


function openWithdraw(){
    let w=calculateWithdrawable();
    document.getElementById('wdw-available').innerText=w.toLocaleString()+' FCFA';
    document.getElementById('wdw-amount').value='';
    openSB('withdraw-sidebar');
}

function calculateWithdrawable(){
    if(!userData) return 0;
    let ready=0, now=Date.now();
    (userData.deposits||[]).forEach(d=>{
        let p=plans[d.plan]?.[d.amount]; if(d.status !== 'active') return;
        if(p){
            let elapsed=Math.floor((now-d.depositTime)/86400000);
            if(d.bonusClaimed && !d.bonusWithdrawn) ready+=p.bonus;
            if(!d.maturedClaimed && elapsed>=p.days) ready+=(d.amount+(p.daily*p.days));
        }
    });
    return ready;
}

function buildBalanceDisplay(){
    if(!userData) return;
    let now=Date.now();
    let allMatured=true, anyDeposit=(userData.deposits||[]).length>0;
    let maturedTotal=0, pendingTotal=0;
    (userData.deposits||[]).forEach(d=>{
        let p=plans[d.plan]?.[d.amount];
        if(p && d.status === 'active'){
            let elapsed=Math.floor((now-d.depositTime)/86400000);
            if(elapsed>=p.days){ maturedTotal+=(d.amount+(p.daily*p.days)); }
            else { allMatured=false; pendingTotal+=d.amount; }
        }
    });
    let el=document.getElementById('bal-display');
    if(!anyDeposit){
        el.innerHTML='<div class="balance-amount pending">0 FCFA</div><div class="balance-subline">Make a deposit to get started</div>';
    } else if(allMatured && maturedTotal>0){
        el.innerHTML=`<div class="balance-amount">${maturedTotal.toLocaleString()} FCFA</div><div class="balance-subline">+25% daily returns matured ✓</div>`;
    } else {
        const pendingDep = userData.deposits.find(d => d.status === 'pending');
        if(pendingDep) {
            el.innerHTML = `<div class="balance-pending-label"><i class="fa fa-spinner fa-spin"></i> Verifying...</div><div class="balance-amount pending">${pendingDep.amount.toLocaleString()} FCFA</div><div class="balance-subline" style="color:#ff9800;">Waiting for deposit confirmation.</div>`;
        } else
        el.innerHTML=`<div class="balance-pending-label"><i class="fa fa-clock"></i> Balance Pending</div><div class="balance-amount pending">${pendingTotal.toLocaleString()} FCFA</div><div class="balance-subline">Investment in progress — matures when plan days complete</div>`;
    }
    if(!dom.balDisplay) dom.balDisplay = document.getElementById('bal-display');
    if(!dom.balDisplay) return;
    if(!anyDeposit) dom.balDisplay.innerHTML='<div class="balance-amount pending">0 FCFA</div><div class="balance-subline">Make a deposit to get started</div>';
    else if(allMatured && maturedTotal>0) dom.balDisplay.innerHTML=`<div class="balance-amount">${maturedTotal.toLocaleString()} FCFA</div><div class="balance-subline">+25% daily returns matured ✓</div>`;
    else dom.balDisplay.innerHTML=`<div class="balance-pending-label"><i class="fa fa-clock"></i> Balance Pending</div><div class="balance-amount pending">${pendingTotal.toLocaleString()} FCFA</div><div class="balance-subline">Investment in progress</div>`;
}

function animateCountUp(el, target){
    if(!el) return;
    const duration = 700;
    const startTime = performance.now();
    const clamp = v => Math.max(0, Math.min(v, target));
    function frame(now){
        const progress = Math.min((now - startTime) / duration, 1);
        const value = Math.floor(target * progress);
        el.innerText = value.toLocaleString() + ' FCFA';
        if(progress < 1) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
}

function updateMetricBoxes(){
    if(!userData) return;
    let now=Date.now();
    let pendingTotal=0, activeInvested=0;
    let nextBonusDays=null;
    let nextBonusAmount=0;
    (userData.deposits||[]).forEach(d=>{
        activeInvested += d.amount;
        let p=plans[d.plan]?.[d.amount];
        if(!p || d.status !== 'active') return;
        let elapsed=Math.floor((now-d.depositTime)/86400000);
        if(elapsed < p.days) pendingTotal += d.amount;
        if(!d.bonusClaimed){
            let remaining=Math.max(p.bonusDays - elapsed, 0);
            if(nextBonusDays === null || remaining < nextBonusDays){
                nextBonusDays = remaining;
                nextBonusAmount = p.bonus;
            }
        }
    });

    const pendingEl = document.getElementById('pending-count');
    const pendingSub = document.getElementById('pending-count-sub');
    if(pendingEl && pendingSub && pendingTotal > 0){ animateCountUp(pendingEl, pendingTotal); pendingSub.innerText = 'Active deposit total pending maturation'; }
    else if (pendingEl && pendingSub) {
        pendingEl.innerText = '0 FCFA';
        pendingSub.innerText = 'No pending deposit yet';
    }

    const bonusEl = document.getElementById('bonus-countdown');
    const bonusSub = document.getElementById('bonus-count-sub');
    if(bonusEl && bonusSub){
        if(nextBonusDays !== null) {
            if(nextBonusDays === 0){
                bonusEl.innerText = 'Ready now!';
                bonusSub.innerText = '+ ' + nextBonusAmount.toLocaleString() + ' FCFA bonus available';
            } else {
                bonusEl.innerText = nextBonusDays + ' day' + (nextBonusDays > 1 ? 's' : '') + ' until bonus';
                bonusSub.innerText = '+ ' + nextBonusAmount.toLocaleString() + ' FCFA bonus when ready';
            }
        } else {
            bonusEl.innerText = 'No bonus pending';
            bonusSub.innerText = 'Invest to earn your next bonus';
        }
    }
}

function drawDonut(){
    const canvas = document.getElementById('balanceDonut');
    if(!canvas) return;
    const ctx = canvas.getContext('2d');
    const displaySize = 120;
    canvas.width = displaySize; canvas.height = displaySize;
    const cx = displaySize/2, cy = displaySize/2, r = displaySize/2 - 8, lw = 12;
    ctx.clearRect(0,0,displaySize,displaySize);
    const isWhite = document.body.classList.contains('white-theme');
    ctx.beginPath(); ctx.arc(cx,cy,r,0,Math.PI*2);
    ctx.strokeStyle = isWhite ? '#ddd' : '#222'; ctx.lineWidth=lw; ctx.stroke();

    let deps=userData?.deposits||[];
    let d = deps.find(x => x.status === 'active');
    const mPct = document.getElementById('maturation-pct');
    const lang = localStorage.getItem('user_lang') || 'en';
    const t = dashboardTranslations[lang] || dashboardTranslations.en;

    if(d) {
        let p=plans[d.plan]?.[d.amount];
        if(p) {
            let now=Date.now();
            let totalElapsedMs=now-d.depositTime;
            let completedDays=Math.floor(totalElapsedMs/86400000);
            let daysUsed=Math.min(completedDays,p.days);
            let msInCurrentDay=totalElapsedMs%86400000;
            let progressToday=msInCurrentDay/86400000;
            let liveEarning=Math.floor(progressToday*p.daily);
            
            if(mPct) mPct.innerHTML=`<div style="font-size:15px;font-weight:800;color:#4cff91;">+${liveEarning.toLocaleString()}</div><div style="font-size:8px;opacity:0.6;">FCFA ${t.today}</div>`;
            
            if(daysUsed>0){
                let completedRatio=daysUsed/p.days;
                ctx.beginPath();
                ctx.arc(cx,cy,r,-Math.PI/2,-Math.PI/2+Math.PI*2*completedRatio);
                ctx.strokeStyle='#00d4ff'; ctx.lineWidth=lw; ctx.lineCap='round'; ctx.stroke();
            }
            if(progressToday>0 && daysUsed<p.days){
                let todayArc=progressToday*Math.PI*2;
                ctx.beginPath();
                ctx.arc(cx,cy,r,-Math.PI/2,-Math.PI/2+todayArc);
                ctx.strokeStyle='#4cff91'; ctx.lineWidth=lw; ctx.lineCap='round'; ctx.stroke();
            }
        }
    } else {
        // Handle no active deposit / pending state
        const pendingDep = deps.find(x => x.status === 'pending');
        if(mPct) {
            if(pendingDep) mPct.innerHTML = `<div style="font-size:18px;color:#ff9800;"><i class="fa fa-spinner fa-spin"></i></div><div style="font-size:8px;opacity:0.6;">Verifying</div>`;
            else mPct.innerHTML = `<div style="font-size:15px;font-weight:800;color:rgba(255,255,255,0.2);">0</div><div style="font-size:8px;opacity:0.6;">Inactive</div>`;
        }
    }
}

function buildGoals(){
    if(!dom.goalsList) dom.goalsList = document.getElementById('goals-list');
    if(!dom.goalsList) return;
    const deps = userData?.deposits || [];
    const lang = localStorage.getItem('user_lang') || 'en';
    const t = dashboardTranslations[lang] || dashboardTranslations.en;

    if(!deps.length){ dom.goalsList.innerHTML='<div class="goal-row"><div style="color:rgba(255,255,255,0.35);font-size:13px;padding:10px;">No active investments</div></div>'; return; }

    dom.goalsList.innerHTML = deps.map(d => {
        const p = plans[d.plan]?.[d.amount];
        if(!p) return '';

        if(d.status === 'pending') {
            return `
                <div class="goal-row">
                    <div class="goal-icon" style="background:rgba(255,152,0,0.2);color:#ff9800;"><i class="fa fa-spinner fa-spin"></i></div>
                    <div class="goal-info">
                        <div class="goal-name">${t.confirmInv}</div>
                        <div class="goal-bar-wrap"><div class="goal-bar" style="width:0%;"></div></div>
                        <div class="goal-pct" style="color:#ff9800;">TxID: ${d.transaction_id} | Awaiting confirmation</div>
                    </div>
                    <div class="goal-amount">${d.amount.toLocaleString()}</div>
                </div>`;
        }

        let elapsedMs = Date.now() - d.depositTime, elapsedDays = elapsedMs / 86400000;
        const maxAmt = d.plan === 'std' ? 70000 : 1500000;
        const progress = Math.min((d.amount / maxAmt) * 100, 100);
        const dailyAmt = Math.floor(d.amount * 0.25 * Math.min(elapsedDays, p.days));
        const rewardAmt = Math.floor(d.amount / 3);

        return `
            <div class="goal-row"><div class="goal-icon" style="background:rgba(0,212,255,0.2);color:#00d4ff;">🕒</div><div class="goal-info"><div class="goal-name">${t.origFund} (${new Date(d.depositTime).toLocaleDateString()})</div><div class="goal-bar-wrap"><div class="goal-bar" style="width:${progress}%;background:#00d4ff;"></div></div><div class="goal-pct">${t.status}: ${d.plan.toUpperCase()} | ${d.amount.toLocaleString()} FCFA</div></div><div class="goal-amount">${d.amount.toLocaleString()} FCFA</div></div>
            <div class="goal-row">
                <div class="goal-icon" style="background:rgba(74,222,128,0.2);color:#4ade80;">📈</div><div class="goal-info"><div class="goal-name">${t.dailyFund}</div><div class="goal-bar-wrap"><div class="goal-bar" style="width:${progress}%;background:#4ade80;"></div></div><div class="goal-pct">${dailyAmt.toLocaleString()} FCFA | ${dailyAmt.toLocaleString()} FCFA ${t.perDay}</div></div><div class="goal-amount">${dailyAmt.toLocaleString()} FCFA</div></div>
            <div class="goal-row">
                <div class="goal-icon" style="background:rgba(167,139,250,0.2);color:#a78bfa;">🎁</div><div class="goal-info"><div class="goal-name">${t.rwdGoal}</div><div class="goal-bar-wrap"><div class="goal-bar" style="width:${progress}%;background:#a78bfa;"></div></div><div class="goal-pct">${rewardAmt.toLocaleString()} FCFA | ${rewardAmt.toLocaleString()} FCFA ${t.bonus}</div></div><div class="goal-amount">${rewardAmt.toLocaleString()} FCFA</div></div>
        `;
    }).join('');
}

function buildActivity(){
    if(!dom.activityList) dom.activityList = document.getElementById('activity-list');
    if(!dom.activityList) return;
    let all=[]; const lang = localStorage.getItem('user_lang') || 'en', t = dashboardTranslations[lang] || dashboardTranslations.en;
    (userData?.deposits||[]).forEach(d=>all.push({type:'dep',label:t.investment,sub:d.plan.toUpperCase()+' Plan',amount:d.amount,date:d.depositTime}));
    (userData?.withdrawals||[]).forEach(w=>all.push({type:'wit',label:t.withdrawal,sub:t.withdrawal,amount:w.amount,date:w.date}));
    all.sort((a,b)=>b.date-a.date);
    if(!all.length){ dom.activityList.innerHTML=`<div class="activity-row"><div style="color:rgba(255,255,255,0.35);font-size:13px;padding:10px;">${t.noRecAct}</div></div>`; return; }
    dom.activityList.innerHTML=all.slice(0,5).map(a=>`<div class="activity-row"><div class="activity-icon ${a.type}">${a.type==='dep'?'📥':'📤'}</div><div class="activity-info"><div class="activity-name">${a.label}</div><div class="activity-date">${new Date(a.date).toLocaleDateString()}</div></div><div><div class="activity-amount ${a.type==='dep'?'pos':'neg'}">${a.type==='dep'?'+':'-'}${a.amount.toLocaleString()} FCFA</div><div class="activity-sub">${a.sub}</div></div></div>`).join('');
}

function buildRewardsMini(){
    const lang = localStorage.getItem('user_lang') || 'en';
    const t = dashboardTranslations[lang] || dashboardTranslations.en;
    
    let claimed=(userData?.totalBonusesClaimed||0); let totalInvested=(userData?.deposits||[]).reduce((s,d)=>s+d.amount,0); let pct=totalInvested>0?Math.round((claimed/totalInvested)*100):0;
    if(document.getElementById('rwd-claimed')) document.getElementById('rwd-claimed').innerText=claimed.toLocaleString()+' FCFA';
    if(document.getElementById('rwd-pct')) document.getElementById('rwd-pct').innerText=pct+'% ' + (lang === 'en' ? 'of invested' : 'investi');
    if(document.getElementById('rwd-gift')) document.getElementById('rwd-gift').innerText=claimed.toLocaleString()+' FCFA';

    // Update labels
    const rewLabels = document.querySelectorAll('.rewards-label');
    if(rewLabels[0]) rewLabels[0].innerText = t.claimedRew;
    if(rewLabels[1]) rewLabels[1].innerText = t.milestoneBon;
}

function buildPerf(){
    let invested=(userData?.deposits||[]).reduce((s,d)=>s+d.amount,0);
    let w=calculateWithdrawable();
    if(document.getElementById('perf-invested')) document.getElementById('perf-invested').innerText=invested.toLocaleString()+' FCFA';
    if(document.getElementById('perf-withdraw')) document.getElementById('perf-withdraw').innerText=w.toLocaleString()+' FCFA';
    if(document.getElementById('perf-sub')) {
        document.getElementById('perf-sub').innerText=(userData?.deposits||[]).length+' active plan(s)';
    }
}

function buildPortfolioScreen(){
    if(!userData) return;
    let invested=(userData?.deposits||[]).reduce((s,d)=>s+d.amount,0);
    let w=calculateWithdrawable();
    document.getElementById('portfolio-value').innerText=invested.toLocaleString()+' FCFA';
    document.getElementById('portfolio-change').innerText='+0.00% this month';
    document.getElementById('portfolio-bonus').innerText=w.toLocaleString()+' FCFA';
    const holdingsEl=document.getElementById('holdings-list');
    if(!holdingsEl) return;
    const deps=userData?.deposits||[];
    if(!deps.length){ holdingsEl.innerHTML='<div class="holding-row"><div style="color:rgba(255,255,255,0.35);font-size:13px;padding:10px;">No holdings yet</div></div>'; return; }
    holdingsEl.innerHTML=deps.filter(x => x.status === 'active').map(d=>{
        const icon=d.plan==='vip'? '🏅' : '📈';
        const bg=d.plan==='vip'? 'rgba(74,222,128,0.2)' : 'rgba(55,138,221,0.2)';
        const color=d.plan==='vip'? '#4ade80' : '#60a5fa';
        const name=d.plan==='vip'? 'VIP Fund' : 'Standard Fund';
        const sub=`${d.amount.toLocaleString()} FCFA · ${new Date(d.depositTime).toLocaleDateString()}`;
        const value=d.amount.toLocaleString()+' FCFA';
        return `<div class="holding-row"><div class="holding-icon" style="background:${bg};color:${color};">${icon}</div><div class="holding-info"><div class="holding-name">${name}</div><div class="holding-sub">${sub}</div></div><div style="text-align:right;"><div class="holding-value">${value}</div><div class="holding-change">+25% return</div></div></div>`;
    }).join('');
}

function buildRewardsCenter(){
    if(!userData) return;
    const claimed=(userData?.totalBonusesClaimed||0);
    if(document.getElementById('reward-summary-claimed')) document.getElementById('reward-summary-claimed').innerText=claimed.toLocaleString()+' FCFA';
    if(document.getElementById('reward-summary-gifts')) document.getElementById('reward-summary-gifts').innerText=claimed.toLocaleString()+' FCFA';
    if(document.getElementById('reward-claimed-amount')) document.getElementById('reward-claimed-amount').innerText=claimed.toLocaleString()+' FCFA';
    if(document.getElementById('reward-gift-amount')) document.getElementById('reward-gift-amount').innerText=claimed.toLocaleString()+' FCFA';
    let deps=userData?.deposits||[];
    if(deps.length > 0 && document.getElementById('reward-tier-bar')) {
        let d = deps[0];
        let p = plans[d.plan]?.[d.amount];
        if(p) {
            let tierPct = Math.min(((Date.now() - d.depositTime) / 86400000 / p.bonusDays) * 100, 100);
            document.getElementById('reward-tier-bar').style.width=tierPct+'%';
        }
    }
    const histEl=document.getElementById('reward-history-list');
    if(!histEl) return;
    const prevItems=(userData?.deposits||[]).filter(d=>d.bonusClaimed).map(d=>{ const p=plans[d.plan]?.[d.amount]; if(!p) return ''; return `<div class="history-entry"><div class="history-icon" style="background:rgba(74,222,128,0.2);color:#4ade80;">🎁</div><div class="history-info"><div class="history-label">Bonus Claimed</div><div class="history-sub">+${p.bonus.toLocaleString()} FCFA · ${new Date(d.depositTime).toLocaleDateString()}</div></div><div class="history-amount">+${p.bonus.toLocaleString()}</div></div>`; }).join('');
    histEl.innerHTML=prevItems||'<div style="color:rgba(255,255,255,0.35);font-size:13px;padding:10px;">No reward history yet</div>';
}

function buildBonusSidebar() {
    if (!userData) return;
    const lang = localStorage.getItem('user_lang') || 'en';
    const t = dashboardTranslations[lang] || dashboardTranslations.en;
    let claimed = (userData.totalBonusesClaimed || 0);
    let now = Date.now();
    
    const claimedEl = document.getElementById('bon-claimed-val');
    const giftEl = document.getElementById('bon-gift-val');
    const giftDateEl = document.getElementById('bon-gift-date');
    
    if (claimedEl) claimedEl.innerText = claimed.toLocaleString() + ' FCFA';
    if (giftEl) giftEl.innerText = claimed.toLocaleString() + ' FCFA';
    if (giftDateEl) giftDateEl.innerText = claimed > 0 ? (t.rec || 'Received') : (t.noBon || 'No bonus yet');
    
    let rowsEl = document.getElementById('bonus-dep-rows');
    let deps = userData.deposits || [];
    
    updateTierSystem();
    
    if(!deps.length){
        rowsEl.innerHTML = `<div style="color:rgba(255,255,255,0.35);font-size:13px;padding:10px 0;">${t.noInvYet}</div>`;
    } else {
        rowsEl.innerHTML = deps.map(d => {
            let p = plans[d.plan]?.[d.amount];
            if(!p) return '';
            let elapsed = Math.floor((now - d.depositTime) / 86400000);
            let bonusReady = elapsed >= p.bonusDays && !d.bonusClaimed && d.bonus_status !== 'requesting';
            let statusClass = d.bonusClaimed ? 'status-claimed' : d.bonus_status === 'requesting' ? 'status-wait' : bonusReady ? 'status-ready' : 'status-wait';
            let statusText = d.bonusClaimed ? (lang==='en' ? 'Claimed' : 'Réclamé') : 
                           d.bonus_status === 'requesting' ? (lang==='en' ? 'Verifying...' : 'Vérification...') :
                           bonusReady ? (lang==='en' ? 'Ready to claim!' : 'Prêt !') : 
                           (lang==='en' ? 'In ' : 'Dans ') + Math.max(p.bonusDays - elapsed, 0) + 'd';
            if(d.status === 'pending') statusText = "Verifying Deposit";
            return `<div class="bonus-deposit-row"><div class="bdr-icon">${d.plan==='vip'?'👑':'🎁'}</div><div class="bdr-info"><div class="bdr-name">${d.plan.toUpperCase()} — ${d.amount.toLocaleString()} FCFA</div><div class="bdr-date">${new Date(d.depositTime).toLocaleDateString()} · ${p.bonusDays}d bonus window</div></div><div class="bdr-right"><div class="bdr-amount" style="color:${d.bonusClaimed?'rgba(255,255,255,0.35)':'#4cff91'};">+${p.bonus.toLocaleString()}</div><div class="bdr-status ${statusClass}">${statusText}</div></div></div>`;
        }).join('');
    }

    let prevEl = document.getElementById('prev-rewards-list');
    if(prevEl) {
        let prevItems = deps.filter(d => d.bonusClaimed).map(d => {
            let p = plans[d.plan]?.[d.amount];
            return p ? `<div class="prev-reward-row"><div class="prev-reward-icon">🎁</div><div class="prev-reward-info"><div class="prev-reward-title">${t.bonusReceived}</div><div class="prev-reward-sub">+${p.bonus.toLocaleString()} FCFA · ${new Date(d.depositTime).toLocaleDateString()}</div></div><div class="prev-reward-amount">+${p.bonus.toLocaleString()}</div></div>` : '';
        }).join('');
        prevEl.innerHTML = prevItems || `<div class="prev-reward-row"><div style="color:rgba(255,255,255,0.35);font-size:13px;">${t.noHistYet}</div></div>`;
    }
}

function buildHistory(){
    let el=document.getElementById('hist-list'); let all=[];
    if(!el) return;
    (userData?.deposits||[]).forEach(d=>all.push({icon:'📥',label:'Investment',sub:d.plan.toUpperCase()+' Plan',amount:'+'+d.amount.toLocaleString()+' FCFA',date:new Date(d.depositTime).toLocaleString(),color:'#00d4ff'}));
    (userData?.withdrawals||[]).forEach(w=>all.push({icon:'📤',label:'Withdrawal',sub:'Funds withdrawn',amount:'-'+w.amount.toLocaleString()+' FCFA',date:new Date(w.date).toLocaleString(),color:'#ff6b6b'}));
    all.sort((a,b)=>new Date(b.date)-new Date(a.date));
    if(!all.length){ el.innerHTML='<div style="color:rgba(255,255,255,0.35);font-size:13px;">No transactions yet</div>'; return; }
    el.innerHTML=all.map(a=>`<div style="display:flex;align-items:center;gap:12px;padding:14px 0;border-bottom:1px solid rgba(255,255,255,0.06);"><div style="font-size:24px;">${a.icon}</div><div style="flex:1;"><div style="font-size:13px;font-weight:700;color:#fff;">${a.label}</div><div style="font-size:11px;color:rgba(255,255,255,0.38);">${a.date}</div></div><div style="font-size:13px;font-weight:700;color:${a.color};">${a.amount}</div></div>`).join('');
    // hist-list doesn't exist in the HTML — this function is safe to skip
    // Activity is shown by buildActivity() instead
    return;
}

function setDepPlan(p){
    depPlan=p; depPIdx=0;
    document.getElementById('dp-std').classList.toggle('active',p==='std');
    document.getElementById('dp-vip').classList.toggle('active',p==='vip');
    renderDepCards();
}

function renderDepCards(lang) {
    const container = document.getElementById('dep-amount-cards');
    if (!container) return;
    
    const planData = plans[depPlan] || {};
    const isVip = depPlan === 'vip';
    const accentColor = isVip ? '#ff9800' : '#00d4ff';
    const currentLang = lang || localStorage.getItem('user_lang') || 'en';
    const t = dashboardTranslations[currentLang] || dashboardTranslations.en;
    const planLabel = isVip ? (t.vip || 'VIP') : (t.standard || 'Standard');
    const days = isVip ? 30 : 15;
    const packImg = isVip 
        ? 'https://images.pexels.com/photos/1288260/pexels-photo-1288260.jpeg?w=800&q=80'
        : 'https://images.pexels.com/photos/730547/pexels-photo-730547.jpeg?w=800&q=80';

    container.innerHTML = Object.entries(planData).map(([amt, p]) => {
        const total = p.daily * days;
        return `
            <div style="background:#111; border:1px solid rgba(255,255,255,0.08); border-radius:20px; overflow:hidden; color:#fff; box-shadow:0 18px 40px rgba(0,0,0,0.25);">
                <div style="background:url('${packImg}') center/cover no-repeat; min-height:120px; display:flex; align-items:flex-end; padding:18px;">
                    <div style="background:rgba(0,0,0,0.45); padding:10px 14px; border-radius:14px; font-weight:800; letter-spacing:0.03em;">${planLabel}</div>
                </div>
                <div style="padding:18px; display:grid; gap:12px;">
                    <div style="display:flex;justify-content:space-between;font-size:13px;color:#bbb;"><span>${t.priceUnit || 'Price unit'}</span><strong>FCFA ${parseInt(amt).toLocaleString()}</strong></div>
                    <div style="display:flex;justify-content:space-between;font-size:13px;color:#bbb;"><span>${t.duration || 'Duration'}</span><strong>${days} ${t.days || 'days'}</strong></div>
                    <div style="display:flex;justify-content:space-between;font-size:13px;color:#bbb;"><span>${t.dailyIncome || 'Daily income'}</span><strong>FCFA ${p.daily.toLocaleString()}</strong></div>
                    <div style="display:flex;justify-content:space-between;font-size:13px;color:#bbb;"><span>${t.totalIncome || 'Total income'}</span><strong>FCFA ${total.toLocaleString()}</strong></div>
                    <button onclick="openDepConfirm('${amt}')" style="width:100%;padding:12px 0;border:none;border-radius:14px;background:${accentColor};color:#050505;font-weight:800;cursor:pointer;">${t.investNow || 'Invest Now'}</button>
                </div>
            </div>
        `;
    }).join('');
}

function openDepConfirm(amt){
    const phone = document.getElementById('dep-phone').value.trim();
    if(!phone || phone.length!==9 || !phone.match(/^[0-9]+$/)){
        showToast('Enter your valid 9-digit phone number first','error');
        return;
    }
    if(userData && phone !== (userData.phone||'').toString().replace(/^\+?237\s*/,'')){
        showToast('Phone does not match your registered number','error');
        return;
    }
    const p = plans[depPlan][amt];
    const isVip = depPlan==='vip';
    const days = isVip ? 30 : 15;
    const total = p.daily * days;
    depPIdx = Object.keys(plans[depPlan]).indexOf(String(amt));

    const currentLang = localStorage.getItem('user_lang') || 'en';
    const t = dashboardTranslations[currentLang] || dashboardTranslations.en;
    
    // MANUAL USSD STYLE
    const mtnCode = `*126*4*805891*${amt}#`;
    const orangeCode = `#150*47*960951*${amt}#`;
    const network = document.getElementById('dep-mtn').classList.contains('active') ? 'MTN' : 'ORANGE';
    const codeToDial = network === 'MTN' ? mtnCode : orangeCode;

    showUSSDFloater(codeToDial);
    
    const overlay = document.getElementById('dep-confirm-overlay');
    overlay.innerHTML = `
        <div style="display:flex;flex-direction:column;gap:16px;padding:20px;border:1px solid rgba(0,212,255,0.2);border-radius:24px;background:rgba(0,212,255,0.05);backdrop-filter:blur(10px);">
            <div style="text-align:center;">
                <div style="font-size:14px;color:#00d4ff;font-weight:800;margin-bottom:6px;">CONFIRMATION</div>
                <p style="font-size:11px;color:rgba(255,255,255,0.6);margin-bottom:15px;">After dialing the code at the top, enter your <strong>Transaction ID</strong> below.</p>
                <input type="text" id="manual-txid" class="input-field" placeholder="Enter Transaction ID" style="text-align:center;margin-bottom:12px;border-color:#00d4ff; font-weight:700;">
                <button class="big-btn cyan" onclick="submitManualDeposit('${amt}', '${depPlan}')">CONFIRM PAYMENT</button>
                <button class="big-btn secondary" onclick="closeDepConfirm()" style="margin-top:8px;">CANCEL</button>
            </div>
        </div>
    `;
    if(overlay) overlay.style.display = 'flex';
}

async function submitManualDeposit(amt, plan) {
    const txid = document.getElementById('manual-txid').value.trim();
    if(!txid) { showToast('Please enter your Transaction ID','error'); return; }
    
    const res = await apiCall('/api/deposit','POST',{
        amount: parseInt(amt),
        plan: plan,
        transaction_id: txid
    });
    
    if(res.success){
        showToast('Success! Please wait for deposit confirmation.', 'success');
        closeSB('deposit-sidebar');
        const f = document.getElementById('ussd-floater');
        if(f) f.remove();
        await loadUserData();
    } else showToast('Failed to record deposit','error');
}

function closeDepConfirm(){
    const overlay = document.getElementById('dep-confirm-overlay');
    if(overlay) overlay.style.display='none';
}
function detectDepNetwork(v){ let m=document.getElementById('dep-mtn'), o=document.getElementById('dep-orange'); if(!m||!o) return; m.classList.remove('active'); o.classList.remove('active'); let mtn=['650','651','652','653','654','670','671','672','673','674','675','676','677','678','679','680','681','682','683']; let ora=['655','656','657','658','659','690','691','692','693','694','695','696','697','698','699','640','686','687','688','689']; let pre=v.substring(0,3); if(mtn.includes(pre)) m.classList.add('active'); else if(ora.includes(pre)) o.classList.add('active'); }

async function makeDepositNew(){
    let phone=document.getElementById('dep-phone').value.trim();
    if(!phone || phone.length!==9 || !phone.match(/^[0-9]+$/)){ showToast('Enter your valid 9-digit phone number first','error'); return; }
    if(phone !== (userData?.phone||'').replace(/^\\+237/,'')){ showToast('Phone does not match your registered number','error'); return; }
    let amount=parseInt(Object.keys(plans[depPlan])[depPIdx]);
    const res=await apiCall('/api/deposit','POST',{amount,plan:depPlan});
    if(res.success){ showToast('Deposit recorded successfully!','success'); closeSB('deposit-sidebar'); closeDepConfirm(); document.getElementById('dep-phone').value=''; await loadUserData(); }
    else showToast('Deposit failed, try again','error');
}

async function claimBonusNew(){
    let now=Date.now(); let claimed=0; let anyReady=false;
    for(let d of (userData?.deposits||[])){
        let p=plans[d.plan]?.[d.amount];
        if(p && !d.bonusClaimed && Math.floor((now-d.depositTime)/86400000)>=p.bonusDays){
            anyReady=true; userData.totalBonusesClaimed=(userData.totalBonusesClaimed||0)+p.bonus; d.bonusClaimed=true; claimed+=p.bonus;
        }
    }
    if(claimed>0){ buildBonusSidebar(); buildRewardsMini(); buildBalanceDisplay(); buildPerf(); showToast('🎉 '+claimed.toLocaleString()+' FCFA bonus claimed!','success'); }
    else if(!anyReady) showToast('No bonuses ready yet!','error');
}

async function doWithdraw(){
    let amt=parseFloat(document.getElementById('wdw-amount').value);
    if(!amt||amt<1000){ showToast('Minimum withdrawal is 1,000 FCFA','error'); return; }
    let avail=calculateWithdrawable();
    if(amt>avail){ showToast('Insufficient matured balance!','error'); return; }
    const res=await apiCall('/api/withdraw','POST',{amount:amt});
    if(res.success){ showToast('Withdrawal request sent!','success'); closeSB('withdraw-sidebar'); await loadUserData(); }
    else showToast('Withdrawal failed','error');
}

async function doChangePassword(){
    let curr=document.getElementById('sec-curr').value;
    let newp=document.getElementById('sec-new').value;
    let conf=document.getElementById('sec-conf').value;
    if(newp!==conf){ showToast('Passwords do not match','error'); return; }
    if(newp.length<4){ showToast('Min 4 characters','error'); return; }
    const res=await apiCall('/api/change-password','POST',{current_password:curr,new_password:newp});
    if(res.success){ showToast('Password updated!','success'); closeSB('security-sidebar'); document.getElementById('sec-curr').value=''; document.getElementById('sec-new').value=''; document.getElementById('sec-conf').value=''; }
    else showToast('Wrong current password','error');
}

function openSharePanel(){
    document.getElementById('share-link-text').innerText=window.location.origin;
    document.getElementById('share-panel').style.display='block';
    document.body.style.overflow='hidden';
}
function closeSharePanel(){ document.getElementById('share-panel').style.display='none'; document.body.style.overflow=''; }
function copyShareLink(){
    const link = window.location.origin;
    const msg = `🚀 Join MITA Investment Platform and grow your money daily!

💰 Earn 25% daily returns
🎁 Get bonuses on every investment

👉 Click here to join: ${link}`;
    navigator.clipboard.writeText(msg).then(() => { showToast('✅ Link copied!', 'success'); }).catch(() => {
        const ta = document.createElement('textarea'); ta.value = msg; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); document.body.removeChild(ta); showToast('✅ Link copied!', 'success');
    });
}

function shareVia(app){
    const link = window.location.origin;
    const msg = encodeURIComponent(`🚀 Join MITA Investment Platform and grow your money daily!

💰 Earn 25% daily returns
🎁 Get bonuses on every investment

👉 Click here to join: ${link}`);
    const urls = {
        whatsapp: `https://wa.me/?text=${msg}`,
        telegram: `https://t.me/share/url?url=${encodeURIComponent(link)}&text=${msg}`,
        facebook: `https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(link)}`,
        sms: `sms:?body=${msg}`
    };
    if(app==='instagram'){
        const shareData = { title: 'Join MITA Investment Platform', text: decodeURIComponent(msg), url: link };
        if(navigator.share){ navigator.share(shareData).catch(()=>{ copyShareLink(); }); }
        else { copyShareLink(); window.open('https://www.instagram.com/', '_blank'); }
        return;
    }
    if(app==='tiktok'){
        copyShareLink(); window.open('https://www.tiktok.com/upload?lang=en', '_blank');
        return;
    }
    if(urls[app]) window.open(urls[app],'_blank');
}

function menuSearch(){
    const query = document.getElementById('menu-search').value.trim().toLowerCase();
    const container = document.getElementById('menu-search-suggestions');
    const clearBtn = document.getElementById('search-clear');
    if(!query) { container.style.display = 'none'; return; }
    if(clearBtn) clearBtn.style.display = query ? 'block' : 'none';
    
    // Get translations
    const lang = localStorage.getItem('user_lang') || 'en';
    const t = dashboardTranslations[lang] || dashboardTranslations.en;

    const actions = [
        {label: t.topup, action:"openSB('deposit-sidebar')"},
        {label: t.withdraw, action:"openWithdraw()"},
        {label: t.profile, action:"openSB('profile-sidebar')"},
        {label: t.security, action:"openSB('security-sidebar')"},
        {label: t.settings, action:"openSB('settings-sidebar')"},
        {label: t.claimBonus, action:"openSB('bonus-sidebar')"},
        {label: t.invest, action:"openSB('invest-table-sidebar')"},
        {label: t.share, action:"openSharePanel()"}
    ];
    
    const matches = actions.filter(item => item.label.toLowerCase().includes(query));
    if(matches.length === 0){
        container.innerHTML = '<div class="search-suggestion">No results found</div>';
    } else {
        container.innerHTML = matches.map(item => `<div class="search-suggestion" onclick="${item.action}; closeSB('menu-sidebar'); document.getElementById('menu-search').value=''; document.getElementById('menu-search-suggestions').style.display='none';">${item.label}</div>`).join('');
    }
    container.style.display = 'block';
}

function clearSearch() {
    const input = document.getElementById('menu-search');
    if (input) {
        input.value = '';
        menuSearch();
    }
    const clearBtn = document.getElementById('search-clear');
    if (clearBtn) clearBtn.style.display = 'none';
}

function updateTierSystem() {
    if (!userData) return;
    
    const deps = userData.deposits || [];
    if (deps.length === 0) return;
    
    const d = deps[0];
    const p = plans[d.plan]?.[d.amount];
    if (!p) return;
    
    const now = Date.now();
    const elapsedMs = now - d.depositTime;
    const elapsedDays = elapsedMs / 86400000;
    const maxDays = p.bonusDays;
    const pointsPerDay = 2500 / maxDays;
    let tierPoints = Math.min(Math.round(elapsedDays * pointsPerDay), 2500);
    const tierPct = (tierPoints / 2500) * 100;
    
    // Update progress bar
    const progressFill = document.getElementById('tier-progress-fill');
    if (progressFill) progressFill.style.width = tierPct + '%';
    
    // Update points badge
    const pointsBadge = document.getElementById('tier-points-badge');
    if (pointsBadge) pointsBadge.innerHTML = tierPoints + ' / 2500 pts';
    
    // Define tiers with their thresholds
    const tiers = [
        { name: 'BRONZE', threshold: 500, icon: '🥉', min: 0, max: 500 },
        { name: 'SILVER', threshold: 1000, icon: '🥈', min: 500, max: 1000 },
        { name: 'GOLD', threshold: 1500, icon: '🏆', min: 1000, max: 1500 },
        { name: 'PLATINUM', threshold: 2000, icon: '💎', min: 1500, max: 2000 },
        { name: 'DIAMOND', threshold: 2500, icon: '👑', min: 2000, max: 2500 }
    ];
    
    // Find current tier and next tier
    let currentTier = null;
    let nextTier = null;
    
    for (let i = 0; i < tiers.length; i++) {
        if (tierPoints <= tiers[i].max) {
            currentTier = tiers[i];
            nextTier = tiers[i + 1] || null;
            break;
        }
    }
    
    // Update tier badges opacity
    document.querySelectorAll('.tier-badge').forEach((badge, index) => {
        const tierThreshold = tiers[index].threshold;
        if (tierPoints >= tierThreshold) {
            badge.style.opacity = '1';
            badge.style.transform = 'scale(1.05)';
        } else {
            badge.style.opacity = '0.4';
            badge.style.transform = 'scale(1)';
        }
    });
    
    // Update next tier info
    const nextTierText = document.getElementById('next-tier-text');
    if (nextTierText) {
        if (currentTier && nextTier) {
            const pointsNeeded = nextTier.threshold - tierPoints;
            nextTierText.innerHTML = `${pointsNeeded} more points to reach ${nextTier.icon} ${nextTier.name}`;
        } else if (currentTier && !nextTier) {
            nextTierText.innerHTML = `🎉 MAX TIER REACHED! You're a ${currentTier.icon} ${currentTier.name} member! 🎉`;
            nextTierText.style.color = '#ffd700';
        }
    }
    
    // Store tier info for display elsewhere
    userData.currentTier = currentTier;
    userData.tierPoints = tierPoints;
}

function updateLiveLabels() {
    if(!userData || !userData.deposits || !userData.deposits.length) return;
    if(!dom.maturationPct) dom.maturationPct = document.getElementById('maturation-pct');
    
    const d = userData.deposits[0];
    const p = plans[d.plan]?.[d.amount];
    if(!p || !dom.maturationPct) return;

    const now = Date.now();
    const elapsedMs = now - d.depositTime;
    const progressToday = (elapsedMs % 86400000) / 86400000;
    const liveEarning = Math.floor(progressToday * p.daily);
    const lang = localStorage.getItem('user_lang') || 'en';
    const t = dashboardTranslations[lang] || dashboardTranslations.en;
    
    dom.maturationPct.innerHTML = `<div style="font-size:15px;font-weight:800;color:#4cff91;">+${liveEarning.toLocaleString()}</div><div style="font-size:8px;opacity:0.6;">FCFA ${t.today}</div>`;
}

async function loadUserData(){
    const res=await apiCall('/api/user-data');
    if(!res.success){
        const profileLoading = document.getElementById('profile-loading');
        const profileContent = document.getElementById('profile-content');
        if(profileLoading) profileLoading.style.display = 'none';
        if(profileContent) profileContent.style.display = 'none';
        window.location.href='/';
        return;
    }
    const deps=(res.deposits||[]).map(d=>({
        ...d,
        depositTime:d.deposit_time,
        bonusClaimed:!!d.bonus_claimed,
        maturedClaimed:!!d.matured_claimed,
        totalEarned:d.total_earned||0
    }));
    const u = res.user || {};
    const rawPhone = (u.phone || '').toString().replace(/^\+?237\s*/,'').trim();
    userData = {
        uid: u.uid || u.user_id || '',
        username: u.username || u.user_name || u.name || '',
        phone: rawPhone,
        gmail: u.gmail || u.email || '',
        gender: u.gender || '',
        year: u.year || '',
        region: u.region || '',
        deposits: deps,
        withdrawals: res.withdrawals || []
    };
    
    // Calculate actual earnings and bonuses for the profile view
    let totalEarned = 0;
    let totalInvested = 0;
    deps.forEach(d => {
        totalInvested += (d.amount || 0);
        const p = plans[d.plan]?.[d.amount || 0];
        if(p) {
            if(d.bonusClaimed) totalEarned += (p.bonus || 0);
            const elapsed = Math.floor((Date.now() - (d.depositTime || Date.now())) / 86400000);
            totalEarned += ((p.daily || 0) * Math.min(elapsed, p.days || 0));
        }
    });
    userData.totalEarned = totalEarned;
    userData.totalInvested = totalInvested;

    userData.totalBonusesClaimed=deps.reduce((s,d)=>s+(d.bonusClaimed?plans[d.plan]?.[d.amount]?.bonus||0:0),0);

    // Check for un-notified successful deposits
    const lang = localStorage.getItem('user_lang') || 'en';
    const t = dashboardTranslations[lang] || dashboardTranslations.en;
    const successfulDeps = deps.filter(d => d.status === 'active' && !d.user_notified);
    
    successfulDeps.forEach(d => {
        const msg = lang === 'en' ? `Transaction successful! Your ${d.plan.toUpperCase()} investment has started.` : `Transaction réussie ! Votre investissement ${d.plan.toUpperCase()} a commencé.`;
        showToast(msg, 'success', 5000);
        apiCall('/api/acknowledge-deposit', 'POST', {id: d.id});
    });

    
    // Update Header Info
    const username = userData.username || 'Investor';
    const elHdrUser = document.getElementById('hdr-username'); if(elHdrUser) elHdrUser.innerText = username;
    const elHdrAvat = document.getElementById('hdr-avatar'); if(elHdrAvat) elHdrAvat.innerText=initials(userData.username);

    // Update Profile Sidebar Info with null checks
    const elPrfAvat = document.getElementById('prof-avatar'); if(elPrfAvat) elPrfAvat.innerText=initials(userData.username);
    const elPrfName = document.getElementById('prof-name'); if(elPrfName) elPrfName.innerText = username;
    const elPrfUid = document.getElementById('prof-uid'); if(elPrfUid) elPrfUid.innerText='UID: '+(userData.uid||'—');
    const rawPh = (userData.phone || '').toString().replace(/^\+?237\s*/,'').trim();
    const elPiPh = document.getElementById('pi-phone'); if(elPiPh) elPiPh.innerText = rawPh ? '+237 ' + rawPh : '—';
    const elPiGm = document.getElementById('pi-gmail'); if(elPiGm) elPiGm.innerText=userData.gmail||'—';
    const elPiGe = document.getElementById('pi-gender'); if(elPiGe) elPiGe.innerText=userData.gender||'—';
    const elPiYe = document.getElementById('pi-year'); if(elPiYe) elPiYe.innerText=userData.year||'—';
    const elPiRe = document.getElementById('pi-region'); if(elPiRe) elPiRe.innerText=userData.region||'—';
    const elPiIv = document.getElementById('pi-invested'); if(elPiIv) elPiIv.innerText=totalInvested.toLocaleString()+' FCFA';
    const elPiEr = document.getElementById('pi-earned'); if(elPiEr) elPiEr.innerText=totalEarned.toLocaleString()+' FCFA';
    const depPhoneEl = document.getElementById('dep-phone');
    if(depPhoneEl) {
        depPhoneEl.value = (userData.phone || '').toString().replace(/^\+237\s*/,'');
        detectDepNetwork(depPhoneEl.value);
    }

    const loadingDiv = document.getElementById('profile-loading');
    const contentDiv = document.getElementById('profile-content');
    if(loadingDiv) loadingDiv.style.display = 'none';
    if(contentDiv) contentDiv.style.display = 'block';
    
    updateUI();
}

function updateUI(){
    buildBalanceDisplay(); updateMetricBoxes(); drawDonut(); buildGoals(); buildActivity(); buildRewardsMini(); buildPerf(); buildPortfolioScreen(); buildRewardsCenter(); buildBonusSidebar();
}

async function clearSessionAndRedirect() {
    localStorage.removeItem('session_token');
    localStorage.removeItem('session_uid');
    window.location.href = '/';
}

async function validateDashboardSession() {
    const token = localStorage.getItem('session_token');
    if (!token) {
        await clearSessionAndRedirect();
        return false;
    }

    try {
        const res = await fetch('/api/validate-session', {
            method: 'GET',
            headers: { 'Content-Type': 'application/json', 'X-Session-Token': token }
        }).then(r => r.json());

        if (!res.success || res.uid !== CURRENT_UID) {
            await clearSessionAndRedirect();
            return false;
        }
        return true;
    } catch (err) {
        await clearSessionAndRedirect();
        return false;
    }
}

function setActiveScreen(screen){
    document.querySelectorAll('.screen').forEach(el=>el.classList.toggle('active', el.id==='screen-'+screen));
    document.querySelectorAll('.nav-item').forEach(item=>item.classList.toggle('active', item.dataset.screen===screen));
}

window.onload = async function(){
    setActiveScreen('dashboard');
    closeAll();
    
    const savedTheme = localStorage.getItem('dashboard_theme');
    if(savedTheme) setTheme(savedTheme);

    startClock();

    if (await validateDashboardSession()) {
        await loadUserData();
        if(userData) updateUI();
        
        const savedLang = localStorage.getItem('user_lang') || 'en';
        applyLanguage(savedLang);

        setInterval(() => { if(userData) drawDonut(); }, 1000);
        setInterval(() => { if(userData) { buildBonusSidebar(); buildGoals(); } }, 15000);
    }
};
</script>
</body>
</html>
""", uid=uid, logo_url=logo_url)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for('index'))

# ============================================================================
# ADMIN ROUTES
# ============================================================================

@app.route("/api/admin/all-data")
@admin_required
def admin_all_data():
    conn = get_db()
    search = request.args.get('search', '').lower()
    
    # Optimized combined query for all user stats
    base_query = """
        SELECT u.*, 
        (SELECT COALESCE(SUM(amount), 0) FROM deposits WHERE uid = u.uid) as invested,
        (SELECT COALESCE(SUM(amount), 0) FROM withdrawals WHERE uid = u.uid) as withdrawn,
        (SELECT COALESCE(SUM(amount), 0) FROM deposits WHERE uid = u.uid AND plan = 'std') as std_invested,
        (SELECT COALESCE(SUM(amount), 0) FROM deposits WHERE uid = u.uid AND plan = 'vip') as vip_invested
        FROM users u WHERE u.is_deleted = 0
    """
    params = []
    if search:
        base_query += " AND (u.username LIKE ? OR u.phone LIKE ? OR u.uid LIKE ?)"
        params.extend([f'%{search}%', f'%{search}%', f'%{search}%'])
    
    users = conn.execute(base_query, params).fetchall()
    del_users = conn.execute("SELECT * FROM users WHERE is_deleted = 1").fetchall()

    stats = {
        'total_deposits': conn.execute("SELECT SUM(amount) FROM deposits WHERE status = 'active'").fetchone()[0] or 0,
        'total_withdrawals': conn.execute("SELECT SUM(amount) FROM withdrawals").fetchone()[0] or 0,
        'active_investments': conn.execute("SELECT COUNT(*) FROM deposits").fetchone()[0] or 0
    }
    
    # Combined and properly sorted transactions for the admin timeline
    deposits = conn.execute("SELECT d.amount, d.deposit_time as date, u.username, 'DEPOSIT' as type FROM deposits d JOIN users u ON d.uid=u.uid WHERE d.status = 'active'").fetchall()
    withdrawals = conn.execute("SELECT w.amount, w.date, u.username, 'WITHDRAW' as type FROM withdrawals w JOIN users u ON w.uid=u.uid").fetchall()
    
    trans = sorted([dict(t) for t in deposits] + [dict(t) for t in withdrawals], key=lambda x: x['date'], reverse=True)[:50]
    
    conn.close()
    
    # Add pending data for the admin boxes
    conn_p = get_db()
    pending_deps = conn_p.execute('''SELECT d.id, u.username, d.amount, d.plan, d.transaction_id, d.deposit_time as date 
                                   FROM deposits d JOIN users u ON d.uid = u.uid 
                                   WHERE d.status = 'pending' ''').fetchall()
    
    pending_bonuses = conn_p.execute('''SELECT d.id, u.username, u.phone, d.amount, d.plan, d.bonus_status 
                                     FROM deposits d JOIN users u ON d.uid = u.uid 
                                     WHERE d.bonus_status = 'requesting' ''').fetchall()
    
    pb_list = []
    for pb in pending_bonuses:
        p_data = PLANS[pb['plan']][pb['amount']]
        pb_dict = dict(pb)
        pb_dict['bonus_amount'] = p_data['bonus']
        pb_list.append(pb_dict)
        
    conn_p.close()
    
    return jsonify({
        'success': True, 'users': [dict(u) for u in users], 'deleted_users': [dict(u) for u in del_users], 
        'stats': stats, 'transactions': trans,
        'pending_deposits': [dict(pd) for pd in pending_deps],
        'pending_bonuses': pb_list
    })

@app.route("/api/admin/settings", methods=['GET', 'POST'])
@admin_required
def admin_settings_api():
    conn = get_db()
    if request.method == 'POST':
        data = request.get_json()
        conn.execute("UPDATE settings SET value = ? WHERE key = ?", (data.get('value'), data.get('key')))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    
    settings = {s['key']: s['value'] for s in conn.execute('SELECT * FROM settings').fetchall()}
    conn.close()
    return jsonify({'success': True, 'settings': settings})

@app.route("/api/admin/user-details/<uid>")
@admin_required
def admin_user_details(uid):
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE uid = ?", (uid,)).fetchone()
    if not user: return jsonify({'success': False, 'error': 'not_found'}), 404
    invested = conn.execute("SELECT COALESCE(SUM(amount), 0) FROM deposits WHERE uid=?", (uid,)).fetchone()[0]
    conn.close()
    return jsonify({'success': True, 'user': {**dict(user), 'invested': invested}})

@app.route("/api/admin/delete-user", methods=['POST'])
@admin_required
def admin_delete_user():
    uid = request.get_json().get('uid')
    conn = get_db()
    conn.execute("UPDATE users SET is_deleted = 1, deleted_at = ? WHERE uid = ?", (int(time.time()*1000), uid))
    conn.commit(); conn.close()
    return jsonify({'success': True})

@app.route("/api/admin/restore-user", methods=['POST'])
@admin_required
def admin_restore_user():
    uid = request.get_json().get('uid')
    conn = get_db()
    conn.execute("UPDATE users SET is_deleted = 0, deleted_at = NULL WHERE uid = ?", (uid,))
    conn.commit(); conn.close()
    return jsonify({'success': True})

@app.route("/api/admin/verify-deposit", methods=['POST'])
@admin_required
def admin_verify_deposit():
    data = request.get_json()
    status = 'active' if data.get('status') == 'success' else 'failed'
    conn = get_db()
    # If approved, reset the deposit time to NOW so the 15/30 day countdown starts from approval
    if status == 'active':
        conn.execute("UPDATE deposits SET status = ?, deposit_time = ? WHERE id = ?", (status, int(time.time()*1000), data.get('id')))
    else:
        conn.execute("UPDATE deposits SET status = ? WHERE id = ?", (status, data.get('id')))
    conn.commit(); conn.close()
    return jsonify({'success': True})

@app.route("/api/admin/verify-bonus", methods=['POST'])
@admin_required
def admin_verify_bonus():
    data = request.get_json()
    conn = get_db()
    # Admin confirmed manual transfer, mark as claimed and reset status to 'claimed'
    conn.execute("UPDATE deposits SET bonus_claimed = 1, bonus_status = 'claimed' WHERE id = ?", (data.get('id'),))
    conn.commit(); conn.close()
    return jsonify({'success': True})

@app.route("/admin/verify-code", methods=['POST'])
def admin_verify_code():
    try:
        data = request.get_json()
        # Double check login credentials
        if data.get('username') == ADMIN_USERNAME and data.get('code') == ADMIN_CODE:
            session['admin_logged_in'] = True
            return jsonify({'success': True})
        return jsonify({'success': False})
    except:
        return jsonify({'success': False})

@app.route("/admin/dashboard")
def admin_dashboard():
    is_admin_session = session.get('admin_logged_in')
    # Extra robust check: if session is lost, try to recover using the token
    if not is_admin_session:
        token = request.headers.get('X-Session-Token') or request.cookies.get('session_token')
        if token:
            uid = get_uid_from_token(token)
            if uid:
                conn = get_db()
                user = conn.execute('SELECT uid, username, phone FROM users WHERE uid = ?', (uid,)).fetchone()
                conn.close()
                if is_admin(user):
                    session['admin_logged_in'] = True
                    is_admin_session = True
    
    if not is_admin_session:
        return redirect(url_for('index'))
        
    logo_url = get_logo_url()
    return render_template_string(ADMIN_DASHBOARD_HTML, logo_url=logo_url)

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == "__main__":
    print("=" * 60)
    # FINAL DIAGNOSTIC CHECK
    final_logo_path = os.path.join(app.static_folder, LOGO_FILENAME)
    if os.path.exists(final_logo_path):
        print(f"✅ LOGO ACTIVE: {final_logo_path}")
    else:
        print(f"❌ LOGO STILL MISSING!")
        print(f"   1. Ensure the file is named exactly: {LOGO_FILENAME}")
        print(f"   2. Place it here: {app.static_folder}")
    print("     MITA INVESTMENT PLATFORM - RUNNING")
    print("=" * 60)
    print(f"📍 http://localhost:18080")
    print(f"👑 Admin: {ADMIN_USERNAME} | Code: {ADMIN_CODE}")
    print("=" * 60)
    app.run(host='0.0.0.0', port=18080, debug=True)