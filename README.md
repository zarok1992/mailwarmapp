# Mail Warmup Manager (Gmail + Outlook) - Safe & Legal

**Important:** Use this tool ONLY with accounts you own and recipients who have given consent.
This package helps *legally* warm up sending accounts using Gmail API (OAuth) and Microsoft Graph.

## What is included
- `app.py` : Flask web interface to add accounts, upload contacts (CSV), and trigger warmup jobs.
- `services/gmail_service.py` : Gmail API helper (uses OAuth credentials.json/token storage).
- `services/outlook_service.py` : Microsoft Graph helper (uses client credentials or delegated flow).
- `scheduler.py` : CLI job runner that executes warmup for configured accounts (to be run by cron/systemd).
- `requirements.txt` : Python dependencies.
- `example_contacts.csv` : example contacts file.
- `config.example.json` : configuration template for providers and global settings.

## Quick start (CentOS 9)
1. Install Python and pip:
   ```bash
   sudo dnf install -y python39 python39-pip
   python3.9 -m pip install --user -r requirements.txt
   ```
2. Prepare config: copy `config.example.json` to `config.json` and fill values.
3. For Gmail: create a Google Cloud project, enable Gmail API, download `credentials.json` and place it in the project folder.
   First run will open a browser to authorize. Token will be saved as `token_gmail_<account>.json`.
4. For Outlook: register an app in Azure and provide client_id/secret or follow delegated auth flow.
5. Upload contacts via the web UI or place a CSV and reference it in config.
6. Run Flask for local management:
   ```bash
   python3.9 app.py
   ```
7. To run scheduled warmup daily, add a cron job like:
   ```cron
   0 3 * * * /usr/bin/python3.9 /path/to/warmup_package/scheduler.py >> /var/log/warmup.log 2>&1
   ```

## Notes & Safety
- Do NOT use this with accounts you do not own or without recipients' permission.
- Respect provider limits (Gmail and Outlook have sending limits and policies).
- This tool demonstrates legal warmup practices (gradual increase, tracking, engagement simulation).
