# SystemInfo

Local web app that launches a PowerShell script to collect basic Windows system information.

## What it does

- Hosts a local page at `http://127.0.0.1:8080`
- Lets a user choose categories: CPU, RAM, Disk, OS, GPU
- Runs a PowerShell script on submit
- Returns results as JSON in the browser

## Requirements

- Windows 11 (or Windows with `powershell.exe` available)
- Python 3.10+

## Setup

```bash
python -m venv .venv
. .venv/Scripts/activate
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

Open:

- `http://127.0.0.1:8080`

## Files

- `app.py`: Flask server and API endpoint
- `scripts/collect_system_info.ps1`: PowerShell collector
- `templates/index.html`: UI form + fetch call
- `static/styles.css`: styling

## Notes

- This runs locally and executes PowerShell on the same machine.
- If you want to expose this beyond localhost, add auth and strict validation first.

## Logging

- Log file path: `logs/systeminfo.log`
- Full path in this repo: `/mnt/c/Users/david/source/SystemInfo/logs/systeminfo.log`
- A log entry is written for each `/collect` request with:
  - request ID, user, PID, working directory, selected sections, and full command
  - execution timing, return code, stdout/stderr lengths
  - detailed stderr/stdout on failures
