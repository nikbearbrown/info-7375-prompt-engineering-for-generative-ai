# /// script
# requires-python = ">=3.11,<3.12"
# dependencies = ["playwright==1.63.0"]
# ///
"""Record 2: follow README "Try it in mock mode" by its visible texts only, in headless Chrome.

usage: walk.py author CLONE OUT   (steps 1 to 4 and a typed question)
       walk.py ask URL QUESTION OUT   (a typed question on a demo sheet)
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

LOG: list[str] = []


def log(msg: str) -> None:
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    LOG.append(line)
    print(line, flush=True)


def body(page) -> str:  # type: ignore[no-untyped-def]
    return page.inner_text("body")


def ask(page, question: str) -> None:  # type: ignore[no-untyped-def]
    boxes = page.get_by_role("textbox")
    log(f"text boxes on the page: {boxes.count()}")
    box = boxes.first
    box.fill(question)
    box.press("Enter")
    log(f"typed and pressed Enter: {question!r}")
    page.wait_for_timeout(8000)


def author(clone: Path, out: Path) -> int:
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        page = b.new_page()
        page.on("dialog", lambda d: (log(f"dialog: {d.message!r}, accepted"), d.accept()))
        page.goto("http://localhost:5173/author")
        log("opened http://localhost:5173/author")
        page.locator("input[type=file]").set_input_files(str(clone / "fixtures/heart.png"))
        log("chose fixtures/heart.png")
        t0 = time.time()
        page.get_by_role("button", name="Make a tactile sheet").click()
        log('pressed "Make a tactile sheet"')
        page.get_by_text("Ready for review.").wait_for(timeout=180_000)
        log(f'"Ready for review." after {time.time() - t0:.1f} s')
        text = body(page)
        (out / "05-review-page.txt").write_text(text)
        log(f'"Needs you" on page: {"Needs you" in text}; septum: {"septum" in text.lower()}; '
            f'aortic arch: {"aortic arch" in text.lower()}')
        mark = page.get_by_role("button", name="Mark all parts checked")
        if mark.count() == 0:
            log('no "Mark all parts checked" button on the page')
        else:
            mark.click()
            log('pressed "Mark all parts checked"')
        page.wait_for_timeout(1500)
        confirm = page.get_by_role("button", name="Yes, mark all")
        if confirm.count():
            name = confirm.first.inner_text()
            confirm.first.click()
            log(f'pressed {name!r}')
        page.wait_for_timeout(3000)
        page.get_by_role("button", name="Publish for students").click()
        log('pressed "Publish for students"')
        link = page.get_by_text("Open version 1 in Explore")
        link.wait_for(timeout=60_000)
        (out / "06-published-page.txt").write_text(body(page))
        link.click()
        log('pressed "Open version 1 in Explore"')
        page.wait_for_timeout(3000)
        log(f"url: {page.url}")
        page.keyboard.press("Enter")
        log("pressed Enter")
        page.wait_for_timeout(5000)
        start = page.get_by_role("button", name="Start exploring")
        if start.count():
            start.first.click()
            log('pressed "Start exploring"')
            page.wait_for_timeout(5000)
        text = body(page)
        (out / "07-explore-page.txt").write_text(text)
        ask(page, "What does the left ventricle do?")
        text = body(page)
        (out / "08-explore-after-question.txt").write_text(text)
        log(f'"Questions are not working right now" on page: '
            f'{"Questions are not working right now" in text}')
        b.close()
    return 0


def ask_only(url: str, question: str, out: Path) -> int:
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        page = b.new_page()
        page.goto(url)
        log(f"opened {url}")
        page.wait_for_timeout(3000)
        page.keyboard.press("Enter")
        log("pressed Enter")
        page.wait_for_timeout(4000)
        ask(page, question)
        page.wait_for_timeout(7000)
        (out / "10-demo-sheet-answer.txt").write_text(body(page))
        b.close()
    return 0


if __name__ == "__main__":
    mode = sys.argv[1]
    try:
        if mode == "author":
            code = author(Path(sys.argv[2]), Path(sys.argv[3]))
        else:
            code = ask_only(sys.argv[2], sys.argv[3], Path(sys.argv[4]))
    except Exception as e:  # record the failure as it happened
        log(f"FAILED: {type(e).__name__}: {str(e)[:400]}")
        code = 1
    sys.exit(code)
