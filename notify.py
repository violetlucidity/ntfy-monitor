"""
notify.py — Core notification utility for Claude Code Web (CCW) projects.

This module provides a simple interface for sending push notifications to an
Android phone via the ntfy notification service (https://ntfy.sh).

Usage from another project:
    import sys
    sys.path.insert(0, '/path/to/ntfy-monitor')
    import notify

    notify.success("Scrape complete — 14 new listings found.", project="MyProject")
    notify.error("Scraper crashed on page 3.", project="MyProject")
    notify.manual_step("CAPTCHA detected — please solve it.", project="MyProject")

Configuration:
    Copy config.json.example to config.json and fill in your ntfy topic name.
    The config.json file must live in the same directory as notify.py.
"""

import json       # For parsing the config.json file
import logging    # For logging errors and warnings within this module
import os         # For building the path to config.json
import argparse   # For command-line usage in the __main__ block

# ---------------------------------------------------------------------------
# Module-level logger — callers can adjust the level as needed
# ---------------------------------------------------------------------------
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Path to config.json, resolved relative to this file's location
# ---------------------------------------------------------------------------
_CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")


def load_config():
    """
    Load and return the configuration dictionary from config.json.

    Returns:
        dict: Parsed config.json contents, or None if the file is missing or invalid.

    Side effects:
        Logs an error message if the file is missing or cannot be parsed.
    """
    # Check that the config file exists before attempting to open it
    if not os.path.exists(_CONFIG_PATH):
        logger.error(
            "config.json not found at %s. "
            "Please copy config.json.example to config.json and fill in your ntfy topic name.",
            _CONFIG_PATH,
        )
        return None  # Signal to callers that configuration is unavailable

    try:
        # Open and parse the JSON configuration file
        with open(_CONFIG_PATH, "r", encoding="utf-8") as fh:
            config = json.load(fh)
        return config
    except json.JSONDecodeError as exc:
        # The file exists but contains invalid JSON
        logger.error("config.json is not valid JSON: %s", exc)
        return None


def send(message, level="info", title=None, tags=None, project=None):
    """
    Send a push notification via the ntfy HTTP API.

    Args:
        message (str): The notification body text.
        level (str): Severity level — one of 'info', 'success', 'warning',
                     'error', 'manual_step'. Controls ntfy priority.
        title (str, optional): Notification title. Defaults to the project name
                               if provided, otherwise 'CCW Monitor'.
        tags (list, optional): List of ntfy emoji tag strings, e.g. ['white_check_mark'].
        project (str, optional): Project name prepended to the title so the user
                                 knows which CCW project sent the notification.

    Returns:
        bool: True if the notification was sent successfully (HTTP 2xx),
              False on any error (missing config, network error, HTTP error).
    """
    # Import requests here so that import errors are surfaced only when send() is called,
    # rather than at module import time — this improves usability in environments where
    # requests may not yet be installed.
    try:
        import requests
    except ImportError:
        logger.error(
            "The 'requests' library is not installed. "
            "Run: pip install -r requirements.txt"
        )
        return False  # Cannot send without requests

    # Load configuration; abort early if config is unavailable
    config = load_config()
    if config is None:
        return False  # load_config() already logged the error

    # Extract ntfy connection settings from config
    ntfy_config = config.get("ntfy", {})
    server = ntfy_config.get("server", "https://ntfy.sh")  # Default to public server
    topic = ntfy_config.get("topic", "")

    # Abort if the topic name was never filled in
    if not topic or topic == "REPLACE_WITH_YOUR_UNIQUE_TOPIC_NAME":
        logger.error(
            "ntfy topic name is not configured. "
            "Open config.json and replace REPLACE_WITH_YOUR_UNIQUE_TOPIC_NAME with your topic."
        )
        return False

    # Map the level string to an ntfy priority value defined in config
    priority_map = config.get("priority", {})
    priority = priority_map.get(level, "default")  # Fall back to 'default' if level is unknown

    # Build the notification title: "ProjectName — CCW Monitor" or just "CCW Monitor"
    if project:
        effective_title = f"{project} — CCW Monitor"
    else:
        effective_title = title or "CCW Monitor"  # Use provided title or generic fallback

    # Build the target URL: server/topic
    url = f"{server.rstrip('/')}/{topic}"

    # Assemble HTTP headers for the ntfy API
    headers = {
        "Title": effective_title,      # Notification title shown on the phone
        "Priority": priority,          # ntfy priority level (default/high/urgent)
        "Content-Type": "text/plain",  # Message body is plain text
    }

    # Add emoji tags if provided (ntfy displays these as icons in the notification)
    if tags:
        headers["Tags"] = ",".join(tags)  # ntfy expects a comma-separated tag string

    try:
        # Send the HTTP POST request to the ntfy server
        response = requests.post(url, data=message.encode("utf-8"), headers=headers, timeout=10)

        # Check whether ntfy accepted the notification
        if response.status_code >= 200 and response.status_code < 300:
            logger.info("Notification sent successfully (HTTP %d).", response.status_code)
            return True  # Success
        else:
            logger.warning(
                "ntfy returned HTTP %d for topic '%s'. Message: %s",
                response.status_code,
                topic,
                response.text[:200],  # Truncate long error messages in the log
            )
            return False  # HTTP-level failure

    except requests.exceptions.ConnectionError as exc:
        # Network is unreachable or ntfy server is down
        logger.error("Connection error while sending notification: %s", exc)
        return False
    except requests.exceptions.Timeout:
        # Server did not respond within the timeout window
        logger.error("Timeout while sending notification to %s.", url)
        return False
    except requests.exceptions.RequestException as exc:
        # Catch-all for any other requests-related error
        logger.error("Unexpected error while sending notification: %s", exc)
        return False


