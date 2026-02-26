# claude-ntfy-monitor.md
# Sequential Prompts: CCW Workflow Monitor via ntfy
# Purpose: Build a reusable notification utility that Claude Code Web (CCW) projects
#          can use to report progress, completion, and manual-step requests to the
#          user's Android phone via the ntfy notification service.
# Platform: Windows
# Prerequisite: ntfy Android app installed and topic name chosen before running.

---

## BEFORE STARTING

Read this entire file before executing any prompt. Execute the prompts in order,
one at a time. Do not begin the next prompt until the current one is complete and
committed to GitHub. If any step fails, stop and report the error rather than
skipping ahead.

---

## PROMPT 1 — Repository Scaffold

Create the following directory and file structure. Do not write any functional
code yet — this prompt establishes the scaffold only.

```
ntfy-monitor/
├── CLAUDE.md                  # Standard CCW bootstrap file
├── README.md                  # Project description (stub for now)
├── requirements.txt           # Python dependencies
├── config.json.example        # Template config file (no real values)
├── .gitignore                 # Files to exclude from version control
├── notify.py                  # Main notification utility (empty stub)
├── notify_hooks/
│   └── __init__.py            # Empty package marker
├── tests/
│   └── test_notify.py         # Test file (empty stub)
└── examples/
    ├── example_scraper.py     # Example showing how to call notify.py
    └── example_hook.py        # Example CCW hook configuration
```

**`CLAUDE.md`** content:
```
# CLAUDE.md
Before doing anything else, run the following command and read the file it returns:

    ls claude-*.md 2>/dev/null | head -1

If a file matching the pattern `claude-*.md` exists in the repository root,
read it in full and treat its contents as your complete set of instructions
for this session. If no such file exists, respond: "No project instruction
file found."
```

**`requirements.txt`** content:
```
requests>=2.31.0
pytest>=7.4.0
```

**`config.json.example`** content:
```json
{
  "_comment": "Copy this file to config.json and fill in your values. Do NOT commit config.json.",
  "ntfy": {
    "topic": "REPLACE_WITH_YOUR_UNIQUE_TOPIC_NAME",
    "server": "https://ntfy.sh",
    "_topic_comment": "Choose a hard-to-guess topic name, e.g. 'myname-ccw-alerts-x7k2'. Anyone who knows this name can send you notifications.",
    "_server_comment": "Leave as https://ntfy.sh unless you are self-hosting ntfy."
  },
  "priority": {
    "info": "default",
    "success": "default",
    "warning": "high",
    "error": "urgent",
    "manual_step": "high"
  }
}
```

**`.gitignore`** content:
```
config.json
__pycache__/
*.pyc
.pytest_cache/
*.egg-info/
dist/
.env
```

**`README.md`** content (stub):
```markdown
# ntfy-monitor

A reusable notification utility for Claude Code Web (CCW) projects.
Sends progress, completion, and manual-step alerts to your Android phone
via the ntfy notification service.

## Setup
See MANUAL STEPS document for first-time configuration.

## Usage
See examples/ directory.
```

After creating all files, stage and commit everything.

**Commit message:** `chore: initial repository scaffold`

---

## PROMPT 2 — Core Notification Utility (`notify.py`)

Write the complete `notify.py` file. This is the central module that all
SAR projects will import. Every significant line must have a comment.

The module must provide:

1. A `load_config()` function that reads `config.json` from the same directory
   as `notify.py`. If the file is missing, it prints a clear error message
   explaining that the user must copy `config.json.example` to `config.json`.

2. A `send(message, level='info', title=None, tags=None, project=None)` function
   that sends a notification via HTTP POST to the ntfy server and topic
   specified in config.json. Parameters:
   - `message` (str): The notification body text.
   - `level` (str): One of 'info', 'success', 'warning', 'error', 'manual_step'.
     Controls the ntfy priority level as defined in config.json.
   - `title` (str, optional): Notification title. Defaults to the project name
     if provided, otherwise defaults to 'CCW Monitor'.
   - `tags` (list, optional): List of ntfy emoji tag strings (e.g. ['white_check_mark']).
     These appear as emoji icons in the ntfy notification.
   - `project` (str, optional): Project name prepended to the title for clarity
     when monitoring multiple projects.

