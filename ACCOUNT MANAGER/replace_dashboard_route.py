from pathlib import Path

file_path = Path(r"c:\Users\MIGUEL\OneDrive\Pictures\account manager\ACCOUNT MANAGER.py")
text = file_path.read_text(encoding='utf-8') # Use the content of ACCOUNT MANAGER.py
start_marker = '@app.route("/dashboard/<uid>")'
end_marker = '# ============================================================================\n# ADMIN ROUTES'
start = text.index(start_marker)
end = text.index(end_marker, start)
new_block = '''@app.route("/dashboard/<uid>")
def dashboard(uid):
    logo_url = get_logo_url()
    safe_uid = uid.replace("'", "\\'").replace('"', '\\"')
    return render_template_string(LAYOUT + """
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@300;400;500;600;700;800&display=swap');

* { font-family: 'Sora', 'Poppins', sans-serif; box-sizing: border-box; }
body { margin:0; background:#050b14; color:#fff; }
button, input, select { font-family:'Sora',sans-serif; }

/* HEADER */
.header {
    position:fixed; top:0; left:0; width:100%; height:70px;
    background:rgba(2,10,24,0.95); backdrop-filter: blur(18px);
    display:flex; justify-content:space-between; align-items:center;
    padding:0 18px; z-index:1000; border-bottom:1px solid rgba(0,212,255,0.14);
}
.header-left { display:flex; align-items:center; gap:12px; }
.avatar-circle {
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
}
.icon-btn.menu { color:#fff; }

/* BODY */
.dash-body {
    padding:90px 16px 90px; min-height:100vh; position:relative; z-index:10;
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
.balance-donut-wrap { width:70px; height:70px; }
.balance-actions { display:flex; flex-wrap:wrap; gap:10px; }
.action-pill { padding:10px 16px; border-radius:999px; font-size:12px; font-weight:700; border:none; cursor:pointer; transition:transform .2s, opacity .2s; }
.action-pill.primary { background:linear-gradient(135deg,#00d4ff,#0099cc); color:#fff; }
.action-pill.orange { background:linear-gradient(135deg,#ff9800,#f57c00); color:#fff; }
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
.mini-card-sub { font-size:10px; color:rgba(255,255,255,0.4); margin-top:6px; }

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

.footer { position:fixed; bottom:0; left:0; width:100%; height:70px; background:rgba(0,0,0,0.96); backdrop-filter:blur(18px); display:flex; justify-content:space-around; align-items:center; z-index:1000; border-top:1px solid rgba(0,212,255,0.18); }
.footer-tab { flex:1; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:3px; color:rgba(255,255,255,0.35); font-size:9px; font-weight:700; letter-spacing:0.06em; cursor:pointer; }
.footer-tab i { font-size:18px; }
.footer-tab.active { color:#00d4ff; }
.footer-tab.home-fab { width:52px; height:52px; border-radius:50%; background:linear-gradient(135deg,#00d4ff,#0099cc); color:#fff; font-size:22px; margin-top:-18px; border:3px solid rgba(0,0,0,0.9); display:flex; align-items:center; justify-content:center; }

.sidebar-overlay { position:fixed; inset:0; background:rgba(0,0,0,0.7); opacity:0; pointer-events:none; transition:opacity .3s; z-index:898; }
.sidebar-overlay.open { opacity:1; pointer-events:all; }
.sidebar { position:fixed; top:0; height:100%; width:100%; max-width:420px; background:linear-gradient(180deg,#050d1a 0%,#020810 100%); transform:translateX(110%); transition:transform .35s cubic-bezier(0.4,0,0.2,1); z-index:900; overflow-y:auto; }
.sidebar.open { transform:translateX(0); }
.sidebar-header { display:flex; align-items:center; justify-content:space-between; padding:48px 20px 20px; border-bottom:1px solid rgba(255,255,255,0.08); background:rgba(0,0,0,0.32); }
.sidebar-title { font-size:18px; font-weight:700; color:#fff; }
.sidebar-close { width:36px; height:36px; border-radius:50%; border:none; background:rgba(255,255,255,0.08); color:#fff; cursor:pointer; display:flex; align-items:center; justify-content:center; }
.sidebar-body { padding:20px; }

.menu-item { display:flex; align-items:center; justify-content:space-between; padding:16px; border-radius:16px; background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.07); margin-bottom:10px; cursor:pointer; transition:all .2s; }
.menu-item:hover { background:rgba(0,212,255,0.08); border-color:rgba(0,212,255,0.18); }
.menu-item-left { display:flex; align-items:center; gap:12px; }
.menu-icon { width:38px; height:38px; border-radius:12px; display:flex; align-items:center; justify-content:center; font-size:16px; color:#00d4ff; background:rgba(0,212,255,0.1); }
.menu-icon.orange { background:rgba(255,152,0,0.12); color:#ff9800; }
.menu-icon.purple { background:rgba(102,126,234,0.12); color:#667eea; }
.menu-icon.green { background:rgba(76,255,145,0.12); color:#4cff91; }
.menu-icon.red { background:rgba(255,100,100,0.12); color:#ff6b6b; }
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
</style>

<div class="sidebar-overlay" id="overlay" onclick="closeAll()"></div>
<div class="header">
    <div class="header-left">
        <div class="avatar-circle" id="hdr-avatar">?</div>
        <div class="greeting-block">
            <div class="good-morning" id="hdr-greeting">Good Morning!</div>
            <div class="username" id="hdr-username">Loading...</div>
            <div id="hdr-clock" style="font-size: 13px; font-weight: 600; margin-top: 5px;">--:--:--</div>
        </div>
    </div>
    <div class="header-right">
        <div class="icon-btn" onclick="openSB('history-sidebar')"><i class="fa fa-bell"></i></div>
        <div class="icon-btn menu" onclick="openSB('menu-sidebar')"><i class="fa fa-bars"></i></div>
    </div>
</div>

<div class="dash-body">
    <div class="balance-card">
        <div class="balance-label">Available Balance</div>
        <div id="bal-display"></div>
        <div class="balance-row">
            <div class="balance-actions">
                <button class="action-pill primary" onclick="openSB('deposit-sidebar')"><i class="fa fa-plus"></i> Top Up</button>
                <button class="action-pill orange" onclick="openWithdraw()">Withdraw</button>
                <button class="action-pill secondary" onclick="openSB('invest-table-sidebar')">Tables</button>
            </div>
            <div class="balance-donut-wrap"><canvas id="balanceDonut"></canvas></div>
        </div>
    </div>

    <div class="section-title">Investment Plans</div>
    <div class="goals-card" id="goals-list">
        <div class="goal-row"><div style="color:rgba(255,255,255,0.35);font-size:13px;padding:10px;">No active investments</div></div>
    </div>

    <div class="two-col">
        <div class="mini-card">
            <div class="mini-card-label">Total Invested</div>
            <div class="mini-card-value" id="perf-invested">0 FCFA</div>
            <div class="mini-card-sub" id="perf-sub">Active funds</div>
        </div>
        <div class="mini-card">
            <div class="mini-card-label">Withdrawable</div>
            <div class="mini-card-value green" id="perf-withdraw">0 FCFA</div>
            <div class="mini-card-sub">Ready to collect</div>
        </div>
    </div>

    <div class="section-title">Recent Activity</div>
    <div class="activity-card" id="activity-list">
        <div class="activity-row"><div style="color:rgba(255,255,255,0.35);font-size:13px;padding:10px;">No recent activity</div></div>
    </div>

    <div class="section-title">My Rewards & Gifts</div>
    <div class="rewards-card">
        <div class="rewards-left">
            <div class="rewards-label">Claimed Rewards</div>
            <div class="rewards-val" id="rwd-claimed">0 FCFA</div>
            <div class="rewards-sub" id="rwd-pct">0% of total</div>
        </div>
        <div class="rewards-right">
            <div class="rewards-label" style="font-size:10px;color:rgba(255,255,255,0.45);">Gift Received</div>
            <div class="gift-val" id="rwd-gift">0 FCFA</div>
            <div class="gift-label">Bonus earnings</div>
            <button class="claim-btn-small" onclick="openSB('bonus-sidebar')"><i class="fa fa-gift"></i> View Bonuses</button>
        </div>
    </div>
</div>

<div class="footer">
    <div class="footer-tab active" onclick="location.reload()"><i class="fa fa-home"></i><span>Home</span></div>
    <div class="footer-tab" onclick="openSB('history-sidebar')"><i class="fa fa-wallet"></i><span>Wallet</span></div>
    <div class="footer-tab home-fab" onclick="openSB('deposit-sidebar')"><i class="fa fa-plus"></i></div>
    <div class="footer-tab" onclick="openSB('bonus-sidebar')"><i class="fa fa-gift"></i><span>Rewards</span></div>
    <div class="footer-tab" onclick="openSB('profile-sidebar')"><i class="fa fa-user"></i><span>Profile</span></div>
</div>

<div class="sidebar" id="menu-sidebar">
    <div class="sidebar-header">
        <span class="sidebar-title"><i class="fa fa-bars" style="color:#00d4ff;margin-right:8px;"></i> Menu</span>
        <button class="sidebar-close" onclick="closeSB('menu-sidebar')"><i class="fa fa-times"></i></button>
    </div>
    <div class="sidebar-body">
        <div class="menu-item" onclick="openSB('history-sidebar');closeSB('menu-sidebar')">
            <div class="menu-item-left"><div class="menu-icon"><i class="fa fa-history"></i></div><div class="menu-text"><div class="mtitle">Transaction History</div><div class="msub">Deposits & withdrawals</div></div></div>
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
        <div class="menu-item" onclick="window.location.href='/'">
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
        <span class="sidebar-title"><i class="fa fa-arrow-circle-up" style="color:#00d4ff;margin-right:8px;"></i> Make a Deposit</span>
        <button class="sidebar-close" onclick="closeSB('deposit-sidebar')"><i class="fa fa-times"></i></button>
    </div>
    <div class="sidebar-body">
        <p style="font-size:12px;color:rgba(255,255,255,0.45);margin-bottom:16px;">Enter your phone number for identification before depositing.</p>
        <div style="font-size:12px;color:rgba(255,255,255,0.5);margin-bottom:6px;font-weight:600;">Your Phone Number</div>
        <div class="phone-row">
            <div class="phone-prefix-new">+237</div>
            <input type="tel" class="phone-input-new" id="dep-phone" maxlength="9" placeholder="6XXXXXXXX" oninput="detectDepNetwork(this.value)">
        </div>
        <div class="network-row">
            <img src="https://upload.wikimedia.org/wikipedia/commons/a/af/MTN_Logo.svg" class="net-logo" id="dep-mtn">
            <img src="https://upload.wikimedia.org/wikipedia/commons/c/c8/Orange_logo.svg" class="net-logo" id="dep-orange">
        </div>
        <div style="font-size:12px;color:rgba(255,255,255,0.5);margin:16px 0 6px;font-weight:600;">Select Plan</div>
        <div class="deposit-plan-row">
            <div class="dep-plan-btn active" id="dp-std" onclick="setDepPlan('std')">STANDARD<div style="font-size:10px;font-weight:400;opacity:0.8;margin-top:4px;">15 Days · 25%/day</div></div>
            <div class="dep-plan-btn" id="dp-vip" onclick="setDepPlan('vip')">VIP<div style="font-size:10px;font-weight:400;opacity:0.8;margin-top:4px;">30 Days · 25%/day</div></div>
        </div>
        <div style="font-size:12px;color:rgba(255,255,255,0.5);margin:8px 0 6px;font-weight:600;">Select Amount</div>
        <div class="price-scroller-new">
            <div class="price-arrow" onclick="depScrollPrice(-1)"><i class="fa fa-chevron-down"></i></div>
            <div class="price-center"><span class="price-display" id="dep-price-display">3,000 FCFA</span><span class="price-sub" id="dep-price-sub">Daily return: 750 FCFA</span></div>
            <div class="price-arrow" onclick="depScrollPrice(1)"><i class="fa fa-chevron-up"></i></div>
        </div>
        <div class="maturity-note"><i class="fa fa-info-circle"></i> Your balance will show as <strong>Balance Pending</strong> until your investment matures.</div>
        <button class="big-btn cyan" onclick="makeDepositNew()"><i class="fa fa-check-circle"></i> Confirm Deposit</button>
        <button class="big-btn secondary" onclick="closeSB('deposit-sidebar')">Cancel</button>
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
        <div style="background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.07);border-radius:16px;padding:14px;margin-bottom:16px;">
            <div style="font-size:11px;font-weight:600;color:rgba(255,255,255,0.5);text-transform:uppercase;letter-spacing:0.08em;margin-bottom:10px;">Tiered Rewards Program</div>
            <div style="display:flex;justify-content:space-evenly;font-size:20px;margin-bottom:8px;">🎁🎁🎁🎀</div>
            <div class="tier-bar-wrap"><div class="tier-bar-fill" id="tier-bar" style="width:0%;"></div></div>
            <div class="tier-row"><span>500</span><span>1000</span><span>2500</span><span>1500<br>Tiered</span></div>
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
        <span class="sidebar-title"><i class="fa fa-table" style="color:#00d4ff;margin-right:8px;"></i> Investment Tables</span>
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
            <h2 style="color:#00d4ff; font-size:24px; font-weight:800;" id="share-invite-title">SHARE & INVITE</h2>
        </div>
        <div style="background:rgba(255,255,255,0.08); border:1px solid rgba(0,212,255,0.3); border-radius:20px; padding:18px; margin-bottom:25px; display:flex; align-items:center; gap:12px;">
            <div id="share-link-text" style="flex:1; font-size:13px; color:#00d4ff; word-break:break-all; font-family:monospace;"></div>
            <button onclick="copyShareLink()" style="background:linear-gradient(135deg,#00d4ff,#0099cc); border:none; border-radius:12px; padding:10px 16px; color:white; cursor:pointer; font-weight:bold; white-space:nowrap; font-size:13px;"><i class="fa fa-copy"></i> COPY</button>
        </div>
        <div style="display:flex; flex-direction:column; gap:14px;">
            <div onclick="shareVia('whatsapp')" style="background:#25D366; border-radius:20px; padding:18px 22px; display:flex; align-items:center; gap:16px; cursor:pointer;"><div style="width:48px;height:48px;background:white;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:24px;">💬</div><div><div style="font-weight:800;font-size:17px;color:white;">WhatsApp</div><div style="font-size:12px;color:rgba(255,255,255,0.75);">Share with contacts & groups</div></div></div>
            <div onclick="shareVia('telegram')" style="background:#0088cc; border-radius:20px; padding:18px 22px; display:flex; align-items:center; gap:16px; cursor:pointer;"><div style="width:48px;height:48px;background:white;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:24px;">✈️</div><div><div style="font-weight:800;font-size:17px;color:white;" id="share-telegram-title">Telegram</div><div style="font-size:12px;color:rgba(255,255,255,0.75);" id="share-telegram-subtitle">Share to chats & channels</div></div></div>
            <div onclick="shareVia('facebook')" style="background:#1877F2; border-radius:20px; padding:18px 22px; display:flex; align-items:center; gap:16px; cursor:pointer;"><div style="width:48px;height:48px;background:white;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:24px;">📘</div><div><div style="font-weight:800;font-size:17px;color:white;" id="share-facebook-title">Facebook</div><div style="font-size:12px;color:rgba(255,255,255,0.75);" id="share-facebook-subtitle">Share a join link</div></div></div>
        </div>
        <button onclick="closeSharePanel()" style="width:100%; margin-top:25px; margin-bottom:40px; padding:16px; background:rgba(255,255,255,0.08); border:1px solid rgba(255,255,255,0.15); border-radius:20px; color:white; font-size:16px; font-weight:bold; cursor:pointer;"><i class="fa fa-times"></i> <span id="share-close-button">CLOSE</span></button>
    </div>
</div>

<script>
const CURRENT_UID = '{{ safe_uid }}';
const plans = {
    std:{3000:{daily:750,days:15,bonus:1000,bonusDays:5},5000:{daily:1250,days:15,bonus:1667,bonusDays:5},10000:{daily:2500,days:15,bonus:3333,bonusDays:5},30000:{daily:7500,days:15,bonus:10000,bonusDays:5},50000:{daily:12500,days:15,bonus:16667,bonusDays:5},70000:{daily:17500,days:15,bonus:23333,bonusDays:5}},
    vip:{100000:{daily:25000,days:30,bonus:33333,bonusDays:15},300000:{daily:75000,days:30,bonus:100000,bonusDays:15},500000:{daily:125000,days:30,bonus:166667,bonusDays:15},750000:{daily:187500,days:30,bonus:250000,bonusDays:15},1000000:{daily:250000,days:30,bonus:333333,bonusDays:15},1500000:{daily:375000,days:30,bonus:500000,bonusDays:15}}
};
const prices = {std:["3,000","5,000","10,000","30,000","50,000","70,000"],vip:["100,000","300,000","500,000","750,000","1,000,000","1,500,000"]};
function greeting(){ let h=getHour(); return h<12?'Good Morning!':h<17?'Good Afternoon!':'Good Evening!'; }
function initials(n){ return n?n.substring(0,2).toUpperCase():'?'; }

async function apiCall(url,method,body){
    const token=localStorage.getItem('session_token');
    const res = await fetch(url,{method:method||'GET',headers:{'Content-Type':'application/json','X-Session-Token':token||''},body:body?JSON.stringify(body):undefined});
    return res.json();
}

function openSB(id){
    document.querySelectorAll('.sidebar').forEach(s=>s.classList.remove('open'));
    document.getElementById(id).classList.add('open');
    document.getElementById('overlay').classList.add('open');
}
function closeSB(id){ document.getElementById(id).classList.remove('open'); document.getElementById('overlay').classList.remove('open'); }
function closeAll(){ document.querySelectorAll('.sidebar').forEach(s=>s.classList.remove('open')); document.getElementById('overlay').classList.remove('open'); }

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
        let p=plans[d.plan]?.[d.amount];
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
        if(p){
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
        el.innerHTML=`<div class="balance-pending-label"><i class="fa fa-clock"></i> Balance Pending</div><div class="balance-amount pending">${pendingTotal.toLocaleString()} FCFA</div><div class="balance-subline">Investment in progress — matures when plan days complete</div>`;
    }
}

function drawDonut(){
    let canvas=document.getElementById('balanceDonut'); if(!canvas) return;
    let ctx=canvas.getContext('2d'); canvas.width=140; canvas.height=140;
    let invested=(userData?.deposits||[]).reduce((s,d)=>s+d.amount,0);
    let withdrawn=(userData?.withdrawals||[]).reduce((s,w)=>s+w.amount,0);
    let total=invested||1; let ratio=Math.min(withdrawn/total,1);
    let cx=70,cy=70,r=55,lw=12;
    ctx.clearRect(0,0,140,140);
    ctx.beginPath(); ctx.arc(cx,cy,r,0,Math.PI*2); ctx.strokeStyle='rgba(255,255,255,0.08)'; ctx.lineWidth=lw; ctx.stroke();
    if(invested>0){ ctx.beginPath(); ctx.arc(cx,cy,r,-Math.PI/2,-Math.PI/2+Math.PI*2*(1-ratio)); ctx.strokeStyle='#00d4ff'; ctx.lineWidth=lw; ctx.lineCap='round'; ctx.stroke(); }
    ctx.fillStyle='#fff'; ctx.font='bold 11px Sora,sans-serif'; ctx.textAlign='center'; ctx.fillText('Total',cx,cy-6);
    ctx.font='bold 9px Sora,sans-serif'; ctx.fillStyle='rgba(255,255,255,0.5)'; ctx.fillText(invested.toLocaleString(),cx,cy+8); ctx.fillText('FCFA',cx,cy+20);
}

function buildGoals(){
    let el=document.getElementById('goals-list'); let deps=userData?.deposits||[];
    if(!deps.length){ el.innerHTML='<div class="goal-row"><div style="color:rgba(255,255,255,0.35);font-size:13px;padding:10px;">No active investments</div></div>'; return; }
    let now=Date.now();
    el.innerHTML=deps.map(d=>{ let p=plans[d.plan]?.[d.amount]; if(!p) return ''; let elapsed=Math.floor((now-d.depositTime)/86400000); let pct=Math.min(Math.round((elapsed/p.days)*100),100); let isVip=d.plan==='vip'; let daysLeft=Math.max(p.days-elapsed,0); return `<div class="goal-row"><div class="goal-icon ${isVip?'vip':'std'}">${isVip?'👑':'📈'}</div><div class="goal-info"><div class="goal-name">${d.plan.toUpperCase()} Plan — ${d.amount.toLocaleString()} FCFA</div><div class="goal-bar-wrap"><div class="goal-bar ${isVip?'vip':''}" style="width:${pct}%;"></div></div><div class="goal-pct">${pct}% complete</div></div><div><div class="goal-amount">+${(p.daily*Math.min(elapsed,p.days)).toLocaleString()}</div><div class="goal-days">${daysLeft>0?daysLeft+'d left':'Matured ✓'}</div></div></div>`; }).join('');
}

function buildActivity(){
    let el=document.getElementById('activity-list'); let all=[];
    (userData?.deposits||[]).forEach(d=>all.push({type:'dep',label:'Investment',sub:d.plan.toUpperCase()+' Plan',amount:d.amount,date:d.depositTime}));
    (userData?.withdrawals||[]).forEach(w=>all.push({type:'wit',label:'Withdrawal',sub:'Funds withdrawn',amount:w.amount,date:w.date}));
    all.sort((a,b)=>b.date-a.date);
    if(!all.length){ el.innerHTML='<div class="activity-row"><div style="color:rgba(255,255,255,0.35);font-size:13px;padding:10px;">No recent activity</div></div>'; return; }
    el.innerHTML=all.slice(0,5).map(a=>`<div class="activity-row"><div class="activity-icon ${a.type}">${a.type==='dep'?'📥':'📤'}</div><div class="activity-info"><div class="activity-name">${a.label}</div><div class="activity-date">${new Date(a.date).toLocaleDateString()}</div></div><div><div class="activity-amount ${a.type==='dep'?'pos':'neg'}">${a.type==='dep'?'+':'-'}${a.amount.toLocaleString()} FCFA</div><div class="activity-sub">${a.sub}</div></div></div>`).join('');
}

function buildRewardsMini(){
    let claimed=(userData?.totalBonusesClaimed||0); let totalInvested=(userData?.deposits||[]).reduce((s,d)=>s+d.amount,0); let pct=totalInvested>0?Math.round((claimed/totalInvested)*100):0;
    document.getElementById('rwd-claimed').innerText=claimed.toLocaleString()+' FCFA';
    document.getElementById('rwd-pct').innerText=pct+'% of invested';
    document.getElementById('rwd-gift').innerText=claimed.toLocaleString()+' FCFA';
}

function buildPerf(){
    let invested=(userData?.deposits||[]).reduce((s,d)=>s+d.amount,0);
    let w=calculateWithdrawable();
    document.getElementById('perf-invested').innerText=invested.toLocaleString()+' FCFA';
    document.getElementById('perf-withdraw').innerText=w.toLocaleString()+' FCFA';
    document.getElementById('perf-sub').innerText=(userData?.deposits||[]).length+' active plan(s)';
}

function buildBonusSidebar(){
    let claimed=(userData?.totalBonusesClaimed||0); let now=Date.now();
    document.getElementById('bon-claimed-val').innerText=claimed.toLocaleString()+' FCFA';
    document.getElementById('bon-gift-val').innerText=claimed.toLocaleString()+' FCFA';
    document.getElementById('bon-gift-date').innerText=claimed>0?'Received':'No bonus yet';
    let tierPct=Math.min((claimed/1500)*100,100);
    document.getElementById('tier-bar').style.width=tierPct+'%';
    let deps=userData?.deposits||[]; let rowsEl=document.getElementById('bonus-dep-rows');
    if(!deps.length){ rowsEl.innerHTML='<div style="color:rgba(255,255,255,0.35);font-size:13px;padding:10px 0;">No investments yet</div>'; }
    else { rowsEl.innerHTML=deps.map(d=>{ let p=plans[d.plan]?.[d.amount]; if(!p) return ''; let elapsed=Math.floor((now-d.depositTime)/86400000); let bonusReady=elapsed>=p.bonusDays && !d.bonusClaimed; let statusClass=d.bonusClaimed?'status-claimed':bonusReady?'status-ready':'status-wait'; let statusText=d.bonusClaimed?'Claimed':bonusReady?'Ready to claim!':'In '+Math.max(p.bonusDays-elapsed,0)+'d'; return `<div class="bonus-deposit-row"><div class="bdr-icon">${d.plan==='vip'?'👑':'🎁'}</div><div class="bdr-info"><div class="bdr-name">${d.plan.toUpperCase()} — ${d.amount.toLocaleString()} FCFA</div><div class="bdr-date">${new Date(d.depositTime).toLocaleDateString()} · ${p.bonusDays}d bonus window</div></div><div class="bdr-right"><div class="bdr-amount" style="color:${d.bonusClaimed?'rgba(255,255,255,0.35)':'#4cff91'};">+${p.bonus.toLocaleString()}</div><div class="bdr-status ${statusClass}">${statusText}</div></div></div>`; }).join(''); }
    let prevEl=document.getElementById('prev-rewards-list');
    let prevItems=(userData?.deposits||[]).filter(d=>d.bonusClaimed).map(d=>{ let p=plans[d.plan]?.[d.amount]; return p?`<div class="prev-reward-row"><div class="prev-reward-icon">🎁</div><div class="prev-reward-info"><div class="prev-reward-title">Bonus Received</div><div class="prev-reward-sub">+${p.bonus.toLocaleString()} FCFA · ${new Date(d.depositTime).toLocaleDateString()}</div></div><div class="prev-reward-amount">+${p.bonus.toLocaleString()}</div></div>`:''; }).join('');
    prevEl.innerHTML=prevItems||'<div class="prev-reward-row"><div style="color:rgba(255,255,255,0.35);font-size:13px;">No history yet</div></div>';
}

function buildHistory(){
    let el=document.getElementById('hist-list'); let all=[];
    (userData?.deposits||[]).forEach(d=>all.push({icon:'📥',label:'Investment',sub:d.plan.toUpperCase()+' Plan',amount:'+'+d.amount.toLocaleString()+' FCFA',date:new Date(d.depositTime).toLocaleString(),color:'#00d4ff'}));
    (userData?.withdrawals||[]).forEach(w=>all.push({icon:'📤',label:'Withdrawal',sub:'Funds withdrawn',amount:'-'+w.amount.toLocaleString()+' FCFA',date:new Date(w.date).toLocaleString(),color:'#ff6b6b'}));
    all.sort((a,b)=>new Date(b.date)-new Date(a.date));
    if(!all.length){ el.innerHTML='<div style="color:rgba(255,255,255,0.35);font-size:13px;">No transactions yet</div>'; return; }
    el.innerHTML=all.map(a=>`<div style="display:flex;align-items:center;gap:12px;padding:14px 0;border-bottom:1px solid rgba(255,255,255,0.06);"><div style="font-size:24px;">${a.icon}</div><div style="flex:1;"><div style="font-size:13px;font-weight:700;color:#fff;">${a.label}</div><div style="font-size:11px;color:rgba(255,255,255,0.38);">${a.date}</div></div><div style="font-size:13px;font-weight:700;color:${a.color};">${a.amount}</div></div>`).join('');
}

function setDepPlan(p){ depPlan=p; depPIdx=0; document.getElementById('dp-std').classList.toggle('active',p==='std'); document.getElementById('dp-vip').classList.toggle('active',p==='vip'); updateDepPrice(); }
function depScrollPrice(dir){ depPIdx+=dir; if(depPIdx<0) depPIdx=0; if(depPIdx>=prices[depPlan].length) depPIdx=prices[depPlan].length-1; updateDepPrice(); }
function updateDepPrice(){ let amt=parseInt(prices[depPlan][depPIdx].replace(/,/g,'')); let p=plans[depPlan][amt]; document.getElementById('dep-price-display').innerText=prices[depPlan][depPIdx]+' FCFA'; document.getElementById('dep-price-sub').innerText='Daily return: '+p.daily.toLocaleString()+' FCFA · '+p.days+' days'; }
function detectDepNetwork(v){ let m=document.getElementById('dep-mtn'), o=document.getElementById('dep-orange'); if(!m||!o) return; m.classList.remove('active'); o.classList.remove('active'); let mtn=['650','651','652','653','654','670','671','672','673','674','675','676','677','678','679','680','681','682','683']; let ora=['655','656','657','658','659','690','691','692','693','694','695','696','697','698','699','640','686','687','688','689']; let pre=v.substring(0,3); if(mtn.includes(pre)) m.classList.add('active'); else if(ora.includes(pre)) o.classList.add('active'); }

async function makeDepositNew(){
    let phone=document.getElementById('dep-phone').value.trim();
    if(!phone || phone.length!==9 || !phone.match(/^[0-9]+$/)){ showToast('Enter your valid 9-digit phone number first','error'); return; }
    if(phone !== (userData?.phone||'').replace(/^\+237/,'')){ showToast('Phone does not match your registered number','error'); return; }
    let amount=parseInt(prices[depPlan][depPIdx].replace(/,/g,''));
    const res=await apiCall('/api/deposit','POST',{amount,plan:depPlan});
    if(res.success){ showToast('Deposit recorded successfully!','success'); closeSB('deposit-sidebar'); document.getElementById('dep-phone').value=''; await loadUserData(); }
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
    const msg = `🚀 Join MITA Investment Platform and grow your money daily!\n\n💰 Earn 25% daily returns\n🎁 Get bonuses on every investment\n\n👉 Click here to join: ${link}`;
    navigator.clipboard.writeText(msg).then(() => { showToast('✅ Link copied!', 'success'); }).catch(() => {
        const ta = document.createElement('textarea'); ta.value = msg; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); document.body.removeChild(ta); showToast('✅ Link copied!', 'success');
    });
}

function shareVia(app){
    const link = window.location.origin;
    const msg = encodeURIComponent(`🚀 Join MITA Investment Platform and grow your money daily!\n\n💰 Earn 25% daily returns\n🎁 Get bonuses on every investment\n\n👉 Click here to join: ${link}`);
    const urls = {
        whatsapp: `https://wa.me/?text=${msg}`,
        telegram: `https://t.me/share/url?url=${encodeURIComponent(link)}&text=${msg}`,
        facebook: `https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(link)}`,
        sms: `sms:?body=${msg}`
    };
    if(app==='instagram' || app==='tiktok'){ copyShareLink(); return; }
    if(urls[app]) window.open(urls[app],'_blank');
}

async function loadUserData(){
    const res=await apiCall('/api/user-data');
    if(!res.success){ window.location.href='/'; return; }
    const deps=(res.deposits||[]).map(d=>({
        ...d,
        depositTime:d.deposit_time,
        bonusClaimed:!!d.bonus_claimed,
        maturedClaimed:!!d.matured_claimed,
        totalEarned:d.total_earned||0
    }));
    userData={...res.user, deposits:deps, withdrawals:res.withdrawals||[]};
    userData.totalBonusesClaimed=deps.reduce((s,d)=>s+(d.bonusClaimed?plans[d.plan]?.[d.amount]?.bonus||0:0),0);
    document.getElementById('hdr-greeting').innerText=greeting();
    document.getElementById('hdr-username').innerText=userData.username||'Investor';
    document.getElementById('hdr-avatar').innerText=initials(userData.username);
    document.getElementById('prof-avatar').innerText=initials(userData.username);
    document.getElementById('prof-name').innerText=userData.username||'—';
    document.getElementById('prof-uid').innerText='UID: '+(userData.uid||'—');
    document.getElementById('pi-phone').innerText=userData.phone||'—';
    document.getElementById('pi-gmail').innerText=userData.gmail||'—';
    document.getElementById('pi-gender').innerText=userData.gender||'—';
    document.getElementById('pi-year').innerText=userData.year||'—';
    document.getElementById('pi-region').innerText=userData.region||'—';
    document.getElementById('pi-invested').innerText=(deps.reduce((s,d)=>s+d.amount,0)).toLocaleString()+' FCFA';
    document.getElementById('pi-earned').innerText=(userData.totalEarned||0).toLocaleString()+' FCFA';
    updateUI();
}

function updateUI(){
    buildBalanceDisplay(); drawDonut(); buildGoals(); buildActivity(); buildRewardsMini(); buildPerf(); buildBonusSidebar(); buildHistory();
}

window.onload = async function(){
    await loadUserData();
    if(userData) updateUI();
};
</script>
""", safe_uid=safe_uid, logo_url=logo_url)
'''
new_text = text[:start] + new_block + text[end:]
file_path.write_text(new_text, encoding='utf-8')
print('Dashboard route replaced successfully.')
