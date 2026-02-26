"""
example_hook.py — Shows how to register ccw_hook.py as a Claude Code hook.

This file is NOT imported by any other module.  It is a standalone reference
document for developers who want to receive ntfy notifications from Claude Code.

Run this script to print the exact JSON you need to add to your Claude Code
settings.json file.
"""

import json   # For pretty-printing the settings.json snippet
import os     # For showing the user the path to ccw_hook.py

# ---------------------------------------------------------------------------
# WHAT ARE CLAUDE CODE HOOKS?
#
# Claude Code (CCW) supports a hook system that lets you run shell commands
# at specific points in its workflow.  Hooks are configured in a JSON file
# called settings.json, typically located at:
#
#   Windows:  %APPDATA%\Claude\settings.json
#   macOS:    ~/Library/Application Support/Claude/settings.json
#   Linux:    ~/.config/Claude/settings.json
#
# Each hook entry specifies:
#   - hooks:        A list of hook definitions
#   - event:        The CCW event that triggers the hook
#                   (PostToolUse, Stop, Notification, etc.)
#   - command:      The shell command to run when the event fires
#
# Claude Code pipes a JSON payload to the command's stdin before running it.
# The hook script reads that payload to learn what happened.
# ---------------------------------------------------------------------------

# Build the path to ccw_hook.py on this machine.
# Replace this with the actual absolute path on your system.
_SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_HOOK_SCRIPT_PATH = os.path.join(_SCRIPT_DIR, "notify_hooks", "ccw_hook.py")

# ---------------------------------------------------------------------------
# The JSON structure that goes into settings.json
# ---------------------------------------------------------------------------
settings_snippet = {
    "hooks": [
        {
            # PostToolUse fires after every tool call (Bash, Read, Write, etc.)
            # ccw_hook.py only notifies on Bash errors to avoid phone flooding.
            "event": "PostToolUse",
            "command": f"python \"{_HOOK_SCRIPT_PATH}\""
        },
        {
            # Stop fires when Claude Code finishes a session.
            # This is the "your robot is done" notification.
            "event": "Stop",
            "command": f"python \"{_HOOK_SCRIPT_PATH}\""
        },
        {
            # Notification fires when CCW wants to surface a message to the user.
            # Forwarding these to ntfy means you never miss an important alert.
            "event": "Notification",
            "command": f"python \"{_HOOK_SCRIPT_PATH}\""
        }
    ]
}

# ---------------------------------------------------------------------------
# INSTRUCTIONS FOR THE DEVELOPER
# ---------------------------------------------------------------------------

print("=" * 70)
print("STEP 1: Add the following JSON to your Claude Code settings.json file.")
print("        Merge it with any existing content — do not replace the whole file.")
print("=" * 70)
print()
print(json.dumps(settings_snippet, indent=2))
print()
print("=" * 70)
print("STEP 2: Update the path in the 'command' fields above.")
print(f"        The hook script is currently at:")
print(f"          {_HOOK_SCRIPT_PATH}")
print("        Make sure this path is correct for your machine.")
print()
print("STEP 3: Restart Claude Code for the new hooks to take effect.")
print()
print("STEP 4: Start a Claude Code session and trigger a Bash command.")
print("        If everything is configured correctly, you should receive a")
print("        notification on your phone when the session ends (Stop event).")
print("=" * 70)
print()
print("TROUBLESHOOTING:")
print("  - If you receive no notifications, run validate_config.py first.")
print("  - If Python is not in PATH on Windows, use the full Python path:")
print("    e.g.  C:\\\\Python311\\\\python.exe \"path\\\\to\\\\ccw_hook.py\"")
print("  - Check Claude Code's developer console for hook execution errors.")
