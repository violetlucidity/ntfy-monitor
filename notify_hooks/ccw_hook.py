"""
ccw_hook.py — Claude Code (CCW) hook script for ntfy notifications.

This script is designed to be registered as a Claude Code hook.
Claude Code calls it by piping a JSON payload to stdin at specific
workflow events (PostToolUse, Stop, Notification).

The script reads the JSON, determines the event type, and sends an
appropriate ntfy notification via notify.py.

Registration: See examples/example_hook.py for the settings.json snippet.
"""

import json    # For parsing the JSON payload from Claude Code's stdin
import sys     # For reading stdin and exiting with a status code
import os      # For building the path to notify.py

# ---------------------------------------------------------------------------
# Ensure notify.py is importable regardless of the working directory when
# Claude Code invokes this hook — we resolve the path relative to this file.
# ---------------------------------------------------------------------------
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)  # Add the repo root so `import notify` works

import notify  # The central notification module from this repository


def handle_stop_event(payload):
    """
    Handle a 'Stop' event from Claude Code.

    Called when Claude Code finishes a session. Sends a success notification
    so the user knows the autonomous run is complete.

    Args:
        payload (dict): The full JSON payload provided by Claude Code.

    Returns:
        bool: True if the notification was sent successfully.
    """
    # Extract optional session metadata for a more informative message
    session_id = payload.get("session_id", "unknown")  # Unique session identifier

    # Send a success notification — the session finished normally
    return notify.success(
        f"Claude Code session complete. (session: {session_id})",
        project="CCW",
    )


def handle_notification_event(payload):
    """
    Handle a 'Notification' event from Claude Code.

    Claude Code raises Notification events when it wants to surface a message
    to the user. We forward these messages directly to the phone.

    Args:
        payload (dict): The full JSON payload provided by Claude Code.

    Returns:
        bool: True if the notification was sent successfully.
    """
    # The notification text lives at payload["message"] per the CCW hook spec
    message = payload.get("message", "(no message provided)")

    # Forward the notification verbatim so the user sees exactly what CCW said
    return notify.info(message, project="CCW")


def handle_post_tool_use_event(payload):
    """
    Handle a 'PostToolUse' event from Claude Code.

    Called after every tool invocation. We only notify on Bash errors to
    avoid flooding the phone with a notification for every file read or write.

    Args:
        payload (dict): The full JSON payload provided by Claude Code.

    Returns:
        bool: True if a notification was sent or if no notification was needed,
              False if sending failed.
    """
    # Extract the tool name so we can filter for Bash commands only
    tool_name = payload.get("tool_name", "")

    # Only notify for Bash tools — other tools (Read, Write, etc.) are silent
    if tool_name != "Bash":
        return True  # Nothing to do; exit cleanly

    # The tool result contains the exit code and output from the shell command
    tool_result = payload.get("tool_result", {})

    # Detect non-zero exit codes which indicate the command failed
    exit_code = tool_result.get("exit_code", 0)

    if exit_code != 0:
        # Build a brief summary showing what failed and the exit code
        command_snippet = payload.get("tool_input", {}).get("command", "(unknown command)")
        # Truncate long commands so the phone notification stays readable
        if len(command_snippet) > 80:
            command_snippet = command_snippet[:77] + "..."

        message = f"Bash command failed (exit {exit_code}): {command_snippet}"

        # Send a warning-level notification to draw attention to the failure
        return notify.warning(message, project="CCW")

    # Exit code was 0 — command succeeded; no notification needed
    return True


def main():
    """
    Main entry point: read JSON from stdin, dispatch to the appropriate handler.

    Returns:
        int: 0 on success, 1 on any unhandled error.
    """
    try:
        # Read the entire stdin payload provided by Claude Code
        raw_input = sys.stdin.read()

        # Attempt to parse the JSON payload
        try:
            payload = json.loads(raw_input)
        except json.JSONDecodeError as exc:
            # Malformed JSON from Claude Code — log to stderr and exit with error
            print(f"ccw_hook.py: Failed to parse JSON from stdin: {exc}", file=sys.stderr)
            return 1

        # Determine which event type this hook call represents
        event_name = payload.get("hook_event_name", "")

        # Dispatch to the appropriate handler based on event type
        if event_name == "Stop":
            handle_stop_event(payload)
        elif event_name == "Notification":
            handle_notification_event(payload)
        elif event_name == "PostToolUse":
            handle_post_tool_use_event(payload)
        else:
            # Unknown event — silently ignore to avoid breaking CCW's hook chain
            pass

        return 0  # Signal success to Claude Code

    except Exception as exc:
        # Catch-all: any unexpected error must not crash Claude Code's hook runner
        print(f"ccw_hook.py: Unhandled error: {exc}", file=sys.stderr)
        return 1  # Signal failure


if __name__ == "__main__":
    # Run main() and exit with its return code so Claude Code reads it correctly
    sys.exit(main())
