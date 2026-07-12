"""Strip HTML markup to plain text.

RSS `<description>` and similar snippets often carry HTML; readers use this so
the pipeline downstream never sees tags.
"""

from bs4 import BeautifulSoup


def html_to_text(html: str) -> str:
    """Return the visible text of an HTML fragment, whitespace-joined."""
    return BeautifulSoup(html, "lxml").get_text(separator=" ", strip=True)
