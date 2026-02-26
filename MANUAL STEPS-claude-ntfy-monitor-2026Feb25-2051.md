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
