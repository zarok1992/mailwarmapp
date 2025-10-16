from flask import Flask, request, redirect, url_for, render_template_string, flash
import os, json, sqlite3
from services.gmail_service import GmailService
from services.outlook_service import OutlookService
import scheduler as scheduler_module

APP_DIR = os.path.abspath(os.path.dirname(__file__))
CONFIG_PATH = os.path.join(APP_DIR, 'config.json')

app = Flask(__name__)
app.secret_key = 'replace_with_random_secret'

def load_config():
    if not os.path.exists(CONFIG_PATH):
        return {'global':{}, 'accounts':[]}
    with open(CONFIG_PATH,'r') as f:
        return json.load(f)

INDEX_HTML = """
<!doctype html>
<title>Warmup Manager</title>
<h2>Warmup Manager - Accounts</h2>
<p>Use config.json to add accounts. Upload contacts CSV files next to the config or via form below.</p>
<h3>Accounts</h3>
<ul>
{% for a in accounts %}
  <li>{{a.name}} ({{a.provider}}) - <a href='/run/{{a.name}}'>Run now</a></li>
{% endfor %}
</ul>
<hr>
<h3>Upload contacts CSV for an account</h3>
<form method=post enctype=multipart/form-data action='/upload'>
  Account name: <input name='account' required><br>
  CSV file: <input type=file name=file required><br>
  <input type=submit value='Upload'>
</form>
{% with messages = get_flashed_messages() %}
  {% if messages %}
    <ul>{% for m in messages %}<li>{{m}}</li>{% endfor %}</ul>
  {% endif %}
{% endwith %}
"""

@app.route('/')
def index():
    cfg = load_config()
    return render_template_string(INDEX_HTML, accounts=cfg.get('accounts',[]))

@app.route('/upload', methods=['POST'])
def upload():
    acct = request.form.get('account')
    f = request.files.get('file')
    if not acct or not f:
        flash('Missing account or file')
        return redirect(url_for('index'))
    filename = f.filename
    dest = os.path.join(os.path.abspath(os.path.dirname(__file__)), filename)
    f.save(dest)
    cfg = load_config()
    updated = False
    for a in cfg.get('accounts',[]):
        if a.get('name') == acct:
            a['contacts_file'] = filename
            updated = True
    if updated:
        with open(CONFIG_PATH,'w') as fh:
            json.dump(cfg, fh, indent=4)
        flash('Uploaded and linked to account')
    else:
        flash('Uploaded but account not found in config.json')
    return redirect(url_for('index'))

@app.route('/run/<account_name>')
def run_now(account_name):
    cfg = load_config()
    acct = next((a for a in cfg.get('accounts',[]) if a.get('name')==account_name), None)
    if not acct:
        flash('Account not found')
        return redirect(url_for('index'))
    try:
        scheduler_module.run_account_warmup(cfg, acct)
        flash('Warmup run completed (check logs).')
    except Exception as e:
        flash('Error during warmup: ' + str(e))
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