# ---------------------------------------------------------------------------
# Five convenience wrappers — each sets appropriate defaults for its level
# ---------------------------------------------------------------------------

def info(message, project=None):
    """
    Send an informational notification.

    Args:
        message (str): The notification body text.
        project (str, optional): Project name for the title.

    Returns:
        bool: True on success, False on failure.
    """
    # Use the information_source emoji to visually distinguish info notifications
    return send(message, level="info", tags=["information_source"], project=project)


def success(message, project=None):
    """
    Send a success notification (e.g. scrape completed, task finished).

    Args:
        message (str): The notification body text.
        project (str, optional): Project name for the title.

    Returns:
        bool: True on success, False on failure.
    """
    # White check mark emoji signals a successful outcome
    return send(message, level="success", tags=["white_check_mark"], project=project)


def warning(message, project=None):
    """
    Send a warning notification (elevated ntfy priority).

    Args:
        message (str): The notification body text.
        project (str, optional): Project name for the title.

    Returns:
        bool: True on success, False on failure.
    """
    # Warning emoji matches the elevated priority level
    return send(message, level="warning", tags=["warning"], project=project)


def error(message, project=None):
    """
    Send an error notification (urgent ntfy priority).

    Args:
        message (str): The notification body text.
        project (str, optional): Project name for the title.

    Returns:
        bool: True on success, False on failure.
    """
    # Rotating light (siren) emoji signals a critical failure requiring attention
    return send(message, level="error", tags=["rotating_light"], project=project)


def manual_step(message, project=None):
    """
    Send a manual-step notification (high ntfy priority).

    Use this when the automated process needs the user to take a manual action,
    e.g. solving a CAPTCHA or approving a login.

    Args:
        message (str): The notification body text.
        project (str, optional): Project name for the title.

    Returns:
        bool: True on success, False on failure.
    """
    # Hand + eyes emojis together signal "stop and look at this"
    return send(message, level="manual_step", tags=["hand", "eyes"], project=project)


# ---------------------------------------------------------------------------
# Command-line entry point for quick testing
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Configure basic logging so command-line users see log output
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    # Set up argument parser for command-line invocation
    parser = argparse.ArgumentParser(
        description="Send a test notification via ntfy from the command line."
    )
    parser.add_argument(
        "message",
        help="The notification body text to send.",
    )
    parser.add_argument(
        "--level",
        default="info",
        choices=["info", "success", "warning", "error", "manual_step"],
        help="Notification level (controls priority and tags). Default: info.",
    )
    parser.add_argument(
        "--project",
        default=None,
        help="Project name to prepend to the notification title.",
    )
    parser.add_argument(
        "--title",
        default=None,
        help="Custom notification title (overridden by --project if both are given).",
    )

    args = parser.parse_args()

    # Dispatch to send() with the parsed arguments
    result = send(
        message=args.message,
        level=args.level,
        title=args.title,
        project=args.project,
    )

    # Report the outcome to the user
    if result:
        print("Notification sent successfully.")
    else:
        print("Failed to send notification. Check the log output above for details.")
