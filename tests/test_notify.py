"""
test_notify.py — Full test suite for notify.py.

Tests cover the core send() function, error handling, and all five
convenience wrappers.  All external network calls are mocked so tests
run offline without a real ntfy server.
"""

import json          # For creating a minimal config.json in tests
import os            # For file existence checks in the missing-config test
import shutil        # For temporarily renaming config.json
import sys           # For inserting the repo root into the path
import unittest      # Standard test framework
from unittest.mock import MagicMock, patch, call  # For mocking external calls

# ---------------------------------------------------------------------------
# Ensure notify.py is importable regardless of where pytest is invoked from
# ---------------------------------------------------------------------------
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import notify  # The module under test


# ---------------------------------------------------------------------------
# Helper: a minimal valid config dict that mirrors config.json.example
# ---------------------------------------------------------------------------
MOCK_CONFIG = {
    "ntfy": {
        "topic": "test-topic-abc123",
        "server": "https://ntfy.sh",
    },
    "priority": {
        "info": "default",
        "success": "default",
        "warning": "high",
        "error": "urgent",
        "manual_step": "high",
    },
}


class TestSendFunction(unittest.TestCase):
    """Tests for the core notify.send() function."""

    # -----------------------------------------------------------------------
    # Test 1: Successful send returns True
    # -----------------------------------------------------------------------
    @patch("notify.load_config", return_value=MOCK_CONFIG)
    @patch("requests.post")
    def test_send_returns_true_on_success(self, mock_post, mock_load_config):
        """
        When requests.post returns HTTP 200, send() should return True.

        We mock load_config() so no config.json file is needed on disk,
        and mock requests.post to simulate a successful ntfy response.
        """
        # Arrange: configure the mock to return a 200 OK response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_post.return_value = mock_response

        # Act: call send() with a basic message
        result = notify.send("hello", level="info")

        # Assert: the function should report success
        self.assertTrue(result, "send() should return True when the server responds 200")
        mock_post.assert_called_once()  # Verify that a real HTTP call was attempted

    # -----------------------------------------------------------------------
    # Test 2: HTTP 500 response returns False without raising
    # -----------------------------------------------------------------------
    @patch("notify.load_config", return_value=MOCK_CONFIG)
    @patch("requests.post")
    def test_send_returns_false_on_http_error(self, mock_post, mock_load_config):
        """
        When requests.post returns HTTP 500, send() should return False
        without raising an exception.

        The function should degrade gracefully on server errors — a failed
        notification must never crash a SAR project's scraping run.
        """
        # Arrange: simulate a 500 Internal Server Error from ntfy
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_post.return_value = mock_response

        # Act
        result = notify.send("test message")

        # Assert: False returned, no exception raised
        self.assertFalse(result, "send() should return False on HTTP 500")

    # -----------------------------------------------------------------------
    # Test 3: ConnectionError returns False without raising
    # -----------------------------------------------------------------------
    @patch("notify.load_config", return_value=MOCK_CONFIG)
    @patch("requests.post")
    def test_send_returns_false_on_connection_error(self, mock_post, mock_load_config):
        """
        When requests.post raises ConnectionError (e.g. no internet),
        send() should return False without raising.

        Network failures are expected in offline/mobile environments.
        """
        import requests as req  # Import to reference the exception class

        # Arrange: simulate a network failure
        mock_post.side_effect = req.exceptions.ConnectionError("Network unreachable")

        # Act
        result = notify.send("test message")

        # Assert: False returned, exception swallowed
        self.assertFalse(result, "send() should return False on ConnectionError")

    # -----------------------------------------------------------------------
    # Test 4: Missing config.json returns False and logs an error
    # -----------------------------------------------------------------------
    def test_missing_config_returns_false(self):
        """
        When config.json does not exist, send() should return False and
        print an informative error rather than crashing.

        We temporarily rename config.json (if it exists) so the module
        cannot find it, then restore it after the test.
        """
        config_path = notify._CONFIG_PATH          # Use the module's own path constant
        backup_path = config_path + ".test_backup"  # Temporary backup location

        # Rename config.json to hide it from notify.py during this test
        config_existed = os.path.exists(config_path)
        if config_existed:
            shutil.move(config_path, backup_path)  # Move aside for the duration of the test

        try:
            # Act: call send() without a config file present
            result = notify.send("should fail")

            # Assert: must return False (not raise), and config.json must not exist now
            self.assertFalse(result, "send() should return False when config.json is missing")
            self.assertFalse(
                os.path.exists(config_path),
                "config.json should not exist during this test",
            )
        finally:
            # Always restore config.json, even if the assertion above failed
            if config_existed and os.path.exists(backup_path):
                shutil.move(backup_path, config_path)  # Restore the original file

    # -----------------------------------------------------------------------
    # Test 5: Convenience wrappers call send() with correct arguments
    # -----------------------------------------------------------------------
    @patch("notify.send")
    def test_convenience_wrappers_call_send(self, mock_send):
        """
        Each of the five convenience functions must call send() with the
        correct 'level' and 'tags' arguments.

        This test validates that the wrappers are correctly wired to send()
        and that they do not silently swap levels or tags.
        """
        # Configure the mock so calling the wrappers does not raise
        mock_send.return_value = True

        test_project = "test-project"
        test_message = "test msg"

        # --- info() ---
        notify.info(test_message, project=test_project)
        mock_send.assert_called_with(
            test_message,
            level="info",
            tags=["information_source"],
            project=test_project,
        )

        # --- success() ---
        notify.success(test_message, project=test_project)
        mock_send.assert_called_with(
            test_message,
            level="success",
            tags=["white_check_mark"],
            project=test_project,
        )

        # --- warning() ---
        notify.warning(test_message, project=test_project)
        mock_send.assert_called_with(
            test_message,
            level="warning",
            tags=["warning"],
            project=test_project,
        )

        # --- error() ---
        notify.error(test_message, project=test_project)
        mock_send.assert_called_with(
            test_message,
            level="error",
            tags=["rotating_light"],
            project=test_project,
        )

        # --- manual_step() ---
        notify.manual_step(test_message, project=test_project)
        mock_send.assert_called_with(
            test_message,
            level="manual_step",
            tags=["hand", "eyes"],
            project=test_project,
        )

        # Verify all five wrappers were called (5 total calls)
        self.assertEqual(mock_send.call_count, 5, "Expected exactly 5 calls to send()")

    # -----------------------------------------------------------------------
    # Test 6: manual_step priority is 'high' in the example config
    # -----------------------------------------------------------------------
    def test_manual_step_level_uses_high_priority(self):
        """
        The 'manual_step' level should map to 'high' priority in the example
        config, ensuring Android delivers a heads-up notification.

        This test reads config.json.example directly to verify the mapping
        is correct at the source of truth.
        """
        # Locate and read config.json.example (the canonical priority definition)
        example_path = os.path.join(_REPO_ROOT, "config.json.example")
        self.assertTrue(
            os.path.exists(example_path),
            "config.json.example must exist in the repo root",
        )

        with open(example_path, "r", encoding="utf-8") as fh:
            example_config = json.load(fh)

        # Extract the priority mapping
        priority_map = example_config.get("priority", {})

        # Assert that manual_step is configured as high priority
        self.assertEqual(
            priority_map.get("manual_step"),
            "high",
            "manual_step priority should be 'high' in config.json.example",
        )


if __name__ == "__main__":
    unittest.main()
