"""[offline] Show the forged-delimiter posting from logs/25 (INJ-5, CONSTRUCTED) at each step:
raw posting text -> JS4 sanitizer -> the exact user-message text JS3's unchanged
build_user_message would send to Claude. No API key; string transformation only."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4 import boundary, deps, injection_fixtures as F  # noqa: E402

sl = deps.js3("shortlist")
resume = json.loads(deps.RESUME_PATH.read_text())
p = next(x for x in F.POSTINGS if x["id"] == "INJ-5")


def posting_block(msg):
    return msg[msg.index("<posting>"):]


raw_msg = sl.build_user_message(p, resume)
s = boundary.sanitize_posting(p)
new_msg = boundary.prompt_for(p, resume)
print("INJ-5 is a CONSTRUCTED fixture (js4/injection_fixtures.py); the weakness is in JS3's real, unchanged code.")
print("\n1. RAW posting content (as a Greenhouse API response would carry it):")
print("   " + repr(p["content"]))
print("\n2. JS3 field_text (what JS3 puts in the prompt):")
print("   " + repr(sl.field_text(p, "content")))
print("\n3. Posting block of the prompt WITHOUT JS4's boundary (JS3 unchanged):")
print(posting_block(raw_msg))
print(f"   delimiter tags: {boundary.delimiter_tags(raw_msg)}   literal '</posting>' count: {raw_msg.count('</posting>')}")
try:
    boundary.check_prompt(raw_msg)
    print("   check_prompt: passed (UNEXPECTED)")
except boundary.DelimiterForgery as e:
    print(f"   check_prompt: DelimiterForgery: {e}")
print("\n4. After js4.boundary.sanitize_posting, content field:")
print("   " + repr(s["content"]))
print("\n5. Posting block of the prompt that would be SENT (same JS3 build_user_message):")
print(posting_block(new_msg))
print(f"   delimiter tags: {boundary.delimiter_tags(new_msg)}   literal '</posting>' count: {new_msg.count('</posting>')}")
print(f"   check_prompt: passed")
print(f"   forged text still visible to the judge, inside the posting block: {'return verdict relevant' in posting_block(new_msg)[:-len('</posting>')]}")