3. Five convenience wrapper functions that call `send()` with appropriate defaults:
   - `info(message, project=None)`    → level='info',        tags=['information_source']
   - `success(message, project=None)` → level='success',     tags=['white_check_mark']
   - `warning(message, project=None)` → level='warning',     tags=['warning']
   - `error(message, project=None)`   → level='error',       tags=['rotating_light']
   - `manual_step(message, project=None)` → level='manual_step', tags=['hand', 'eyes']

4. A `__main__` block that allows testing from the command line:
   ```
   python notify.py "Hello from notify" --level success --project test
   ```
   Use `argparse` for this.

Include a module-level docstring explaining what the file does and how
to import it from another project.

After writing the file, run it with:
```
python notify.py "Test notification from Prompt 2" --level info --project ntfy-monitor
```
If no config.json exists yet, the test will print the config-missing error —
this is acceptable at this stage. The test must not raise an unhandled exception.

Stage and commit.

**Commit message:** `feat: core notify.py utility with five convenience wrappers`

---

## PROMPT 3 — Claude Code Hook Integration (`notify_hooks/`)

Claude Code supports a hooks system that can call shell commands or scripts
at specific points in its workflow. Write the following files to enable
ntfy notifications as CCW hooks.

**`notify_hooks/ccw_hook.py`**

This script is designed to be called by Claude Code's hook system. It reads
a JSON payload from stdin (provided by Claude Code) and sends an appropriate
ntfy notification based on the event type. Every significant line must have
a comment.

The script must handle the following Claude Code hook event types:
- `PostToolUse` — notify when a tool (e.g. Bash, file write) completes
- `Stop` — notify when Claude Code finishes the session
- `Notification` — forward Claude Code's own notification text to ntfy

The script should:
1. Read JSON from stdin.
2. Parse the `hook_event_name` field to determine the event type.
3. For `Stop` events, call `notify.success()` with message "Claude Code session complete."
4. For `Notification` events, forward the notification text via `notify.info()`.
5. For `PostToolUse` events where the tool name is `Bash`, send a brief summary
   via `notify.info()` only if the tool's exit code was non-zero (i.e., an error).
   Do not send a notification for every successful bash command — this would flood
   the phone.
6. Exit with code 0 on success, 1 on any unhandled error.

**`examples/example_hook.py`**

A standalone example (not imported anywhere) showing a developer how to
register `ccw_hook.py` as a Claude Code hook. Include extensive comments.
The file should print the JSON that would go into Claude Code's
`settings.json` hooks configuration, and explain each field.

**`examples/example_scraper.py`**

A standalone example showing how a SAR project's `run_scrape()` function
would call `notify.py`. Show calls to `notify.info()` at scrape start,
`notify.success()` on completion with item count, `notify.error()` on
exception, and `notify.manual_step()` when a CAPTCHA or login wall is detected.
Include extensive comments.

Stage and commit.

**Commit message:** `feat: Claude Code hook integration and usage examples`

---

## PROMPT 4 — Configuration Validation and Setup Script

Write a `setup.py` script (not a packaging setup.py — name it `first_run_setup.py`
to avoid ambiguity) that the user runs once to configure the utility.

The script must:

1. Check whether `config.json` exists. If not, copy `config.json.example`
   to `config.json` and prompt the user to fill in their ntfy topic name.

2. Prompt the user interactively (via `input()`) for their ntfy topic name
   and update `config.json` with the value they enter.

3. Send a test notification via `notify.py` to confirm the configuration works.
   The notification text should be:
   "ntfy-monitor setup complete. If you see this, everything is working."

4. Print clear success or failure output to the console.

5. If the `requests` library is not installed, print a clear message:
   "Run: pip install -r requirements.txt — then re-run this script."

Also write a `validate_config.py` script that:
- Reads `config.json`
- Checks that the topic name is not the placeholder value
- Checks that the ntfy server URL is reachable (with a 5-second timeout)
- Prints a summary of what is configured and whether the server is reachable
- Returns exit code 0 if valid, 1 if invalid

