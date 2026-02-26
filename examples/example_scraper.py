"""
example_scraper.py — Shows how a SAR (Search-and-Report) project calls notify.py.

This file is NOT imported by any other module.  It is a standalone reference
showing the recommended notification pattern for a web scraping project.

Copy the relevant snippets into your own project's run.py and adapt as needed.
"""

import sys    # For sys.path manipulation to locate notify.py
import os     # For building paths

# ---------------------------------------------------------------------------
# IMPORTING notify.py FROM ANOTHER PROJECT
#
# ntfy-monitor is not currently a pip-installable package, so we use
# sys.path.insert() to make it importable from any location.
#
# Replace '/path/to/ntfy-monitor' with the actual path on your machine.
# A future improvement would package notify.py so this hack is unnecessary.
# ---------------------------------------------------------------------------

# Point Python to the ntfy-monitor directory so `import notify` succeeds
NTFY_MONITOR_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.abspath(NTFY_MONITOR_PATH))

import notify  # The ntfy notification module


# ---------------------------------------------------------------------------
# Example: a fictional ThriftTracker scraper
# ---------------------------------------------------------------------------

PROJECT_NAME = "ThriftTracker"  # This name appears in every notification title


def run_scrape(search_url):
    """
    Simulate a scraping run with ntfy notifications at key lifecycle points.

    In a real project this function would:
      - Fetch HTML pages
      - Parse listings with BeautifulSoup or similar
      - Store results to a database or CSV
      - Detect login walls or CAPTCHAs
      - Return the count of new items found

    Args:
        search_url (str): The URL to scrape.

    Returns:
        int: Number of new items found, or -1 on failure.
    """

    # ------------------------------------------------------------------
    # 1. NOTIFY: Scrape is starting
    #    Send an info notification so the user knows the run has begun.
    #    Useful when you start long overnight runs.
    # ------------------------------------------------------------------
    notify.info(
        f"Scrape started for: {search_url}",
        project=PROJECT_NAME,
    )

    try:
        # ---------------------------------------------------------------
        # Simulate the scraping work (replace with real logic)
        # ---------------------------------------------------------------

        pages_fetched = 0  # Track progress for the notification message
        new_items = []     # Accumulate newly found listings

        # --- Fictional scraping loop ---
        for page_num in range(1, 4):  # Pretend there are 3 pages
            pages_fetched += 1

            # Simulate a CAPTCHA wall on page 2
            if page_num == 2:
                # ------------------------------------------------------------
                # 2. NOTIFY: Manual step required (CAPTCHA or login wall)
                #    High-priority notification — user must act immediately.
                #    The automated run cannot continue without human intervention.
                # ------------------------------------------------------------
                notify.manual_step(
                    f"CAPTCHA detected on page {page_num} of {search_url}. "
                    "Please solve it and re-run.",
                    project=PROJECT_NAME,
                )
                # In a real script you might pause here, raise an exception,
                # or return a special sentinel value.  For this example we
                # just skip the captcha page and continue.
                continue

            # Simulate finding 7 new items on other pages
            new_items.extend([f"item_{page_num}_{i}" for i in range(7)])

        # ---------------------------------------------------------------
        # 3. NOTIFY: Scrape completed successfully
        #    Include the item count so the user knows at a glance whether
        #    the run was productive.
        # ---------------------------------------------------------------
        notify.success(
            f"Scrape complete — {len(new_items)} new listings found "
            f"({pages_fetched} pages fetched).",
            project=PROJECT_NAME,
        )

        return len(new_items)  # Return the count for the caller

    except ConnectionError as exc:
        # ---------------------------------------------------------------
        # 4. NOTIFY: Network error
        #    Urgent notification so the user can diagnose quickly.
        # ---------------------------------------------------------------
        notify.error(
            f"Network error during scrape: {exc}",
            project=PROJECT_NAME,
        )
        return -1  # Signal failure to the caller

    except Exception as exc:
        # ---------------------------------------------------------------
        # 5. NOTIFY: Unexpected exception
        #    Catch-all to ensure the user is always notified of failures,
        #    even ones we didn't anticipate when writing the scraper.
        # ---------------------------------------------------------------
        notify.error(
            f"Unexpected error during scrape: {type(exc).__name__}: {exc}",
            project=PROJECT_NAME,
        )
        return -1  # Signal failure to the caller


# ---------------------------------------------------------------------------
# Run the example when executed directly
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Demonstrate the scraper with a fictional URL
    result = run_scrape("https://example.com/search?q=thrift+finds")

    if result >= 0:
        print(f"Scrape finished with {result} new items.")
    else:
        print("Scrape failed. Check notifications on your phone for details.")
