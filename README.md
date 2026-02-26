# ntfy-monitor

## What this is

ntfy-monitor is a reusable push notification utility for Claude Code Web (CCW) projects.
It sends progress updates, completion alerts, and manual-step requests from unattended
automation scripts to your Android phone via the open-source [ntfy](https://ntfy.sh)
notification service. Drop it into any SAR (Search-and-Report) project to stay informed
while long-running scrapes or Claude Code sessions run in the background.

---

## Prerequisites

1. **Python 3.9 or later** installed on your system.
2. **ntfy Android app** installed from [https://ntfy.sh](https://ntfy.sh) (available on
   Google Play and F-Droid).
3. **A unique topic name** chosen before running setup. Your topic name is the only access
   control mechanism — choose something that is hard for others to guess, for example:
   `yourname-ccw-x7k2`. Avoid common words, your real name alone, or anything that appears
   in public repositories.

---

## Installation

```
git clone [repo]
cd ntfy-monitor
pip install -r requirements.txt
python first_run_setup.py
```

`first_run_setup.py` will:
1. Create `config.json` from the example template.
2. Prompt you for your ntfy topic name.
3. Send a test notification to your phone to confirm everything is working.

---

## Using in a SAR project

ntfy-monitor is not currently a pip-installable package, so use `sys.path` to make it
importable from any other project:

```python
import sys
sys.path.insert(0, '/path/to/ntfy-monitor')
import notify

notify.success("Scrape complete — 14 new listings found.", project="ThriftTracker")
```

> **Note:** A future improvement would package this as a proper pip-installable module to
> eliminate the `sys.path` hack. See `examples/example_scraper.py` for a complete example
> showing `info()`, `success()`, `error()`, and `manual_step()` in context.

---

## Registering the Claude Code hook

To receive a phone notification whenever a Claude Code session ends (or a Bash command
fails), register `notify_hooks/ccw_hook.py` as a Claude Code hook.

Run `python examples/example_hook.py` to print the exact JSON to add to your Claude Code
`settings.json` file. The structure looks like this:

```json
{
  "hooks": [
    {
      "event": "PostToolUse",
      "command": "python \"C:/path/to/ntfy-monitor/notify_hooks/ccw_hook.py\""
    },
    {
      "event": "Stop",
      "command": "python \"C:/path/to/ntfy-monitor/notify_hooks/ccw_hook.py\""
    },
    {
      "event": "Notification",
      "command": "python \"C:/path/to/ntfy-monitor/notify_hooks/ccw_hook.py\""
    }
  ]
}
```

**Settings file location:**
- Windows: `%APPDATA%\Claude\settings.json`
- macOS: `~/Library/Application Support/Claude/settings.json`
- Linux: `~/.config/Claude/settings.json`

Restart Claude Code after editing `settings.json`.

---

## Notification levels and when to use each

| Level        | Priority | Android behavior              | When to use                                          |
|--------------|----------|-------------------------------|------------------------------------------------------|
| `info`       | default  | Silent notification           | Routine progress updates (scrape started, page N/M) |
| `success`    | default  | Silent notification           | Task completed successfully                          |
| `warning`    | high     | Heads-up notification         | Non-fatal issue that may need attention              |
| `error`      | urgent   | Alarm sound, persistent alert | Fatal error — scrape crashed, exception raised       |
| `manual_step`| high     | Heads-up notification         | User action required (CAPTCHA, login wall, confirm)  |

---

## Troubleshooting

### No notification received
- Verify that the topic name in `config.json` exactly matches the topic you subscribed to
  in the ntfy Android app. Topic names are **case-sensitive**.
- Open the ntfy app and confirm you have an active subscription to your topic.
- Run `python validate_config.py` to diagnose common configuration issues.

### ConnectionError (network)
- Confirm your computer has internet access.
- If you are on a VPN or corporate firewall, check whether outbound HTTPS to `ntfy.sh`
  (port 443) is allowed.
- Consider self-hosting ntfy on your local network if external access is restricted.

### 403 Forbidden
- Some short or common topic names on `ntfy.sh` are reserved or access-controlled.
- Choose a longer, more unique topic name and update `config.json`.
- Alternatively, self-host ntfy and set the `server` field in `config.json` to your
  self-hosted URL.