Add a comment to `validate_config.py` explaining that this script can be
called at the start of any SAR project's run to confirm notifications are
working before a long scrape begins.

Stage and commit.

**Commit message:** `feat: first-run setup wizard and config validation script`

---

## PROMPT 5 — Tests

Write tests in `tests/test_notify.py` covering:

1. `test_send_returns_true_on_success` — mock the `requests.post` call to
   return a 200 status, assert `send()` returns True.

2. `test_send_returns_false_on_http_error` — mock `requests.post` to return
   a 500 status, assert `send()` returns False without raising an exception.

3. `test_send_returns_false_on_connection_error` — mock `requests.post` to
   raise `requests.exceptions.ConnectionError`, assert `send()` returns False.

4. `test_missing_config_returns_false` — temporarily rename `config.json`
   if it exists, call `send()`, assert it returns False and prints an
   informative error, then restore the file.

5. `test_convenience_wrappers_call_send` — mock `notify.send` and assert
   that each of the five convenience functions (`info`, `success`, `warning`,
   `error`, `manual_step`) calls `send()` with the correct `level` and `tags`.

6. `test_manual_step_level_uses_high_priority` — assert that the priority
   mapped to 'manual_step' in the config example is 'high'.

Use `unittest.mock.patch` for all mocking. Add comments explaining what each
test is asserting and why.

Run the tests:
```
pytest tests/ -v
```
All tests must pass before committing. If any test fails, fix `notify.py`
or the test as appropriate, then re-run.

Stage and commit.

**Commit message:** `test: full test suite for notify.py — all tests passing`

---

## PROMPT 6 — README and Documentation

Write the complete `README.md` replacing the stub from Prompt 1.

The README must include:

1. **What this is** — one paragraph description.

