"""
validate_config.py — Configuration validation script for ntfy-monitor.

This script can be called at the start of any SAR project's run to confirm
that ntfy notifications are configured and working before a long scrape begins.
If validation fails, the scrape should be aborted or the user warned.

Usage:
    python validate_config.py

Exit codes:
    0 — Configuration is valid and the ntfy server is reachable.
    1 — Configuration is invalid or the server is unreachable.
"""

import json    # For loading and inspecting config.json
import os      # For path resolution and file existence checks
import sys     # For sys.exit() with a meaningful exit code

# ---------------------------------------------------------------------------
# Path to config.json, resolved relative to this script
# ---------------------------------------------------------------------------
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_CONFIG_PATH = os.path.join(_SCRIPT_DIR, "config.json")

# The placeholder value that ships with config.json.example
_PLACEHOLDER_TOPIC = "REPLACE_WITH_YOUR_UNIQUE_TOPIC_NAME"


def validate():
    """
    Validate config.json and check that the ntfy server is reachable.

    Prints a human-readable summary of each check and its result.

    Returns:
        bool: True if all checks pass, False if any check fails.
    """
    all_ok = True  # Will be set to False if any check fails

    print()
    print("=" * 60)
    print("ntfy-monitor Configuration Validator")
    print("=" * 60)

    # ------------------------------------------------------------------
    # CHECK 1: config.json exists
    # ------------------------------------------------------------------
    print()
    print("[1/4] Checking config.json exists…")
    if not os.path.exists(_CONFIG_PATH):
        print(f"  FAIL — config.json not found at {_CONFIG_PATH}")
        print("         Run: python first_run_setup.py")
        return False  # Cannot continue without the config file

    print(f"  OK   — Found config.json at {_CONFIG_PATH}")

    # ------------------------------------------------------------------
    # CHECK 2: config.json is valid JSON and contains expected keys
    # ------------------------------------------------------------------
    print()
    print("[2/4] Parsing config.json…")
    try:
        with open(_CONFIG_PATH, "r", encoding="utf-8") as fh:
            config = json.load(fh)
        print("  OK   — config.json is valid JSON")
    except json.JSONDecodeError as exc:
        print(f"  FAIL — config.json contains invalid JSON: {exc}")
        return False  # Cannot continue with a malformed config

    # ------------------------------------------------------------------
    # CHECK 3: topic name is configured and not the placeholder
    # ------------------------------------------------------------------
    print()
    print("[3/4] Checking ntfy topic name…")
    ntfy_config = config.get("ntfy", {})
    topic = ntfy_config.get("topic", "")
    server = ntfy_config.get("server", "https://ntfy.sh")

    if not topic:
        print("  FAIL — 'ntfy.topic' is missing from config.json")
        all_ok = False
    elif topic == _PLACEHOLDER_TOPIC:
        print(f"  FAIL — Topic is still the placeholder value: '{_PLACEHOLDER_TOPIC}'")
        print("         Run: python first_run_setup.py")
        all_ok = False
    else:
        print(f"  OK   — Topic: '{topic}'")

    print(f"         Server: {server}")

    # ------------------------------------------------------------------
    # CHECK 4: ntfy server is reachable over the network
    # ------------------------------------------------------------------
    print()
    print(f"[4/4] Checking ntfy server reachability ({server})…")
    try:
        import requests  # noqa: F401 — verify requests is available

        # Send a lightweight HEAD request to the server root with a short timeout
        response = requests.head(server, timeout=5)

        # Any HTTP response (even 4xx) means the server is reachable
        if response.status_code < 500:
            print(f"  OK   — Server responded with HTTP {response.status_code}")
        else:
            print(f"  WARN — Server responded with HTTP {response.status_code} (server error)")
            all_ok = False

    except ImportError:
        print("  FAIL — 'requests' library is not installed.")
        print("         Run: pip install -r requirements.txt")
        all_ok = False
    except Exception as exc:
        # Network is down, DNS failure, server is offline, etc.
        print(f"  FAIL — Could not reach {server}: {exc}")
        all_ok = False

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    print()
    print("=" * 60)
    if all_ok:
        print("RESULT: All checks passed.  ntfy-monitor is ready.")
    else:
        print("RESULT: One or more checks failed.  See details above.")
    print("=" * 60)
    print()

    return all_ok


if __name__ == "__main__":
    ok = validate()
    sys.exit(0 if ok else 1)  # Return a meaningful exit code for scripts
