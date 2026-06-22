"""
================================================================================
                    MITA INVESTMENT PLATFORM - COMPLETE WORKING SYSTEM
================================================================================
Version: 2.2 - FULLY FUNCTIONAL
Fixed: All click issues, admin dashboard, user interactions
================================================================================
"""

from flask import Flask, render_template_string, redirect, url_for, request, session, jsonify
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
    
    # If logo is already in the right place, we are good
    if os.path.exists(target_logo):
        return True

    # Deep Search and Auto-Fix
    for folder in [BASE_PATH, STATIC_PATH]:
        if not os.path.exists(folder):
            continue
        
        files = os.listdir(folder)
        print(f"DEBUG: Files in {folder}: {files}")
        
        for f in os.listdir(folder):
            f_lower = f.lower()
            # Look for variations like mita-logo.png.png, mita-logo.jpg, or MITA-LOGO.PNG
            if ("mita" in f_lower and "logo" in f_lower) and f != LOGO_FILENAME:
                source_path = os.path.join(folder, f)
                try:
                    # If it's an image, rename/move it to the correct target
                    if any(f_lower.endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.webp']):
                        shutil.move(source_path, target_logo)
                        print(f"✅ AUTO-FIX: Successfully renamed/moved '{f}' to '{LOGO_FILENAME}'")
                        return True
                except Exception as e:
                    print(f"⚠️ Tried to fix '{f}' but failed: {e}")
    
    return False

# Run the robust setup before starting the app
logo_found = robust_setup()

app = Flask(__name__, 
            static_folder=STATIC_PATH,
            static_url_path='/static')
app.secret_key = secrets.token_hex(32)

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

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

DB_PATH = os.path.join(BASE_PATH, 'mita.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        uid TEXT PRIMARY KEY, username TEXT NOT NULL, password TEXT NOT NULL,
        phone TEXT UNIQUE NOT NULL, gmail TEXT UNIQUE NOT NULL, gender TEXT,
        year TEXT, region TEXT, is_deleted INTEGER DEFAULT 0,
        deleted_at INTEGER DEFAULT NULL, created_at INTEGER NOT NULL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS deposits (
        id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL, amount INTEGER NOT NULL,
        plan TEXT NOT NULL, deposit_time INTEGER NOT NULL, bonus_claimed INTEGER DEFAULT 0,
        matured_claimed INTEGER DEFAULT 0, total_earned INTEGER DEFAULT 0,
        FOREIGN KEY (uid) REFERENCES users(uid))''')
    c.execute('''CREATE TABLE IF NOT EXISTS withdrawals (
        id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL, amount INTEGER NOT NULL,
        date INTEGER NOT NULL, FOREIGN KEY (uid) REFERENCES users(uid))''')
    c.execute('''CREATE TABLE IF NOT EXISTS sessions (
        token TEXT PRIMARY KEY, uid TEXT NOT NULL, created_at INTEGER NOT NULL,
        expires_at INTEGER NOT NULL)''')
    conn.commit()
    conn.close()

def hash_password(password):
    salt = secrets.token_hex(16)
    hashed = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}:{hashed}"

def verify_password(stored, provided):
    try:
        salt, hashed = stored.split(':')
        return hashlib.sha256((salt + provided).encode()).hexdigest() == hashed
    except: return False

def generate_uid():
    conn = get_db()
    while True:
        uid = str(secrets.randbelow(90000000) + 10000000)
        if not conn.execute('SELECT 1 FROM users WHERE uid = ?', (uid,)).fetchone():
            conn.close()
            return uid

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

init_db()

def get_logo_url():
    static_path = os.path.join(app.static_folder, LOGO_FILENAME)
    if os.path.exists(static_path):
        mtime = int(os.path.getmtime(static_path))
        return url_for('static', filename=LOGO_FILENAME) + f"?v={mtime}"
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
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800;900&display=swap');
    
    * {
        margin: 0;
        padding: 0;
        box-sizing: border-box;
    }
    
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
    
    /* Overlay - only for login page */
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
    
    /* Main content */
    .main-content {
        position: relative;
        z-index: 10;
        padding: 100px 20px 90px 20px;
        min-height: 100vh;
    }
    
    /* Header */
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
    
    /* Sidebars */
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
        background: linear-gradient(135deg, #e8f2ff, #ffffff);
        color: #111;
        border: 1px solid rgba(0, 102, 204, 0.2);
    }

    body.white-theme .sidebar .side-item {
        background: rgba(240, 248, 255, 0.95);
        color: #111;
        border-color: rgba(0, 102, 204, 0.25);
    }

    body.white-theme .sidebar .side-item:hover {
        background: rgba(0, 102, 204, 0.15);
        color: #111;
    }

    body.white-theme .sidebar table,
    body.white-theme .sidebar th,
    body.white-theme .sidebar td {
        background: rgba(255, 255, 255, 0.95);
        color: #111;
        border-color: rgba(0, 102, 204, 0.18);
    }

    body.white-theme .sidebar th {
        background: rgba(217, 234, 255, 0.95);
        color: #003366;
    }

    body.white-theme .sidebar tr:hover td {
        background: rgba(204, 229, 255, 0.85);
    }

    body.white-theme .sidebar input,
    body.white-theme .sidebar select {
        background: rgba(245, 248, 255, 0.95);
        color: #111;
        border: 1px solid rgba(0, 102, 204, 0.25);
    }

    body.white-theme .sidebar input::placeholder,
    body.white-theme .sidebar select::placeholder {
        color: #555;
    }

    body.white-theme #settings-page,
    body.white-theme #security-center,
    body.white-theme #bookings-sidebar {
        background: linear-gradient(135deg, #e8f2ff, #ffffff);
        color: #111;
    }

    body.black-theme .sidebar {
        background: linear-gradient(135deg, rgba(10, 10, 18, 0.98), rgba(20, 20, 35, 0.98));
        color: #fff;
        border: 1px solid rgba(255, 255, 255, 0.15);
    }

    body.black-theme .sidebar .side-item {
        background: rgba(255, 255, 255, 0.08);
        color: #fff;
        border-color: rgba(255, 255, 255, 0.18);
    }

    body.black-theme .sidebar .side-item:hover {
        background: rgba(255, 255, 255, 0.14);
    }

    body.black-theme .sidebar table,
    body.black-theme .sidebar th,
    body.black-theme .sidebar td {
        background: rgba(8, 12, 20, 0.95);
        color: #fff;
        border-color: rgba(255, 255, 255, 0.12);
    }

    body.black-theme .sidebar th {
        background: rgba(0, 116, 217, 0.2);
        color: #d8f1ff;
    }

    body.black-theme .sidebar tr:hover td {
        background: rgba(0, 116, 217, 0.12);
    }

    #menu-sidebar { left: -380px; border-radius: 0 25px 25px 0; }
    #profile-sidebar { right: -380px; border-radius: 25px 0 0 25px; }
    #bookings-sidebar { right: -100%; width: 100%; }
    #settings-page { right: -100%; width: 100%; position: fixed; top: 80px; height: calc(100% - 155px); background: linear-gradient(135deg, rgba(15, 15, 25, 0.98), rgba(10, 10, 20, 0.98)); padding: 30px; transition: 0.4s; z-index: 1100; }
    #security-center { right: -100%; width: 100%; position: fixed; top: 80px; height: calc(100% - 155px); background: linear-gradient(135deg, rgba(15, 15, 25, 0.98), rgba(10, 10, 20, 0.98)); padding: 30px; transition: 0.4s; z-index: 1100; overflow-y: auto; }
    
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
    
    /* Glass card */
    .glass-card {
        background: rgba(255, 255, 255, 0.08);
        backdrop-filter: blur(25px);
        padding: 35px;
        border-radius: 40px;
        max-width: 1100px;
        margin: 0 auto;
        border: 1px solid rgba(255, 255, 255, 0.2);
    }
    
    /* Buttons */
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
    
    .btn-change-password {
        background: linear-gradient(135deg, #00d4ff, #0099cc);
        color: white;
        width: 100%;
        padding: 14px;
        border: none;
        border-radius: 15px;
        cursor: pointer;
        margin-top: 15px;
    }
    
    /* Forms */
    input, select {
        width: 100%;
        padding: 14px;
        margin-top: 12px;
        border-radius: 15px;
        border: 1px solid rgba(255, 255, 255, 0.2);
        background: rgba(255, 255, 255, 0.1);
        color: white;
    }

    /* Specific styles for region and year of birth dropdowns */
    #reg-year, #reg-region {
        background: black;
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
        bottom: 100px;
        right: 20px;
        background: linear-gradient(135deg, #00d4ff, #0099cc);
        color: white;
        padding: 15px 25px;
        border-radius: 15px;
        z-index: 2000;
        animation: slideInRight 0.5s ease;
        font-weight: bold;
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

    @media (max-width: 768px) {
        .glass-card { padding: 20px; }
        .price-display { font-size: 20px; }
        .top-timer { font-size: 16px; padding: 5px 12px; }
        .balance { font-size: 14px; padding: 5px 12px; }
        .sidebar { width: 100%; }
        .plan-container { flex-direction: column; }
        .home-circle { width: 60px; height: 60px; margin-top: -35px; }
    }
</style>

<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">

<script>
    function showToast(message, type) {
        const toast = document.createElement('div');
        toast.className = 'toast-notification';
        toast.innerHTML = `<i class="fas ${type === 'success' ? 'fa-check-circle' : 'fa-exclamation-circle'}"></i> ${message}`;
        toast.style.background = type === 'success' ? 'linear-gradient(135deg, #00d4ff, #0099cc)' : 'linear-gradient(135deg, #ff4444, #cc0000)';
        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 3000);
    }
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
        
        function showToast(msg, type) { alert(msg); }
        function copyToClipboard(text) { navigator.clipboard.writeText(text); alert('Copied!'); }
        function togglePassword(el, pwd) { 
            let span = el.parentElement.querySelector('.password-text');
            if (span.innerText === '••••') { span.innerText = pwd; el.innerHTML = '<i class="fas fa-eye-slash"></i>'; }
            else { span.innerText = '••••'; el.innerHTML = '<i class="fas fa-eye"></i>'; }
        }
        
        function loadUsers() {
            let users = [], deletedUsers = [], search = (document.getElementById('userSearch')?.value || '').toLowerCase();
            for (let i = 0; i < localStorage.length; i++) {
                let key = localStorage.key(i);
                if (key.startsWith('user_data_')) {
                    let data = JSON.parse(localStorage.getItem(key));
                    let username = key.replace('user_data_', '');
                    if (username.toLowerCase().includes(search) || (data.phone || '').includes(search) || (data.gmail || '').toLowerCase().includes(search)) {
                        let userObj = { username, ...data, totalInvested: (data.deposits || []).reduce((s,d)=>s+d.amount,0) };
                        if (data.isDeleted) deletedUsers.push(userObj);
                        else users.push(userObj);
                    }
                }
            }
            document.getElementById('totalUsers').innerText = users.length + deletedUsers.length;
            document.getElementById('totalDeposits').innerText = (users.reduce((s,u)=>s+u.totalInvested,0) + deletedUsers.reduce((s,u)=>s+u.totalInvested,0)).toLocaleString() + ' FCFA';
            document.getElementById('totalWithdrawals').innerText = users.reduce((s,u)=>s+(u.withdrawals || []).reduce((a,w)=>a+w.amount,0),0).toLocaleString() + ' FCFA';
            document.getElementById('activeInvestments').innerText = users.reduce((s,u)=>s+(u.deposits || []).length,0);
            
            let tbody = document.getElementById('usersBody');
            tbody.innerHTML = users.map(u => `<tr><td><strong>${u.username}</strong></td><td class="password-cell"><span class="password-text">••••</span><i class="fas fa-eye" onclick="togglePassword(this,'${u.password}')"></i><i class="fas fa-copy" onclick="copyToClipboard('${u.password}')"></i></td><td>${u.uid || 'N/A'}</td><td>${u.phone || 'N/A'}</td><td>${u.gmail || 'N/A'}</td><td>${u.region || 'N/A'}</td><td>${u.totalInvested.toLocaleString()} FCFA</td><td><button class="btn btn-primary" onclick="viewUser('${u.username}')"><i class="fas fa-eye"></i></button> <button class="btn btn-danger" onclick="deleteUser('${u.username}')"><i class="fas fa-trash"></i></button></td></tr>`).join('');
            
            let dtbody = document.getElementById('deletedUsersBody');
            dtbody.innerHTML = deletedUsers.map(u => `<tr><td><strong>${u.username}</strong></td><td>${u.phone || 'N/A'}</td><td>${u.deletedAt ? new Date(u.deletedAt).toLocaleString() : 'N/A'}</td><td><button class="btn btn-primary" onclick="restoreUser('${u.username}')">Restore Account</button></td></tr>`).join('');

            updateCharts(users);
            analyzeFraud(users);
            loadTransactions();
        }
        
        function updateCharts(users) {
            let standard = 0, vip = 0, userDeposits = [];
            users.forEach(u => {
                (u.deposits || []).forEach(d => {
                    if (d.plan === 'std') standard += d.amount;
                    else vip += d.amount;
                });
                if (u.totalInvested > 0) userDeposits.push({ username: u.username, total: u.totalInvested });
            });
            if (investmentChart) investmentChart.destroy();
            investmentChart = new Chart(document.getElementById('investmentChart'), { type: 'pie', data: { labels: ['Standard', 'VIP'], datasets: [{ data: [standard, vip], backgroundColor: ['#00d4ff', '#ff9800'] }] } });
            let top = userDeposits.sort((a,b)=>b.total-a.total).slice(0,5);
            if (topUsersChart) topUsersChart.destroy();
            topUsersChart = new Chart(document.getElementById('topUsersChart'), { type: 'bar', data: { labels: top.map(t=>t.username), datasets: [{ label: 'Deposits (FCFA)', data: top.map(t=>t.total), backgroundColor: '#00d4ff' }] } });
        }
        
        function analyzeFraud(users) {
            let phoneMap = new Map();
            users.forEach(u => { if(u.phone) { if(!phoneMap.has(u.phone)) phoneMap.set(u.phone, []); phoneMap.get(u.phone).push(u.username); } });
            let results = users.map(u => {
                let score = 0, flags = [];
                if (u.phone && phoneMap.get(u.phone)?.length > 1) { score += 30; flags.push('Duplicate phone'); }
                let withdrawn = (u.withdrawals || []).reduce((a,w)=>a+w.amount,0);
                if (withdrawn > u.totalInvested) { score += 50; flags.push('Withdrawn > Invested'); }
                return { ...u, score: Math.min(100, score), flags };
            }).sort((a,b)=>b.score - a.score);
            document.getElementById('fraudBody').innerHTML = results.map(r => `<tr><td>${r.username}</td><td>${r.phone || 'N/A'}</td><td>${r.gmail || 'N/A'}</td><td>${r.totalInvested.toLocaleString()}</td><td>${(r.withdrawals || []).reduce((a,w)=>a+w.amount,0).toLocaleString()}</td><td><span class="fraud-score ${r.score>=70?'score-high':r.score>=30?'score-medium':'score-low'}">${r.score}</span></td><td>${r.flags.join(', ') || '✓'}</td><td><button class="btn btn-primary" onclick="viewUser('${r.username}')">View</button></td>`).join('');
        }
        
        function loadTransactions() {
            let transactions = [];
            for (let i = 0; i < localStorage.length; i++) {
                let key = localStorage.key(i);
                if (key.startsWith('user_data_')) {
                    let data = JSON.parse(localStorage.getItem(key));
                    let username = key.replace('user_data_', '');
                    (data.deposits || []).forEach(d => transactions.push({ date: new Date(d.depositTime).toLocaleString(), user: username, type: 'DEPOSIT', amount: d.amount }));
                    (data.withdrawals || []).forEach(w => transactions.push({ date: new Date(w.date).toLocaleString(), user: username, type: 'WITHDRAWAL', amount: w.amount }));
                }
            }
            transactions.sort((a,b)=>new Date(b.date)-new Date(a.date));
            document.getElementById('transBody').innerHTML = transactions.slice(0,50).map(t => `<tr><td>${t.date}</td><td><strong>${t.user}</strong></td><td style="color:${t.type==='WITHDRAWAL'?'#ff6b6b':'#00d4ff'}">${t.type}</td><td>${t.amount.toLocaleString()} FCFA</td>`).join('');
        }
        
        function viewUser(username) {
            let data = JSON.parse(localStorage.getItem('user_data_' + username) || '{}');
            document.getElementById('modalContent').innerHTML = `
                <h3><i class="fas fa-user"></i> ${username}</h3>
                <p><strong>Password:</strong> ${data.password}</p>
                <p><strong>UID:</strong> ${data.uid}</p>
                <p><strong>Phone:</strong> ${data.phone}</p>
                <p><strong>Gmail:</strong> ${data.gmail}</p>
                <p><strong>Region:</strong> ${data.region}</p>
                <p><strong>Total Earned:</strong> ${(data.totalEarned || 0).toLocaleString()} FCFA</p>
                <p><strong>Bonuses:</strong> ${(data.totalBonusesClaimed || 0).toLocaleString()} FCFA</p>
                <button class="btn btn-danger" onclick="deleteUser('${username}')">Delete User</button>`;
            document.getElementById('userModal').style.display = 'flex';
        }
        
        function deleteUser(username) {
            if(username === 'kebly237') { alert('Cannot delete admin!'); return; }
            if(confirm('Flag ' + username + ' as deleted? This triggers the security spam warnings during their login.')) { 
                let data = JSON.parse(localStorage.getItem('user_data_' + username));
                data.isDeleted = true;
                data.deletedAt = Date.now();
                localStorage.setItem('user_data_' + username, JSON.stringify(data));
                loadUsers(); closeModal(); alert('User flagged as deleted!'); 
            }
        }

        function restoreUser(username) {
            if(confirm('Restore ' + username + '?')) {
                let data = JSON.parse(localStorage.getItem('user_data_' + username));
                delete data.isDeleted;
                delete data.deletedAt;
                localStorage.setItem('user_data_' + username, JSON.stringify(data));
                loadUsers(); alert('Account restored successfully!');
            }
        }
        
        function closeModal() { document.getElementById('userModal').style.display = 'none'; }
        
        function saveAdminMTN() {
            let mtn = document.getElementById('adminMTN').value.trim();
            if (!mtn || mtn.length < 9) { alert('Enter valid MTN number'); return; }
            localStorage.setItem('admin_mtn', mtn);
            alert('MTN number saved!');
        }
        
        function saveAdminORANGE() {
            let orange = document.getElementById('adminORANGE').value.trim();
            if (!orange || orange.length < 9) { alert('Enter valid ORANGE number'); return; }
            localStorage.setItem('admin_orange', orange);
            alert('ORANGE number saved!');
        }
        
        function loadAdminNumbers() {
            let mtn = localStorage.getItem('admin_mtn') || '';
            let orange = localStorage.getItem('admin_orange') || '';
            if (document.getElementById('adminMTN')) document.getElementById('adminMTN').value = mtn;
            if (document.getElementById('adminORANGE')) document.getElementById('adminORANGE').value = orange;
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
    u, p, ph, g = (data.get('username') or '').strip(), (data.get('password') or '').strip(), (data.get('phone') or '').strip(), (data.get('gmail') or '').strip().lower()
    gen, y, r = (data.get('gender') or 'male').strip(), (data.get('year') or '').strip(), (data.get('region') or '').strip()
    if not all([u, p, ph, g, y, r]): return jsonify({'success': False, 'error': 'missing_fields'})
    if len(p) < 4: return jsonify({'success': False, 'error': 'password_short'})
    if len(ph) != 9 or not ph.isdigit(): return jsonify({'success': False, 'error': 'phone_invalid'})
    if not g.endswith('@gmail.com'): return jsonify({'success': False, 'error': 'gmail_invalid'})
    
    conn = get_db()
    if conn.execute('SELECT uid FROM users WHERE phone = ?', (ph,)).fetchone(): return jsonify({'success': False, 'error': 'phone_taken'})
    if conn.execute('SELECT uid FROM users WHERE gmail = ?', (g,)).fetchone(): return jsonify({'success': False, 'error': 'gmail_taken'})
    
    uid = generate_uid(); hashed = hash_password(p); now = int(time.time() * 1000)
    conn.execute('INSERT INTO users (uid, username, password, phone, gmail, gender, year, region, created_at) VALUES (?,?,?,?,?,?,?,?,?)', (uid, u, hashed, ph, g, gen, y, r, now))
    conn.commit(); token = create_session_token(uid); conn.close()
    return jsonify({'success': True, 'uid': uid, 'token': token})

@app.route("/api/login", methods=['POST'])
def api_login():
    data = request.get_json()
    ph, p = (data.get('phone') or '').strip(), (data.get('password') or '').strip()
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE phone = ?', (ph,)).fetchone()
    if not user: return jsonify({'success': False, 'error': 'not_found'})
    if user['is_deleted']: return jsonify({'success': False, 'error': 'deleted', 'deleted_at': user['deleted_at'] or int(time.time()*1000)})
    if not verify_password(user['password'], p): return jsonify({'success': False, 'error': 'wrong_password'})
    token = create_session_token(user['uid']); conn.close()
    return jsonify({'success': True, 'uid': user['uid'], 'username': user['username'], 'token': token})

@app.route("/api/user-data", methods=['GET'])
def api_user_data():
    uid = get_uid_from_token(request.headers.get('X-Session-Token'))
    if not uid: return jsonify({'success': False, 'error': 'unauthorized'}), 401
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE uid = ?', (uid,)).fetchone()
    deps = [dict(d) for d in conn.execute('SELECT * FROM deposits WHERE uid = ? ORDER BY deposit_time DESC', (uid,)).fetchall()]
    wits = [dict(w) for w in conn.execute('SELECT * FROM withdrawals WHERE uid = ? ORDER BY date DESC', (uid,)).fetchall()]
    conn.close()
    return jsonify({'success': True, 'user': dict(user), 'deposits': deps, 'withdrawals': wits})

@app.route("/api/deposit", methods=['POST'])
def api_deposit():
    uid = get_uid_from_token(request.headers.get('X-Session-Token'))
    if not uid: return jsonify({'success': False, 'error': 'unauthorized'}), 401
    data = request.get_json()
    conn = get_db()
    conn.execute('INSERT INTO deposits (uid, amount, plan, deposit_time) VALUES (?, ?, ?, ?)', (uid, data.get('amount'), data.get('plan'), int(time.time() * 1000)))
    conn.commit(); conn.close()
    return jsonify({'success': True})

@app.route("/api/withdraw", methods=['POST'])
def api_withdraw():
    uid = get_uid_from_token(request.headers.get('X-Session-Token'))
    if not uid: return jsonify({'success': False, 'error': 'unauthorized'}), 401
    data = request.get_json(); amt = data.get('amount')
    if not amt or amt < 1000: return jsonify({'success': False, 'error': 'amount_too_low'})
    conn = get_db()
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
        <div style="display:flex; justify-content:center; gap:20px; margin:20px 0;">
            <div><img id="mtn-logo-reg" src="https://upload.wikimedia.org/wikipedia/commons/a/af/MTN_Logo.svg" class="logo-indicator" style="height:45px;"><div>MTN</div></div>
            <div><img id="orange-logo-reg" src="https://upload.wikimedia.org/wikipedia/commons/c/c8/Orange_logo.svg" class="logo-indicator" style="height:45px;"><div>ORANGE</div></div>
        </div>
        <div id="auth-fields">
            <input type="text" id="reg-username" placeholder="Username">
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
    const ADMIN_USERNAME = "{{ admin_username }}", ADMIN_PASSWORD = "{{ admin_password }}", ADMIN_CODE = "{{ admin_code }}";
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
        document.getElementById('reg-username').placeholder = translations[lang].username;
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
        return fetch(url, { method: method || 'GET', headers: { 'Content-Type': 'application/json', 'X-Session-Token': token || '' }, body: body ? JSON.stringify(body) : undefined }).then(r => r.json());
    }

    async function handleAuth() {
        const u = document.getElementById('reg-username').value, p = document.getElementById('reg-pass').value;
        if (!u || !p) { showToast('Fill all fields', 'error'); return; }

        if (mode === 'reg') {
            const ph = document.getElementById('reg-phone').value, g = document.getElementById('reg-gmail').value, y = document.getElementById('reg-year').value, r = document.getElementById('reg-region').value;
            const res = await apiCall('/api/register', 'POST', { username: u, password: p, phone: ph, gmail: g, gender: selectedGender, year: y, region: r });
            if (res.success) {
                localStorage.setItem('session_token', res.token); localStorage.setItem('session_uid', res.uid);
                showToast('Registration successful!', 'success');
                setTimeout(() => window.location.href = '/dashboard/' + encodeURIComponent(res.uid), 1000);
            } else {
                const errors = { missing_fields: 'Fill all fields', password_short: 'Password min 4 chars', phone_invalid: 'Phone must be 9 digits', gmail_invalid: 'Valid Gmail required', phone_taken: 'Phone taken', gmail_taken: 'Gmail taken' };
                showToast(errors[res.error] || 'Registration failed', 'error');
            }
        } else {
            const res = await apiCall('/api/login', 'POST', { phone: u, password: p });
            if (res.success) {
                localStorage.setItem('session_token', res.token); localStorage.setItem('session_uid', res.uid);
                showToast('Login successful!', 'success');
                setTimeout(() => window.location.href = '/dashboard/' + encodeURIComponent(res.uid), 1000);
            } else if (res.error === 'deleted') { showDeletedSequence({ deletedAt: res.deleted_at }); }
            else if (res.error === 'wrong_password') { showToast('Wrong password', 'error'); }
            else {
                if (u === ADMIN_USERNAME) {
                let code = prompt('Enter admin code:');
                if (code === ADMIN_CODE) {
                    let resp = await fetch('/admin/verify-code', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code: code }) });
                    if ((await resp.json()).success) { window.location.href = '/admin/dashboard'; return; }
                }
                showToast('Invalid admin code', 'error');
                } else {
                    const lang = localStorage.getItem('user_lang') || 'en';
                    showToast(translations[lang].userNotFound, 'error');
                }
            }
        }
    }
</script>
</body>
</html>""", admin_username=ADMIN_USERNAME, admin_password=ADMIN_PASSWORD, admin_code=ADMIN_CODE, logo_url=logo_url)

# ============================================================================
# DASHBOARD ROUTE - COMPLETE WITH ALL FUNCTIONALITY
# ============================================================================

@app.route("/dashboard/<uid>")
def dashboard(uid):
    logo_url = get_logo_url()
    safe_uid = uid.replace("'", "\\'").replace('"', '\\"')
    
    return render_template_string(LAYOUT + """
<div class="header">
    <div style="display:flex; align-items:center; gap:12px;">
        <img src="{{ logo_url }}" class="mita-logo-small">
        <input type="text" id="searchBar" class="search-input" placeholder="🔍 Search..." data-i18n-placeholder="searchPlaceholder" onkeyup="handleSearch(this.value)">
    </div>
    <div class="top-timer" id="timer" onclick="showTimerInfo()">00:00:00</div>
    <div class="balance" id="top-balance" onclick="showTotalInvested()">0 FCFA<div class="total-invested" id="total-invested-display"></div></div>
</div>

<div id="menu-sidebar" class="sidebar">
    <div style="text-align:right; cursor:pointer;" onclick="closeAll()"><i class="fa fa-times-circle" style="font-size:24px; color:#00d4ff;"></i></div>
    <div class="sidebar-header-brand">
        <img src="{{ logo_url }}" class="mita-logo-medium">
        <h3 id="menu-title" data-i18n="menuTitle" style="color:#00d4ff;"><i class="fa fa-bars"></i> Menu</h3>
    </div>
    <div id="menu-history" class="side-item" data-i18n="transactionHistory" onclick="showHistory()"><i class="fa fa-history"></i> Transaction History</div>
    <div id="menu-security" class="side-item" data-i18n="securityCenter" onclick="openSidebar('security')"><i class="fa fa-shield-alt"></i> Security Center</div>
    <div id="menu-settings" class="side-item" data-i18n="settings" onclick="openSidebar('settings')"><i class="fa fa-cog"></i> Settings</div>
    <div id="menu-claim" class="side-item" data-i18n="claimBonus" style="background: linear-gradient(135deg, #667eea, #764ba2);" onclick="claimBonus()"><i class="fa fa-gift"></i> CLAIM BONUS</div>
    <div id="menu-share" class="side-item" onclick="openSharePanel()" style="background: linear-gradient(135deg, #25D366, #128C7E);"><i class="fa fa-share-alt"></i> SHARE & INVITE</div>
</div>

<div id="profile-sidebar" class="sidebar">
    <div style="text-align:left; cursor:pointer;" onclick="closeAll()"><i class="fa fa-times-circle" style="font-size:24px; color:#00d4ff;"></i></div>
    <div class="sidebar-header-brand">
        <img src="{{ logo_url }}" class="mita-logo-medium">
        <div style="font-size: 40px; color: #00d4ff; margin: 5px 0;"><i class="fa fa-user-circle"></i></div>
        <h3 id="profile-title" data-i18n="profileTitle" style="color:#00d4ff;">Profile</h3>
        <p style="font-size: 14px; opacity: 0.8;">UID: <span id="p-uid-display"></span></p>
    </div>
    <div style="background:rgba(0,0,0,0.3); padding:20px; border-radius:20px;">
        <p><strong><span id="label-username" data-i18n="usernameLabel">Username:</span></strong> <span id="p-username-display"></span></p>
        <p><strong><span id="label-gender" data-i18n="genderLabel">Gender:</span></strong> <span id="p-gender-display"></span></p>
        <p><strong><span id="label-phone" data-i18n="phoneLabel">Phone:</span></strong> <span id="p-phone-display"></span></p>
        <p><strong><span id="label-gmail" data-i18n="gmailLabel">Gmail:</span></strong> <span id="p-gmail-display"></span></p>
        <p><strong><span id="label-year" data-i18n="yearLabel">Year:</span></strong> <span id="p-year-display"></span></p>
        <p><strong><span id="label-region" data-i18n="regionLabel">Region:</span></strong> <span id="p-region-display"></span></p>
        <p><strong><span id="label-withdrawable" data-i18n="withdrawableLabel">Withdrawable:</span></strong> <span id="p-balance-highlight" style="color:#00d4ff; font-weight:bold;"></span></p>
        <p><strong><span id="label-earned" data-i18n="earnedLabel">Total Earned:</span></strong> <span id="p-earned"></span></p>
        <p><strong><span id="label-bonuses" data-i18n="bonusesLabel">Bonuses:</span></strong> <span id="p-bonus"></span></p>
        <hr>
        <div style="display:flex; gap:10px;"><div class="side-item" style="padding:8px 15px;" onclick="setLang('en')">ENGLISH</div><div class="side-item" style="padding:8px 15px;" onclick="setLang('fr')">FRANCAIS</div></div>
    </div>
    <h4 id="withdrawal-request-title" data-i18n="withdrawalRequestTitle" style="margin:20px 0 10px;">Withdrawal Request</h4>
    <div id="withdraw-note" class="info-note" data-i18n="withdrawNote">💰 Minimum: 1000 FCFA | 🎁 Bonus required to withdraw!</div>
    <input type="number" id="w-amt" placeholder="Amount" data-i18n-placeholder="amountPlaceholder">
    <button class="btn-withdraw" id="withdraw-btn" data-i18n="withdrawBtn" onclick="withdraw()">WITHDRAW</button>
    <button class="btn-logout-red" id="logout-btn" data-i18n="logoutBtn" onclick="window.location.href='/'">LOGOUT</button>
</div>

<div id="security-center" class="sidebar" style="right:-100%; width:100%;">
    <div style="text-align:right; cursor:pointer;" onclick="closeAll()"><i class="fa fa-times-circle" style="font-size:24px; color:#00d4ff;"></i></div>
    <div class="sidebar-header-brand">
        <img src="{{ logo_url }}" class="mita-logo-medium">
        <h2 id="security-title" data-i18n="securityCenter" style="color:#00d4ff;"><i class="fa fa-shield-alt"></i> Security Center</h2>
    </div>
    <div class="security-box">
        <h3 id="change-password-title" data-i18n="changePasswordTitle">Change Password</h3>
        <input type="password" id="current-password" placeholder="Current Password" data-i18n-placeholder="currentPasswordPlaceholder">
        <input type="password" id="new-password" placeholder="New Password" data-i18n-placeholder="newPasswordPlaceholder">
        <input type="password" id="confirm-password" placeholder="Confirm Password" data-i18n-placeholder="confirmPasswordPlaceholder">
        <button class="btn-change-password" id="change-password-btn" data-i18n="updatePasswordBtn" onclick="changePassword()">Update Password</button>
    </div>
</div>

<div id="bookings-sidebar" class="sidebar">
    <div style="text-align:right; cursor:pointer;" onclick="closeAll()"><i class="fa fa-times-circle" style="font-size:24px; color:#00d4ff;"></i></div>
    <div class="sidebar-header-brand">
        <img src="{{ logo_url }}" class="mita-logo-medium">
        <h2 id="bookings-title" data-i18n="investmentTables" style="color:#00d4ff;"><i class="fa fa-table"></i> INVESTMENT TABLES</h2>
    </div>
    <h3 id="standard-plan-title" data-i18n="standardPlanTitle">STANDARD PLAN (15 Days)</h3>
    <table><thead><tr><th data-i18n="amountHeader">Amount</th><th data-i18n="dailyHeader">Daily (25%)</th><th data-i18n="bonusHeader">Bonus</th></tr></thead><tbody>
    <tr><td>3,000</td><td>750</td><td>1,000</td></tr><tr><td>5,000</td><td>1,250</td><td>1,667</td></tr>
    <tr><td>10,000</td><td>2,500</td><td>3,333</td></tr><tr><td>30,000</td><td>7,500</td><td>10,000</td></tr>
    <tr><td>50,000</td><td>12,500</td><td>16,667</td></tr><tr><td>70,000</td><td>17,500</td><td>23,333</td></tr></tbody></table>
    <h3 id="vip-plan-title" data-i18n="vipPlanTitle">VIP PLAN (30 Days)</h3>
    <table><thead><tr><th data-i18n="amountHeader">Amount</th><th data-i18n="dailyHeader">Daily (25%)</th><th data-i18n="bonusHeader">Bonus</th></tr></thead><tbody>
    <tr><td>100,000</td><td>25,000</td><td>33,333</td></tr><tr><td>300,000</td><td>75,000</td><td>100,000</td></tr>
    <tr><td>500,000</td><td>125,000</td><td>166,667</td></tr><tr><td>750,000</td><td>187,500</td><td>250,000</td></tr>
    <tr><td>1,000,000</td><td>250,000</td><td>333,333</td></tr><tr><td>1,500,000</td><td>375,000</td><td>500,000</td></tr></tbody></table>
</div>

<div id="settings-page">
    <div style="text-align:right; cursor:pointer;" onclick="closeAll()"><i class="fa fa-times-circle" style="font-size:24px; color:#00d4ff;"></i></div>
    <div class="sidebar-header-brand">
        <img src="{{ logo_url }}" class="mita-logo-medium">
        <h2 id="settings-title" data-i18n="settingsTitle" style="color:#00d4ff;"><i class="fa fa-cog"></i> SETTINGS</h2>
    </div>
    <p id="language-label" data-i18n="languageLabel">Language:</p>
    <div class="lang-box" onclick="setLang('en')">ENGLISH</div>
    <div class="lang-box" onclick="setLang('fr')">FRANCAIS</div>
    <p id="theme-label" data-i18n="themeLabel">Theme:</p>
    <div class="theme-box" onclick="setTheme('standard')">STANDARD</div>
    <div class="theme-box" onclick="setTheme('white')">WHITE</div>
    <div class="theme-box" onclick="setTheme('black')">BLACK</div>
    <p id="region-label" data-i18n="updateRegionLabel">Update Region:</p>
    <select id="s-region-select" onchange="updateUserRegion(this.value)"></select>
</div>

<div class="main-content">
    <div class="glass-card">
        <h2 id="main-title" data-i18n="mainTitle" style="text-align:center; color:#00d4ff;">MITA INVESTMENT</h2>
        <h3 id="deposit-title" data-i18n="depositTitle">MAKE A DEPOSIT</h3>
        <div style="display:flex; justify-content:center; gap:20px;">
            <div><img id="m-mtn" src="https://upload.wikimedia.org/wikipedia/commons/a/af/MTN_Logo.svg" class="logo-indicator" style="height:45px;"><div>MTN</div></div>
            <div><img id="m-ora" src="https://upload.wikimedia.org/wikipedia/commons/c/c8/Orange_logo.svg" class="logo-indicator" style="height:45px;"><div>ORANGE</div></div>
        </div>
        <div class="phone-number-wrapper"><div class="phone-prefix">+237</div><input type="tel" id="m-phone" class="phone-with-prefix" maxlength="9" placeholder="Phone Number" data-i18n-placeholder="phoneNumberPlaceholder" oninput="detectNetwork(this.value, 'm-mtn', 'm-ora')"></div>
        <div class="plan-container"><div id="btn-std-plan" class="plan-box active" onclick="setPlan('std')">STANDARD</div><div id="btn-vip-plan" class="plan-box" onclick="setPlan('vip')">VIP</div></div>
        <div class="price-scroller"><div class="arrow-btn" onclick="scrollPrice(-1)"><i class="fa fa-chevron-down"></i></div><div class="price-display" id="p-display">3,000 FCFA</div><div class="arrow-btn" onclick="scrollPrice(1)"><i class="fa fa-chevron-up"></i></div></div>
        <button class="btn-deposit" id="deposit-btn" data-i18n="depositNow" onclick="makeDeposit()">DEPOSIT NOW</button>
        <div class="withdrawable-amount" onclick="document.getElementById('w-amt').focus()"><div id="withdrawable-label" data-i18n="withdrawableAmount">WITHDRAWABLE AMOUNT</div><div id="withdrawable-amount" style="font-size:32px; font-weight:bold;">0 FCFA</div></div>
        <div class="bonus-box" id="bonus-claim-box" onclick="claimBonus()"><div><i class="fa fa-gift"></i></div><div id="total-bonuses-label" data-i18n="totalBonuses">TOTAL BONUSES</div><div id="bonus-amount-display" style="font-size:28px; font-weight:bold;">0 FCFA</div><div id="bonus-countdown" class="bonus-countdown"></div></div>
        <h3 id="active-investments-title" data-i18n="activeInvestments">ACTIVE INVESTMENTS</h3>
        <div class="deposit-table-container"><table id="deposit-table"><thead><tr><th data-i18n="thIndex">#</th><th data-i18n="thDate">DATE</th><th data-i18n="thAmount">AMOUNT</th><th data-i18n="thPlan">PLAN</th><th data-i18n="thDaily">DAILY</th><th data-i18n="thEarned">EARNED</th><th data-i18n="thDays">DAYS</th><th data-i18n="thBonus">BONUS</th><th data-i18n="thStatus">STATUS</th></tr></thead><tbody id="table-body"><tr><td colspan="9">No active investments</td></tr></tbody></table></div>
    </div>
</div>

<div class="footer">
    <div onclick="openSidebar('menu')"><i class="fa fa-bars"></i><br><small id="footer-menu" data-i18n="menuTitle">Menu</small></div>
    <div class="home-circle" onclick="location.reload()"><i class="fa fa-home"></i></div>
    <div onclick="openSidebar('bookings')"><i class="fa fa-list"></i><br><small id="footer-tables" data-i18n="tablesLabel">Tables</small></div>
    <div onclick="openSidebar('profile')"><i class="fa fa-user"></i><br><small id="footer-profile" data-i18n="profileTitle">Profile</small></div>
</div>

<script>
    let plan = 'std', pIdx = 0, userData = null, timerInterval = null, dailyInterval = null, bonusInterval = null;
    const CURRENT_UID = '{{ safe_uid }}';

    const plans = {
        std: {3000:{daily:750,days:15,bonus:1000,bonusDays:5},5000:{daily:1250,days:15,bonus:1667,bonusDays:5},10000:{daily:2500,days:15,bonus:3333,bonusDays:5},30000:{daily:7500,days:15,bonus:10000,bonusDays:5},50000:{daily:12500,days:15,bonus:16667,bonusDays:5},70000:{daily:17500,days:15,bonus:23333,bonusDays:5}},
        vip: {100000:{daily:25000,days:30,bonus:33333,bonusDays:15},300000:{daily:75000,days:30,bonus:100000,bonusDays:15},500000:{daily:125000,days:30,bonus:166667,bonusDays:15},750000:{daily:187500,days:30,bonus:250000,bonusDays:15},1000000:{daily:250000,days:30,bonus:333333,bonusDays:15},1500000:{daily:375000,days:30,bonus:500000,bonusDays:15}}
    };
    const prices = {std:["3,000","5,000","10,000","30,000","50,000","70,000"], vip:["100,000","300,000","500,000","750,000","1,000,000","1,500,000"]};
    const regionsEn = ["Adamawa","Central","East","Far North","Littoral","North","North West","South","South West","West"];
    const regionsFr = ["Adamaoua","Centre","Est","Extreme-Nord","Littoral","Nord","Nord-Ouest","Sud","Sud-Ouest","Ouest"];
    const translations = {
        en: {
            searchPlaceholder: '🔍 Search...',
            menuTitle: 'Menu',
            transactionHistory: 'Transaction History',
            securityCenter: 'Security Center',
            settings: 'Settings',
            claimBonus: 'CLAIM BONUS',
            profileTitle: 'Profile',
            usernameLabel: 'Username:',
            genderLabel: 'Gender:',
            phoneLabel: 'Phone:',
            gmailLabel: 'Gmail:',
            yearLabel: 'Year:',
            regionLabel: 'Region:',
            withdrawableLabel: 'Withdrawable:',
            earnedLabel: 'Total Earned:',
            bonusesLabel: 'Bonuses:',
            withdrawalRequestTitle: 'Withdrawal Request',
            withdrawNote: '💰 Minimum: 1000 FCFA | 🎁 Bonus required to withdraw!',
            amountPlaceholder: 'Amount',
            withdrawBtn: 'WITHDRAW',
            logoutBtn: 'LOGOUT',
            changePasswordTitle: 'Change Password',
            currentPasswordPlaceholder: 'Current Password',
            newPasswordPlaceholder: 'New Password',
            confirmPasswordPlaceholder: 'Confirm Password',
            updatePasswordBtn: 'Update Password',
            investmentTables: 'INVESTMENT TABLES',
            standardPlanTitle: 'STANDARD PLAN (15 Days)',
            vipPlanTitle: 'VIP PLAN (30 Days)',
            amountHeader: 'Amount',
            dailyHeader: 'Daily (25%)',
            bonusHeader: 'Bonus',
            settingsTitle: 'SETTINGS',
            languageLabel: 'Language:',
            themeLabel: 'Theme:',
            updateRegionLabel: 'Update Region:',
            mainTitle: 'MITA INVESTMENT',
            depositTitle: 'MAKE A DEPOSIT',
            phoneNumberPlaceholder: 'Phone Number',
            depositNow: 'DEPOSIT NOW',
            withdrawableAmount: 'WITHDRAWABLE AMOUNT',
            totalBonuses: 'TOTAL BONUSES',
            activeInvestments: 'ACTIVE INVESTMENTS',
            thIndex: '#',
            thDate: 'DATE',
            thAmount: 'AMOUNT',
            thPlan: 'PLAN',
            thDaily: 'DAILY',
            thEarned: 'EARNED',
            thDays: 'DAYS',
            thBonus: 'BONUS',
            thStatus: 'STATUS',
            noActiveInvestments: 'No active investments',
            completed: 'COMPLETED',
            active: 'Active',
            shareTitle: 'SHARE & EARN',
            claimed: 'Claimed',
            ready: 'Ready!',
            waiting: 'Waiting',
            tablesLabel: 'Tables',
            depositFirst: 'Please deposit money first!',
            bonusNotReady: 'Bonus not yet available!',
            bonusAlreadyClaimed: 'Bonus has already been claimed!'
        },
        fr: {
            searchPlaceholder: '🔍 Recherche...',
            menuTitle: 'Menu',
            transactionHistory: 'Historique des transactions',
            securityCenter: 'Centre de sécurité',
            settings: 'Paramètres',
            claimBonus: 'RÉCLAMER BONUS',
            profileTitle: 'Profil',
            usernameLabel: "Nom d'utilisateur:",
            genderLabel: 'Sexe:',
            phoneLabel: 'Téléphone:',
            gmailLabel: 'Gmail:',
            yearLabel: 'Année:',
            regionLabel: 'Région:',
            withdrawableLabel: 'Retirable:',
            earnedLabel: 'Total gagné:',
            bonusesLabel: 'Bonus:',
            withdrawalRequestTitle: 'Demande de retrait',
            withdrawNote: '💰 Minimum : 1000 FCFA | 🎁 Bonus requis pour retirer !',
            amountPlaceholder: 'Montant',
            withdrawBtn: 'RETIRER',
            logoutBtn: 'DÉCONNEXION',
            changePasswordTitle: 'Changer le mot de passe',
            currentPasswordPlaceholder: 'Mot de passe actuel',
            newPasswordPlaceholder: 'Nouveau mot de passe',
            confirmPasswordPlaceholder: 'Confirmer le mot de passe',
            updatePasswordBtn: 'Mettre à jour',
            investmentTables: "TABLEAUX D'INVESTISSEMENT",
            standardPlanTitle: 'PLAN STANDARD (15 Jours)',
            vipPlanTitle: 'PLAN VIP (30 Jours)',
            amountHeader: 'Montant',
            dailyHeader: 'Quotidien (25%)',
            bonusHeader: 'Bonus',
            settingsTitle: 'PARAMÈTRES',
            languageLabel: 'Langue:',
            themeLabel: 'Thème:',
            updateRegionLabel: 'Mettre à jour la région :',
            mainTitle: 'INVESTISSEMENT MITA',
            depositTitle: 'FAIRE UN DÉPÔT',
            phoneNumberPlaceholder: 'Numéro de téléphone',
            depositNow: 'DÉPOSER MAINTENANT',
            withdrawableAmount: 'MONTANT RETIRABLE',
            totalBonuses: 'TOTAL BONUS',
            activeInvestments: 'INVESTISSEMENTS ACTIFS',
            thIndex: '#',
            thDate: 'DATE',
            thAmount: 'MONTANT',
            thPlan: 'PLAN',
            thDaily: 'QUOTIDIEN',
            thEarned: 'GAGNÉ',
            thDays: 'JOURS',
            thBonus: 'BONUS',
            thStatus: 'STATUT',
            noActiveInvestments: 'Aucun investissement actif',
            completed: 'TERMINÉ',
            active: 'Actif',
            shareTitle: 'PARTAGER ET GAGNER',
            claimed: 'Réclamé',
            ready: 'Prêt !',
            waiting: 'En attente',
            tablesLabel: 'Tableaux',
            depositFirst: 'Veuillez d\'abord déposer de l\'argent !',
            bonusNotReady: 'Bonus pas encore disponible !',
            bonusAlreadyClaimed: 'Le bonus a déjà été réclamé !'
        }
    };
    
    function translateLanguageStrings(lang) {
        document.querySelectorAll('[data-i18n]').forEach(el => {
            let key = el.dataset.i18n;
            if (translations[lang] && translations[lang][key]) el.textContent = translations[lang][key];
        });
        document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
            let key = el.dataset.i18nPlaceholder;
            if (translations[lang] && translations[lang][key]) el.placeholder = translations[lang][key];
        });
    }
    
    function showTimerInfo() { 
        if(!userData.timerStartTime) return;
        let now = Date.now();
        let lastMaturity = userData.timerStartTime;
        (userData.deposits || []).forEach(d => {
            let p = plans[d.plan]?.[d.amount];
            if(p) { let m = d.depositTime + (p.days * 86400000); if(m > lastMaturity) lastMaturity = m; }
        });
        let e = Math.floor((Math.min(now, lastMaturity) - userData.timerStartTime) / 1000);
        showToast(`Elapsed: ${Math.floor(e/86400)}d ${Math.floor((e%86400)/3600)}h`,'success'); 
    }
    function getTotalInvested() { return (userData.deposits||[]).reduce((s,d)=>s+d.amount,0); }
    function showTotalInvested() { showToast(`Total Invested: ${getTotalInvested().toLocaleString()} FCFA`,'success'); }
    function calculateWithdrawable() {
        let ready = (userData.withdrawableAmount || 0);
        let now = Date.now();
        (userData.deposits || []).forEach(d => {
            let p = plans[d.plan]?.[d.amount];
            if (p) {
                let elapsed = Math.floor((now - d.depositTime) / 86400000);
                if (!d.bonusClaimed && elapsed >= p.bonusDays) ready += p.bonus;
                if (!d.maturedClaimed && elapsed >= p.days) ready += (d.amount + (p.daily * p.days));
            }
        });
        return ready;
    }
    
    async function apiCall(url, method, body) {
        const token = localStorage.getItem('session_token');
        return fetch(url, { method: method || 'GET', headers: { 'Content-Type': 'application/json', 'X-Session-Token': token || '' }, body: body ? JSON.stringify(body) : undefined }).then(r => r.json());
    }

    async function loadUserData() {
        const res = await apiCall('/api/user-data');
        if (!res.success) { window.location.href = '/'; return; }
        userData = { ...res.user, deposits: res.deposits, withdrawals: res.withdrawals };
        // Calculate aggregates from the data
        userData.totalEarned = (res.deposits || []).reduce((s, d) => s + (d.total_earned || 0), 0);
        userData.totalBonusesClaimed = (res.deposits || []).reduce((s, d) => s + (d.bonus_claimed ? (plans[d.plan]?.[d.amount]?.bonus || 0) : 0), 0);
        applyLanguage();
        updateDisplays();
    }
    
    function updateDailyEarnings() {
        if(!userData.deposits) return;
        let now=Date.now();
        for(let d of userData.deposits) {
            let p=plans[d.plan]?.[d.amount];
            if(p) { let days=Math.min(Math.floor((now-d.depositTime)/86400000),p.days); d.totalEarnedSoFar=p.daily*days; }
        }
        updateDisplays();
    }
    
    function updateDisplays() {
        let lang = localStorage.getItem('user_lang') || 'en';
        let now = Date.now();
        let withdrawable=calculateWithdrawable();
        
        let activePrincipal = (userData.deposits || []).reduce((s, d) => {
            let p = plans[d.plan]?.[d.amount];
            if (p && Math.floor((now - d.depositTime) / 86400000) < p.days) return s + d.amount;
            return s;
        }, 0);

        document.getElementById('top-balance').innerHTML = (activePrincipal + withdrawable).toLocaleString()+' FCFA';
        document.getElementById('p-balance-highlight').innerHTML = withdrawable.toLocaleString()+' FCFA';
        document.getElementById('p-earned').innerHTML = (userData.totalEarned||0).toLocaleString()+' FCFA';
        document.getElementById('p-bonus').innerHTML = (userData.totalBonusesClaimed||0).toLocaleString()+' FCFA';
        document.getElementById('withdrawable-amount').innerHTML = withdrawable.toLocaleString()+' FCFA';
        let totalBonus=0;
        for(let d of userData.deposits) {
            if(!d.bonusClaimed) {
                let p=plans[d.plan]?.[d.amount];
                if(p && Math.floor((Date.now()-d.depositTime)/86400000)>=p.bonusDays) totalBonus+=p.bonus;
            }
        }
        document.getElementById('bonus-amount-display').innerHTML = totalBonus.toLocaleString()+' FCFA';
        document.getElementById('bonus-claim-box').classList.toggle('disabled',totalBonus===0);
        // Calculate bonus countdown
        let minReadyTime = Infinity;
        for(let d of userData.deposits) {
            if(!d.bonusClaimed) {
                let p=plans[d.plan]?.[d.amount];
                if(p) {
                    let readyTime = d.depositTime + (p.bonusDays * 86400000);
                    minReadyTime = Math.min(minReadyTime, readyTime);
                }
            }
        }
        let countdownText = '';
        if(totalBonus > 0) {
            countdownText = translations[lang].ready;
        } else if(minReadyTime < Infinity) {
            let remainingMs = minReadyTime - Date.now();
            if(remainingMs <= 0) {
                countdownText = translations[lang].ready;
            } else {
                let days = Math.floor(remainingMs / 86400000);
                let hours = Math.floor((remainingMs % 86400000) / 3600000);
                let mins = Math.floor((remainingMs % 3600000) / 60000);
                let secs = Math.floor((remainingMs % 60000) / 1000);
                countdownText = `${days}d ${hours}h ${mins}m ${secs}s`;
            }
        }
        document.getElementById('bonus-countdown').innerHTML = countdownText;
        let tbody=document.getElementById('table-body');
        tbody.innerHTML='';
        if(userData.deposits.length>0) {
            for(let i=userData.deposits.length-1;i>=0;i--) {
                let d=userData.deposits[i], p=plans[d.plan]?.[d.amount];
                if(p) {
                    let elapsed=Math.floor((Date.now()-d.depositTime)/86400000);
                    let bonusReady=elapsed>=p.bonusDays;
                    let completed=elapsed>=p.days;
                    let bonusStatus = d.bonusClaimed ? translations[lang].claimed : bonusReady ? translations[lang].ready : translations[lang].waiting;
                    let statusText = completed ? translations[lang].completed : translations[lang].active;
                    tbody.innerHTML += `<tr><td>${userData.deposits.length-i}</td><td>${new Date(d.depositTime).toLocaleDateString()}</td><td>${d.amount.toLocaleString()}</td><td>${d.plan.toUpperCase()}</td><td>${p.daily.toLocaleString()}</td><td>${(d.totalEarnedSoFar||0).toLocaleString()}</td><td>${Math.min(elapsed,p.days)}/${p.days}</td><td>${bonusStatus}</td><td>${statusText}</td></tr>`;
                }
            }
        } else tbody.innerHTML=`<tr><td colspan="9">${translations[lang].noActiveInvestments}</td></tr>`;
    }
    
    function updateTimer() {
        if(userData.timerStartTime) {
            let now = Date.now();
            let lastMaturity = userData.timerStartTime;
            let allMatured = (userData.deposits || []).length > 0;
            
            (userData.deposits || []).forEach(d => {
                let p = plans[d.plan]?.[d.amount];
                if(p) {
                    let mTime = d.depositTime + (p.days * 86400000);
                    if(mTime > lastMaturity) lastMaturity = mTime;
                    if(now < mTime) allMatured = false;
                }
            });

            let effectiveNow = (allMatured && userData.deposits.length > 0) ? lastMaturity : now;
            let e = Math.floor((effectiveNow - userData.timerStartTime) / 1000);
            document.getElementById('timer').innerHTML = `${Math.floor(e/86400)}d ${Math.floor((e%86400)/3600).toString().padStart(2,'0')}:${Math.floor((e%3600)/60).toString().padStart(2,'0')}:${(e%60).toString().padStart(2,'0')}`;
        }
    }
    
    function shareTo(platform) {
        const shareLink = window.location.origin + '/?ref=' + CURRENT_UID;
        const text = `Join MITA Investment and earn 25% daily! Use my ID: ${CURRENT_UID}. Register here: `;
        const fullMsg = text + shareLink;

        if (platform === 'whatsapp') {
            window.open(`https://wa.me/?text=${encodeURIComponent(fullMsg)}`, '_blank');
        } else if (platform === 'telegram') {
            window.open(`https://t.me/share/url?url=${encodeURIComponent(shareLink)}&text=${encodeURIComponent(text)}`, '_blank');
        } else {
            // For Instagram, TikTok and others, use native share if available
            if (navigator.share) {
                navigator.share({
                    title: 'MITA Investment',
                    text: text,
                    url: shareLink
                }).catch(err => console.log('Error sharing', err));
            } else {
                navigator.clipboard.writeText(fullMsg);
                showToast('Link copied! Share it on ' + platform, 'success');
            }
        }
    }

    function openSharePanel() {
        closeAll();
        const link = window.location.origin;
        document.getElementById('share-link-text').innerText = link;
        document.getElementById('share-panel').style.display = 'block';
        document.body.style.overflow = 'hidden';
    }

    function closeSharePanel() {
        document.getElementById('share-panel').style.display = 'none';
        document.body.style.overflow = '';
    }

    function copyShareLink() {
        const link = window.location.origin;
        const msg = `🚀 Join MITA Investment Platform and grow your money daily!\n\n💰 Earn 25% daily returns\n🎁 Get bonuses on every investment\n\n👉 Click here to join: ${link}`;
        navigator.clipboard.writeText(msg).then(() => {
            showToast('✅ Link copied!', 'success');
        }).catch(() => {
            // Fallback for older phones
            const ta = document.createElement('textarea');
            ta.value = msg;
            document.body.appendChild(ta);
            ta.select();
            document.execCommand('copy');
            document.body.removeChild(ta);
            showToast('✅ Link copied!', 'success');
        });
    }

    function shareVia(app) {
        const link = window.location.origin;
        const msg = encodeURIComponent(
            `🚀 Join MITA Investment Platform and grow your money daily!\n\n💰 Earn 25% daily returns\n🎁 Get bonuses on every investment\n\n👉 Click here to join: ${link}`
        );

        const urls = {
            whatsapp:  `https://wa.me/?text=${msg}`,
            telegram:  `https://t.me/share/url?url=${encodeURIComponent(link)}&text=${msg}`,
            facebook:  `https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(link)}`,
            sms:       `sms:?body=${msg}`,
            instagram: null,   // Instagram has no direct share URL — copy instead
            tiktok:    null    // TikTok has no direct share URL — copy instead
        };

        if (app === 'instagram') {
            copyShareLink();
            showToast('📋 Link copied — paste it in your Instagram bio or DM!', 'success');
            return;
        }

        if (app === 'tiktok') {
            copyShareLink();
            showToast('📋 Link copied — paste it in your TikTok bio or video!', 'success');
            return;
        }

        if (urls[app]) {
            window.open(urls[app], '_blank');
        }
    }

    async function makeDeposit() {
        let amount=parseInt(prices[plan][pIdx].replace(/,/g,''));
        const res = await apiCall('/api/deposit', 'POST', { amount, plan });
        if(res.success) { showToast('Deposit recorded!','success'); loadUserData(); }
    }
    
    function claimBonus() {
        const lang = localStorage.getItem('user_lang') || 'en';
        if (!userData.deposits || userData.deposits.length === 0) {
            showToast(translations[lang].depositFirst, 'error');
            return;
        }

        let claimed=0; 
        let anyUnclaimed = false; 
        let anyReady = false;

        for(let d of userData.deposits) {
            let p=plans[d.plan]?.[d.amount];
            if(p && !d.bonusClaimed) {
                anyUnclaimed = true;
                if(Math.floor((Date.now()-d.depositTime)/86400000)>=p.bonusDays) { 
                    anyReady = true; 
                    userData.totalBonusesClaimed = (userData.totalBonusesClaimed || 0) + p.bonus; 
                    d.bonusClaimed=true; 
                    claimed+=p.bonus; 
                }
            }
        }

        if(claimed>0) { updateDisplays(); showToast(`🎉 ${claimed.toLocaleString()} FCFA bonus claimed!`,'success'); }
        else if (!anyUnclaimed) showToast(translations[lang].bonusAlreadyClaimed, 'error');
        else if (!anyReady) showToast(translations[lang].bonusNotReady, 'error');
    }
    
    async function withdraw() {
        let amount=parseFloat(document.getElementById('w-amt').value);
        if(!amount||amount<1000) { showToast('Minimum 1000 FCFA','error'); return; }
        if(amount>calculateWithdrawable()) { showToast('Insufficient balance!','error'); return; }
        const res = await apiCall('/api/withdraw', 'POST', { amount });
        if(res.success) { showToast('Withdrawal request sent!','success'); loadUserData(); document.getElementById('w-amt').value=''; }
    }
    
    async function changePassword() {
        let curr=document.getElementById('current-password').value;
        let newp=document.getElementById('new-password').value;
        let conf=document.getElementById('confirm-password').value;
        if(newp.length<4) { showToast('Password min 4 chars','error'); return; }
        const res = await apiCall('/api/change-password', 'POST', { current_password: curr, new_password: newp });
        if(res.success) { showToast('Password updated!','success'); closeAll(); } else showToast('Wrong current password','error');
    }
    
    function showHistory() {
        let all=[];
        (userData.deposits||[]).forEach(d=>all.push({type:'DEPOSIT',amount:d.amount,date:new Date(d.depositTime).toLocaleString(),plan:d.plan}));
        (userData.withdrawals||[]).forEach(w=>all.push({type:'WITHDRAWAL',amount:w.amount,date:new Date(w.date).toLocaleString()}));
        all.sort((a,b)=>new Date(b.date)-new Date(a.date));
        let html='<div style="padding:20px;"><h3>Transaction History</h3><hr>';
        let totalDep=all.filter(t=>t.type==='DEPOSIT').reduce((s,t)=>s+t.amount,0);
        let totalWit=all.filter(t=>t.type==='WITHDRAWAL').reduce((s,t)=>s+t.amount,0);
        html+=`<div style="background:rgba(0,212,255,0.1);padding:15px;border-radius:15px;margin-bottom:20px;"><div>Total Deposits: ${totalDep.toLocaleString()} FCFA</div><div>Total Withdrawals: ${totalWit.toLocaleString()} FCFA</div></div>`;
        all.forEach(t=>{html+=`<div style="background:rgba(255,255,255,0.08);padding:12px;margin:10px 0;border-left:4px solid ${t.type==='DEPOSIT'?'#00d4ff':'#ff9800'}"><strong>${t.type}</strong> ${t.amount.toLocaleString()} FCFA<br><small>${t.date}</small></div>`;});
        html+='</div>';
        let modal=document.createElement('div');
        modal.style.cssText='position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.95);z-index:2000;display:flex;align-items:center;justify-content:center;';
        modal.innerHTML=`<div style="background:#0a1f2d;padding:30px;border-radius:30px;max-width:500px;width:90%;max-height:80vh;overflow-y:auto;"><div style="text-align:right;cursor:pointer;" onclick="this.parentElement.parentElement.remove()"><i class="fa fa-times-circle" style="font-size:28px;color:#ff6b6b;"></i></div>${html}</div>`;
        document.body.appendChild(modal);
    }
    
    function setPlan(p) { plan=p; pIdx=0; document.getElementById('btn-std-plan').classList.toggle('active',p==='std'); document.getElementById('btn-vip-plan').classList.toggle('active',p==='vip'); document.getElementById('p-display').innerText=prices[p][0]+' FCFA'; showToast(`${p.toUpperCase()} plan selected`,'success'); }
    function scrollPrice(dir) { pIdx+=dir; if(pIdx<0) pIdx=0; if(pIdx>=prices[plan].length) pIdx=prices[plan].length-1; document.getElementById('p-display').innerText=prices[plan][pIdx]+' FCFA'; }
    function detectNetwork(v,mtnId,oraId) { let m=document.getElementById(mtnId), o=document.getElementById(oraId); if(!m||!o) return; m.classList.remove('logo-active'); o.classList.remove('logo-active'); let pre=v.substring(0,3); let mtn=['650','651','652','653','654','670','671','672','673','674','675','676','677','678','679','680','681','682','683']; let ora=['655','656','657','658','659','690','691','692','693','694','695','696','697','698','699','640','686','687','688','689']; if(mtn.includes(pre)) m.classList.add('logo-active'); else if(ora.includes(pre)) o.classList.add('logo-active'); }
    function openSidebar(id) { closeAll(); if(id==='menu') document.getElementById('menu-sidebar').style.left='0px'; else if(id==='profile') document.getElementById('profile-sidebar').style.right='0px'; else if(id==='bookings') document.getElementById('bookings-sidebar').style.right='0px'; else if(id==='settings') document.getElementById('settings-page').style.right='0px'; else if(id==='security') document.getElementById('security-center').style.right='0px'; }
    function closeAll() {
        let menu = document.getElementById('menu-sidebar');
        let profile = document.getElementById('profile-sidebar');
        let bookings = document.getElementById('bookings-sidebar');
        let settings = document.getElementById('settings-page');
        let security = document.getElementById('security-center');
        if (menu) { menu.style.left = '-380px'; menu.style.right = ''; }
        if (profile) { profile.style.right = '-380px'; profile.style.left = ''; }
        if (bookings) { bookings.style.right = '-100%'; bookings.style.left = ''; }
        if (settings) { settings.style.right = '-100%'; settings.style.left = ''; }
        if (security) { security.style.right = '-100%'; security.style.left = ''; }
    }
    
    function setLang(lang) {
        localStorage.setItem('user_lang', lang);
        applyLanguage();
        updateLanguageButtons(lang);
        showToast(`Language: ${lang.toUpperCase()}`, 'success');
    }
    
    function setTheme(theme) {
        document.body.classList.remove('standard-theme', 'white-theme', 'black-theme');
        document.body.classList.add(theme + '-theme');
        localStorage.setItem('theme', theme);
        updateThemeButtons(theme);
        showToast(`${theme.charAt(0).toUpperCase() + theme.slice(1)} theme applied`, 'success');
    }
    
    function loadTheme() {
        let t = localStorage.getItem('theme') || 'standard';
        setTheme(t);
    }
    
    function updateThemeButtons(activeTheme) {
        document.querySelectorAll('.theme-box').forEach(el => {
            el.classList.toggle('active', el.innerText.toLowerCase() === activeTheme);
        });
    }
    
    function updateLanguageButtons(activeLang) {
        document.querySelectorAll('.lang-box').forEach(el => {
            el.classList.toggle('active', el.innerText.toLowerCase().includes(activeLang));
        });
    }
    
    function applyLanguage() {
        let lang = localStorage.getItem('user_lang') || 'en';
        translateLanguageStrings(lang);
        if(!userData) return;
        document.getElementById('p-uid-display').innerText = userData.uid || 'N/A';
        document.getElementById('p-username-display').innerText = userData.username;
        document.getElementById('p-gender-display').innerText = userData.gender === 'male' ? (lang === 'en' ? 'Male' : 'Homme') : (lang === 'en' ? 'Female' : 'Femme');
        document.getElementById('p-phone-display').innerText = userData.phone || 'N/A';
        document.getElementById('p-gmail-display').innerText = userData.gmail || 'N/A';
        document.getElementById('p-year-display').innerText = userData.year || 'N/A';
        document.getElementById('p-region-display').innerText = userData.region || 'N/A';

        let sel = document.getElementById('s-region-select');
        if (sel) {
            sel.innerHTML = '';
            (lang === 'en' ? regionsEn : regionsFr).forEach(r => {
                let o = document.createElement('option');
                o.value = r;
                o.innerHTML = r;
                if (r === userData.region) o.selected = true;
                sel.appendChild(o);
            });
        }

        updateLanguageButtons(lang);
    }
    
    function updateUserRegion(val) {
        if (!val) return;
        loadUserData();
        applyLanguage();
        showToast('Region updated!', 'success');
    }
    
    let searchTimeout;
    function handleSearch(val) {
        if (searchTimeout) clearTimeout(searchTimeout);
        searchTimeout = setTimeout(() => {
            let v = val.toLowerCase().trim();
            document.querySelectorAll('.highlight-item').forEach(el => el.classList.remove('highlight-item'));
            let rows = Array.from(document.querySelectorAll('#table-body tr'));
            let noResultsRow = document.getElementById('no-results-row');
            if (noResultsRow) noResultsRow.remove();

            if (!v) {
                rows.forEach(row => row.style.display = '');
                closeAll();
                return;
            }

            let tableMatched = false;
            rows.forEach(row => {
                let text = row.innerText.toLowerCase();
                let matched = text.includes(v);
                row.style.display = matched ? '' : 'none';
                if (matched) {
                    row.classList.add('highlight-item');
                    tableMatched = true;
                } else {
                    row.classList.remove('highlight-item');
                }
            });

            if (!tableMatched && rows.length > 0) {
                let noData = document.createElement('tr');
                noData.id = 'no-results-row';
                noData.innerHTML = `<td colspan="10" style="text-align:center; padding:20px;">No results found for "${val}"</td>`;
                document.getElementById('table-body').appendChild(noData);
            }

            let sidebarMatched = false;
            const sidebarMap = [
                { id: 'settings', el: document.getElementById('settings-page') },
                { id: 'security', el: document.getElementById('security-center') },
                { id: 'profile', el: document.getElementById('profile-sidebar') },
                { id: 'menu', el: document.getElementById('menu-sidebar') },
                { id: 'bookings', el: document.getElementById('bookings-sidebar') }
            ];

            sidebarMap.forEach(item => {
                if (!sidebarMatched && item.el && item.el.innerText.toLowerCase().includes(v)) {
                    openSidebar(item.id);
                    sidebarMatched = true;
                }
            });

            if (!sidebarMatched) {
                closeAll();
            }

            document.querySelectorAll('.side-item, .footer > div, .btn-deposit, .btn-withdraw, .bonus-box, .withdrawable-amount').forEach(el => {
                if (el.innerText.toLowerCase().includes(v)) {
                    el.classList.add('highlight-item');
                    el.scrollIntoView({ behavior: 'smooth', block: 'center' });
                } else {
                    el.classList.remove('highlight-item');
                }
            });
        }, 100);
    }
    
    window.onload = function() {
        closeAll();
        loadUserData();
        loadTheme();
        if(dailyInterval) clearInterval(dailyInterval);
        dailyInterval=setInterval(updateDailyEarnings,3600000);
        updateDailyEarnings();
        if(bonusInterval) clearInterval(bonusInterval);
        bonusInterval=setInterval(()=>{ updateDisplays(); },1000);
        if(userData.timerStartTime) { timerInterval=setInterval(updateTimer,1000); updateTimer(); }
        
        // Check for ready bonuses on login/load
        let hasReadyBonus = false;
        for(let d of userData.deposits) {
            let p = plans[d.plan]?.[d.amount];
            if(p && !d.bonusClaimed && Math.floor((Date.now()-d.depositTime)/86400000) >= p.bonusDays) {
                hasReadyBonus = true;
                break;
            }
        }
        if(hasReadyBonus) {
            setTimeout(() => showToast('🎁 You have a bonus ready to be claimed!', 'success'), 2000);
        }
        showToast('Welcome back!','success');
    };
</script>

<!-- SHARE PANEL -->
<div id="share-panel" style="display:none; position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(0,0,0,0.92); z-index:9999; overflow-y:auto; padding: 20px;">
    <div style="max-width:500px; margin:0 auto; padding-top:60px;">
        
        <!-- Header -->
        <div style="text-align:center; margin-bottom:30px;">
            <div style="font-size:50px; margin-bottom:10px;">🔗</div>
            <h2 style="color:#00d4ff; font-size:24px; font-weight:800;">SHARE & INVITE</h2>
            <p style="color:rgba(255,255,255,0.6); font-size:14px; margin-top:8px;">Invite friends to join MITA Investment Platform</p>
        </div>

        <!-- Link box -->
        <div style="background:rgba(255,255,255,0.08); border:1px solid rgba(0,212,255,0.3); border-radius:20px; padding:18px; margin-bottom:25px; display:flex; align-items:center; gap:12px;">
            <div id="share-link-text" style="flex:1; font-size:13px; color:#00d4ff; word-break:break-all; font-family:monospace;"></div>
            <button onclick="copyShareLink()" style="background:linear-gradient(135deg,#00d4ff,#0099cc); border:none; border-radius:12px; padding:10px 16px; color:white; cursor:pointer; font-weight:bold; white-space:nowrap; font-size:13px;">
                <i class="fa fa-copy"></i> COPY
            </button>
        </div>

        <!-- Share via label -->
        <p style="color:rgba(255,255,255,0.5); font-size:12px; text-transform:uppercase; letter-spacing:2px; margin-bottom:15px; text-align:center;">Share via</p>

        <!-- App buttons -->
        <div style="display:flex; flex-direction:column; gap:14px;">

            <!-- WhatsApp -->
            <div onclick="shareVia('whatsapp')" style="background:#25D366; border-radius:20px; padding:18px 22px; display:flex; align-items:center; gap:16px; cursor:pointer; transition:all 0.3s; border:2px solid rgba(255,255,255,0.15);" onmouseover="this.style.transform='scale(1.02)'" onmouseout="this.style.transform='scale(1)'">
                <div style="width:48px; height:48px; background:white; border-radius:14px; display:flex; align-items:center; justify-content:center;">
                    <svg width="28" height="28" viewBox="0 0 24 24" fill="#25D366"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/></svg>
                </div>
                <div style="flex:1;">
                    <div style="font-weight:800; font-size:17px; color:white;">WhatsApp</div>
                    <div style="font-size:12px; color:rgba(255,255,255,0.75); margin-top:2px;">Share with contacts & groups</div>
                </div>
                <i class="fa fa-chevron-right" style="color:rgba(255,255,255,0.6);"></i>
            </div>

            <!-- Telegram -->
            <div onclick="shareVia('telegram')" style="background:#0088cc; border-radius:20px; padding:18px 22px; display:flex; align-items:center; gap:16px; cursor:pointer; transition:all 0.3s; border:2px solid rgba(255,255,255,0.15);" onmouseover="this.style.transform='scale(1.02)'" onmouseout="this.style.transform='scale(1)'">
                <div style="width:48px; height:48px; background:white; border-radius:14px; display:flex; align-items:center; justify-content:center;">
                    <svg width="28" height="28" viewBox="0 0 24 24" fill="#0088cc"><path d="M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z"/></svg>
                </div>
                <div style="flex:1;">
                    <div style="font-weight:800; font-size:17px; color:white;">Telegram</div>
                    <div style="font-size:12px; color:rgba(255,255,255,0.75); margin-top:2px;">Share to chats & channels</div>
                </div>
                <i class="fa fa-chevron-right" style="color:rgba(255,255,255,0.6);"></i>
            </div>

            <!-- Instagram -->
            <div onclick="shareVia('instagram')" style="background:linear-gradient(135deg,#833ab4,#fd1d1d,#fcb045); border-radius:20px; padding:18px 22px; display:flex; align-items:center; gap:16px; cursor:pointer; transition:all 0.3s; border:2px solid rgba(255,255,255,0.15);" onmouseover="this.style.transform='scale(1.02)'" onmouseout="this.style.transform='scale(1)'">
                <div style="width:48px; height:48px; background:white; border-radius:14px; display:flex; align-items:center; justify-content:center;">
                    <svg width="28" height="28" viewBox="0 0 24 24" fill="url(#ig)">
                        <defs><linearGradient id="ig" x1="0%" y1="100%" x2="100%" y2="0%"><stop offset="0%" style="stop-color:#fcb045"/><stop offset="50%" style="stop-color:#fd1d1d"/><stop offset="100%" style="stop-color:#833ab4"/></linearGradient></defs>
                        <path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zM12 0C8.741 0 8.333.014 7.053.072 2.695.272.273 2.69.073 7.052.014 8.333 0 8.741 0 12c0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98C8.333 23.986 8.741 24 12 24c3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98C15.668.014 15.259 0 12 0zm0 5.838a6.162 6.162 0 100 12.324 6.162 6.162 0 000-12.324zM12 16a4 4 0 110-8 4 4 0 010 8zm6.406-11.845a1.44 1.44 0 100 2.881 1.44 1.44 0 000-2.881z"/>
                    </svg>
                </div>
                <div style="flex:1;">
                    <div style="font-weight:800; font-size:17px; color:white;">Instagram</div>
                    <div style="font-size:12px; color:rgba(255,255,255,0.75); margin-top:2px;">Copy link — paste in bio or DM</div>
                </div>
                <i class="fa fa-chevron-right" style="color:rgba(255,255,255,0.6);"></i>
            </div>

            <!-- TikTok -->
            <div onclick="shareVia('tiktok')" style="background:#010101; border-radius:20px; padding:18px 22px; display:flex; align-items:center; gap:16px; cursor:pointer; transition:all 0.3s; border:2px solid rgba(255,255,255,0.15);" onmouseover="this.style.transform='scale(1.02)'" onmouseout="this.style.transform='scale(1)'">
                <div style="width:48px; height:48px; background:white; border-radius:14px; display:flex; align-items:center; justify-content:center;">
                    <svg width="26" height="26" viewBox="0 0 24 24"><path d="M19.59 6.69a4.83 4.83 0 01-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 01-2.88 2.5 2.89 2.89 0 01-2.89-2.89 2.89 2.89 0 012.89-2.89c.28 0 .54.04.79.1V9.01a6.33 6.33 0 00-.79-.05 6.34 6.34 0 00-6.34 6.34 6.34 6.34 0 006.34 6.34 6.34 6.34 0 006.33-6.34V8.69a8.18 8.18 0 004.78 1.52V6.76a4.85 4.85 0 01-1.01-.07z" fill="#010101"/><path d="M19.59 6.69a4.83 4.83 0 01-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 01-2.88 2.5 2.89 2.89 0 01-2.89-2.89 2.89 2.89 0 012.89-2.89c.28 0 .54.04.79.1V9.01a6.33 6.33 0 00-.79-.05 6.34 6.34 0 00-6.34 6.34 6.34 6.34 0 006.34 6.34 6.34 6.34 0 006.33-6.34V8.69a8.18 8.18 0 004.78 1.52V6.76a4.85 4.85 0 01-1.01-.07z" fill="#69C9D0" opacity="0.5"/></svg>
                </div>
                <div style="flex:1;">
                    <div style="font-weight:800; font-size:17px; color:white;">TikTok</div>
                    <div style="font-size:12px; color:rgba(255,255,255,0.75); margin-top:2px;">Copy link — paste in bio or video</div>
                </div>
                <i class="fa fa-chevron-right" style="color:rgba(255,255,255,0.6);"></i>
            </div>

            <!-- Facebook -->
            <div onclick="shareVia('facebook')" style="background:#1877F2; border-radius:20px; padding:18px 22px; display:flex; align-items:center; gap:16px; cursor:pointer; transition:all 0.3s; border:2px solid rgba(255,255,255,0.15);" onmouseover="this.style.transform='scale(1.02)'" onmouseout="this.style.transform='scale(1)'">
                <div style="width:48px; height:48px; background:white; border-radius:14px; display:flex; align-items:center; justify-content:center;">
                    <svg width="28" height="28" viewBox="0 0 24 24" fill="#1877F2"><path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/></svg>
                </div>
                <div style="flex:1;">
                    <div style="font-weight:800; font-size:17px; color:white;">Facebook</div>
                    <div style="font-size:12px; color:rgba(255,255,255,0.75); margin-top:2px;">Share to timeline or groups</div>
                </div>
                <i class="fa fa-chevron-right" style="color:rgba(255,255,255,0.6);"></i>
            </div>

            <!-- SMS -->
            <div onclick="shareVia('sms')" style="background:linear-gradient(135deg,#43e97b,#38f9d7); border-radius:20px; padding:18px 22px; display:flex; align-items:center; gap:16px; cursor:pointer; transition:all 0.3s; border:2px solid rgba(255,255,255,0.15);" onmouseover="this.style.transform='scale(1.02)'" onmouseout="this.style.transform='scale(1)'">
                <div style="width:48px; height:48px; background:white; border-radius:14px; display:flex; align-items:center; justify-content:center;">
                    <i class="fa fa-sms" style="font-size:24px; color:#43e97b;"></i>
                </div>
                <div style="flex:1;">
                    <div style="font-weight:800; font-size:17px; color:white;">SMS / Text</div>
                    <div style="font-size:12px; color:rgba(255,255,255,0.75); margin-top:2px;">Send link via text message</div>
                </div>
                <i class="fa fa-chevron-right" style="color:rgba(255,255,255,0.6);"></i>
            </div>

        </div>

        <!-- Close button -->
        <button onclick="closeSharePanel()" style="width:100%; margin-top:25px; margin-bottom:40px; padding:16px; background:rgba(255,255,255,0.08); border:1px solid rgba(255,255,255,0.15); border-radius:20px; color:white; font-size:16px; font-weight:bold; cursor:pointer;">
            <i class="fa fa-times"></i> CLOSE
        </button>

    </div>
</div>
</body>
</html>""", safe_uid=safe_uid, logo_url=logo_url)

# ============================================================================
# ADMIN ROUTES
# ============================================================================

@app.route("/admin/verify-code", methods=['POST'])
def admin_verify_code():
    try:
        data = request.get_json()
        if data.get('code') == ADMIN_CODE:
            session['admin_logged_in'] = True
            return jsonify({'success': True})
        return jsonify({'success': False})
    except:
        return jsonify({'success': False})

@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get('admin_logged_in'):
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
    app.run(host='0.0.0.0', port=18080, debug=True)