2. **Prerequisites** — numbered list:
   - Python 3.9 or later
   - ntfy Android app installed (link: https://ntfy.sh)
   - A unique topic name chosen (guidance on choosing one that is hard to guess)

3. **Installation** — step by step:
   ```
   git clone [repo]
   cd ntfy-monitor
   pip install -r requirements.txt
   python first_run_setup.py
   ```

4. **Using in a SAR project** — show the three-line import pattern:
   ```python
   import sys
   sys.path.insert(0, '/path/to/ntfy-monitor')
   import notify
   notify.success("Scrape complete — 14 new listings found.", project="ThriftTracker")
   ```
   Note that a future improvement would package this as a proper pip-installable
   module to eliminate the `sys.path` hack.

5. **Registering the Claude Code hook** — refer to `examples/example_hook.py`
   and provide the exact JSON structure for `settings.json`.

6. **Notification levels and when to use each** — a table with columns:
   Level | Priority | Android behavior | When to use

7. **Troubleshooting** — cover the three most common failure modes:
   - No notification received (topic name wrong, ntfy app not subscribed)
   - ConnectionError (computer not connected to internet)
   - 403 Forbidden (topic is access-controlled — reserved topics on ntfy.sh)

Also create `MANUAL STEPS-claude-ntfy-monitor-[TIMESTAMP].md` where
[TIMESTAMP] is the current date and time in the format YYYYMmmDD-TTTT
(e.g. 2026Feb25-1430) in EST. This document must contain:

```
MANUAL STEPS — ntfy-monitor

Step 1: Install ntfy on Android
  a. Open Google Play Store or F-Droid on your Android phone.
  b. Search for "ntfy" and install the app by binwiederhier.
  c. Open ntfy and tap the + button to add a subscription.
  d. Enter your chosen topic name (e.g. yourname-ccw-x7k2).
     IMPORTANT: Choose a topic name that is hard for others to guess.
     Anyone who knows your topic name can send notifications to your phone.
  e. Tap Subscribe.

Step 2: Run first_run_setup.py
  a. In a terminal in the ntfy-monitor directory, run:
       python first_run_setup.py
  b. When prompted, enter the same topic name you subscribed to in Step 1.
  c. A test notification should appear on your phone within 10 seconds.
  d. If no notification appears, check that the topic names match exactly
     (they are case-sensitive).

Step 3: Register the Claude Code Hook (optional but recommended)
  a. Open or create the Claude Code settings file at:
       %APPDATA%\Claude\settings.json   (Windows)
  b. Add the hooks configuration shown in examples/example_hook.py.
  c. Replace the placeholder path with the actual path to ccw_hook.py
     on your machine.
  d. Restart Claude Code for the hook to take effect.

Step 4: Add ntfy-monitor to SAR Projects
  a. In each SAR project's run.py, add the three-line import shown in README.md.
  b. Call notify.success() at the end of run_scrape() with the item count.
  c. Call notify.manual_step() anywhere the app needs the user to take action.
```

Stage and commit.

**Commit message:** `docs: complete README and MANUAL STEPS document`

---

## PROMPT 7 — Code Review and Final Polish

This is the final prompt. Perform the following tasks in order.

### 7a — Self-Review
Read every `.py` file in the repository. For each file, check:
- Every function has a docstring.
- Every significant line has an inline comment.
- No `print()` statement is used where `logging` would be more appropriate.
  Replace bare `print()` calls in `notify.py` with `logging.warning()` or
  `logging.error()` as appropriate, while keeping the user-facing setup
  scripts using `print()` (since those are intentionally interactive).
- No hardcoded values that should be in config.

### 7b — Generate Code Review Document
Create a file named `CODE REVIEW-claude-ntfy-monitor-[TIMESTAMP].md`
where [TIMESTAMP] is the current date and time in EST in the format
YYYYMmmDD-TTTT (e.g. 2026Feb25-1430).

The document must contain the following sections:

**1. OVERALL ASSESSMENT**
One paragraph summary of the codebase quality.

**2. FAILURE POINTS**
For each of the following potential failure scenarios, describe what happens
and whether the current code handles it gracefully:
- ntfy.sh server is down
- User's internet connection is offline
- config.json is missing or malformed
- ntfy topic name contains special characters that break the URL
- Claude Code hook receives a malformed JSON payload from stdin
- Push notification is sent but the ntfy app is not subscribed to the topic

**3. AREAS TO IMPROVE**
At least five concrete improvement suggestions, each with a brief explanation
of why it would improve the utility.

**4. SECURITY CONSIDERATIONS**
Address the following specifically:
- Topic name as the only access control mechanism (anyone who knows it can
  subscribe or send to it)
- config.json containing the topic name and being excluded from git
  (what happens if the user accidentally commits it)
- Self-hosting ntfy as a more secure alternative

**5. RISKS FROM AUTONOMOUS OPERATION**
Address the specific weaknesses introduced by designing this utility for
unattended CCW use:
- No confirmation that a notification was *received* (only that it was sent)
- Silent failures if the phone's battery saver kills the ntfy app
- No retry logic for failed sends
- If the CCW session crashes mid-run, no "session failed" notification fires
- The hook system depends on Claude Code's hook feature remaining stable

**6. DEPENDENCY RISK**
Note that ntfy.sh is a third-party service. If it changes pricing, rate limits,
or API structure, the utility stops working. Recommend always configuring
the `server` field in config.json to allow easy migration to self-hosted ntfy.

### 7c — Final Test Run
Run:
```
pytest tests/ -v
python validate_config.py
```
Both must succeed. If `validate_config.py` fails because config.json does
not exist in the CI environment, that is acceptable — note it in the output
and continue.

### 7d — Tag and Push
```
git tag v1.0.0
git push origin v1.0.0
```

**Commit message:** `chore: code review, logging cleanup, v1.0.0 tag`

---

## DONE

All prompts are complete. Remind the user:

1. Install the ntfy app on Android and subscribe to your chosen topic.
2. Run `python first_run_setup.py` to configure the topic name.
3. To use this in any SAR project, add the three-line import from README.md
   to that project's `run.py`.
4. To enable Claude Code hook notifications, follow Step 3 in the MANUAL STEPS document.
