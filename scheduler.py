import os, json, sqlite3, time
from datetime import date
from services.gmail_service import GmailService
from services.outlook_service import OutlookService

BASE = os.path.abspath(os.path.dirname(__file__))
CONFIG_PATH = os.path.join(BASE, 'config.json')
DB = os.path.join(BASE, 'warmup_tracking.db')

def init_db():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS sent (id INTEGER PRIMARY KEY, account TEXT, email TEXT UNIQUE, sent_date TEXT)''')
    conn.commit(); conn.close()
init_db()

def load_config():
    if not os.path.exists(CONFIG_PATH):
        raise FileNotFoundError('config.json not found. Copy config.example.json -> config.json and edit.')
    with open(CONFIG_PATH,'r') as f:
        return json.load(f)

def read_contacts(path):
    rows = []
    if not os.path.exists(path):
        return rows
    import csv
    with open(path,newline='',encoding='utf-8') as f:
        r = csv.DictReader(f)
        for row in r:
            email = row.get('email') or row.get('Email')
            name = row.get('name') or row.get('Name') or ''
            if email:
                rows.append({'email': email.strip(), 'name': name.strip()})
    return rows

def already_sent(account, email):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute('SELECT 1 FROM sent WHERE account=? AND email=?', (account, email))
    r = cur.fetchone()
    conn.close()
    return bool(r)

def mark_sent(account, email):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute('INSERT OR REPLACE INTO sent (account,email,sent_date) VALUES (?,?,DATE(\'now\'))', (account,email))
    conn.commit(); conn.close()

def compute_daily_quota(cfg, account_name):
    g = cfg.get('global',{})
    base = g.get('daily_base_quota', 10)
    growth = g.get('daily_growth_percent', 50)
    maxq = g.get('max_daily_quota', 500)
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute('SELECT MIN(sent_date) FROM sent WHERE account=?', (account_name,))
    r = cur.fetchone()
    conn.close()
    if r and r[0]:
        from datetime import datetime
        start = datetime.strptime(r[0], '%Y-%m-%d').date()
        days = (date.today() - start).days + 1
        quota = int(base * ((1 + growth/100) ** (days-1)))
        return min(quota, maxq)
    return base

def run_account(cfg, acct):
    provider = acct.get('provider')
    acct_name = acct.get('name')
    contacts_file = acct.get('contacts_file')
    if not contacts_file or not os.path.exists(os.path.join(BASE, contacts_file)):
        print('No contacts for', acct_name); return
    contacts = read_contacts(os.path.join(BASE, contacts_file))
    quota = compute_daily_quota(cfg, acct_name)
    print(f'Account {acct_name} - daily quota: {quota}')
    to_send = []
    for c in contacts:
        if len(to_send) >= quota: break
        if not already_sent(acct_name, c['email']):
            to_send.append(c)
    if not to_send:
        print('Nothing to send for', acct_name); return
    if provider == 'gmail':
        svc = GmailService(acct)
        try:
            svc.authenticate()
        except Exception as e:
            print('Gmail auth may require interactive login:', e)
        for r in to_send:
            try:
                subj = f'Warmup test {date.today().isoformat()}'
                body = f'Hi {r.get("name","")},\nThis is a warmup test. Reply if you want.\n'
                svc.send_message(r['email'], subj, body)
                mark_sent(acct_name, r['email'])
                time.sleep(2)
            except Exception as e:
                print('Send error', e)
        try:
            svc.move_spam_to_inbox(10)
        except Exception:
            pass
    elif provider == 'outlook':
        svc = OutlookService(acct)
        sender = acct.get('sender_email') or acct.get('client_id')
        for r in to_send:
            try:
                subj = f'Warmup test {date.today().isoformat()}'
                body = f'Hi {r.get("name","")},\nThis is a warmup test. Reply if you want.\n'
                svc.send_mail(sender, r['email'], subj, body)
                mark_sent(acct_name, r['email'])
                time.sleep(2)
            except Exception as e:
                print('Send error', e)
        try:
            svc.move_junk_to_inbox(sender, 10)
        except Exception:
            pass
    else:
        print('Unsupported provider', provider)

def run_all():
    cfg = load_config()
    for acct in cfg.get('accounts', []):
        try:
            run_account(cfg, acct)
        except Exception as e:
            print('Account run error', acct.get('name'), e)

def run_account_warmup(cfg, acct):
    run_account(cfg, acct)

if __name__ == '__main__':
    run_all()
