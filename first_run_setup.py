"""
first_run_setup.py — First-run setup wizard for ntfy-monitor.

Run this script once to configure your ntfy topic name and verify that
push notifications are working before using ntfy-monitor in a SAR project.

Usage:
    python first_run_setup.py
"""

import json     # For reading and writing config.json
import os       # For file existence checks and path manipulation
import shutil   # For copying config.json.example to config.json

# ---------------------------------------------------------------------------
# Paths — resolve relative to this script's location
# ---------------------------------------------------------------------------
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))  # Directory of this file
_CONFIG_PATH = os.path.join(_SCRIPT_DIR, "config.json")           # Target config
_CONFIG_EXAMPLE_PATH = os.path.join(_SCRIPT_DIR, "config.json.example")  # Template

# ---------------------------------------------------------------------------
# Check that the requests library is installed before doing anything else.
# If it is not installed, the user needs to know immediately.
# ---------------------------------------------------------------------------
try:
    import requests  # noqa: F401 — imported only to verify it is available
except ImportError:
    print()
    print("ERROR: The 'requests' library is not installed.")
    print("Run: pip install -r requirements.txt — then re-run this script.")
    print()
    raise SystemExit(1)  # Exit immediately; nothing else will work without it


def create_config_from_example():
    """
    Copy config.json.example to config.json if config.json does not exist.

    Returns:
        bool: True if the file was created or already existed, False on error.
    """
    if os.path.exists(_CONFIG_PATH):
        # Config already exists — nothing to do
        print(f"Found existing config.json at {_CONFIG_PATH}")
        return True

    # Verify that the example file is present before attempting to copy it
    if not os.path.exists(_CONFIG_EXAMPLE_PATH):
        print(f"ERROR: {_CONFIG_EXAMPLE_PATH} not found.")
        print("Please re-clone the repository to restore the example file.")
        return False

    # Copy the example to create a fresh config.json
    shutil.copy(_CONFIG_EXAMPLE_PATH, _CONFIG_PATH)
    print(f"Created config.json from config.json.example at {_CONFIG_PATH}")
    return True


def prompt_for_topic(config):
    """
    Interactively prompt the user to enter their ntfy topic name.

    Updates the 'ntfy.topic' field in the config dict in-place and saves
    the updated config to config.json.

    Args:
        config (dict): The configuration dictionary loaded from config.json.

    Returns:
        bool: True on success, False if the user provided an empty topic name.
    """
    print()
    print("ntfy Topic Name Setup")
    print("-" * 40)
    print("Your topic name is the unique identifier that routes notifications")
    print("to YOUR phone.  Choose something hard to guess, e.g.:")
    print("  yourname-ccw-x7k2")
    print("Anyone who knows this name can send notifications to your phone,")
    print("so do not use a common word or your real name alone.")
    print()

    # Show the current value so the user knows if it is already set
    current_topic = config.get("ntfy", {}).get("topic", "")
    if current_topic and current_topic != "REPLACE_WITH_YOUR_UNIQUE_TOPIC_NAME":
        print(f"Current topic: {current_topic}")
        change = input("Press Enter to keep it, or type a new topic name: ").strip()
        if not change:
            return True  # User accepted the existing value
        new_topic = change
    else:
        # No valid topic set yet — require the user to enter one
        new_topic = input("Enter your ntfy topic name: ").strip()

    # Reject empty input
    if not new_topic:
        print("ERROR: Topic name cannot be empty. Please re-run first_run_setup.py.")
        return False

    # Update the topic in the config dictionary
    if "ntfy" not in config:
        config["ntfy"] = {}  # Create the ntfy section if missing
    config["ntfy"]["topic"] = new_topic

    # Save the updated config to disk
    with open(_CONFIG_PATH, "w", encoding="utf-8") as fh:
        json.dump(config, fh, indent=2)
    print(f"Saved topic '{new_topic}' to config.json.")
    return True


def send_test_notification():
    """
    Import notify.py and send a test notification to confirm everything works.

    Returns:
        bool: True if the test notification was sent successfully.
    """
    # Import notify here (after config is ready) to avoid stale config issues
    import notify  # The central notification module in this repository

    test_message = (
        "ntfy-monitor setup complete. "
        "If you see this, everything is working."
    )

    print()
    print("Sending test notification…")
    result = notify.success(test_message, project="ntfy-monitor-setup")

    if result:
        print("Test notification sent successfully!")
        print("Check your phone — it should arrive within 10 seconds.")
        print("If you do not see it, verify that you subscribed to the correct topic.")
    else:
        print("WARNING: Test notification failed.")
        print("Run python validate_config.py for diagnostics.")

    return result


def main():
    """
    Main setup wizard: create config, set topic, send test notification.
    """
    print()
    print("=" * 60)
    print("ntfy-monitor First-Run Setup Wizard")
    print("=" * 60)

    # Step 1: Ensure config.json exists (copy from example if needed)
    if not create_config_from_example():
        raise SystemExit(1)  # Cannot continue without a config file

    # Step 2: Load the current config so we can edit it
    with open(_CONFIG_PATH, "r", encoding="utf-8") as fh:
        config = json.load(fh)

    # Step 3: Prompt the user for their ntfy topic name and save it
    if not prompt_for_topic(config):
        raise SystemExit(1)  # User provided an invalid topic name

    # Step 4: Send a test notification to confirm the setup is working
    success = send_test_notification()

    print()
    print("=" * 60)
    if success:
        print("Setup complete!  ntfy-monitor is ready to use.")
        print()
        print("Next steps:")
        print("  1. Import notify.py in your SAR project (see README.md).")
        print("  2. Register the Claude Code hook (see examples/example_hook.py).")
    else:
        print("Setup finished with warnings.  See messages above.")
    print("=" * 60)
    print()


if __name__ == "__main__":
    main()
