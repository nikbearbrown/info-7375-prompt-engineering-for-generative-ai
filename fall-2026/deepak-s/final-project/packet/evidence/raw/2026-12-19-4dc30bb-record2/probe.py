# /// script
# requires-python = ">=3.11,<3.12"
# dependencies = ["playwright==1.63.0"]
# ///
import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    page = b.new_page()
    page.on("dialog", lambda d: (print("DIALOG", repr(d.message)), d.dismiss()))
    page.goto("http://localhost:5173/author")
    page.locator("input[type=file]").set_input_files("/tmp/tt-record2/fixtures/heart.png")
    page.get_by_role("button", name="Make a tactile sheet").click()
    page.get_by_text("Ready for review.").wait_for(timeout=120000)
    t = page.inner_text("body")
    i = t.find("Publish for students")
    print("BEFORE publish area:", t[max(0, i-600):i+400])
    page.get_by_role("button", name="Mark all parts checked").click()
    page.wait_for_timeout(1500)
    print("BUTTONS:", [x.inner_text() for x in page.get_by_role("button").all()][:60])
    t2 = page.inner_text("body")
    i = t2.find("Mark all")
    print("AFTER:", t2[max(0, i-300):i+900])
    b.close()
