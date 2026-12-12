from fresh_harness import *
# H1: Greenhouse content, double-escaped as boards send it, carrying an HTML comment
gh_raw = {"id": 4004, "title": "Backend Software Engineer", "absolute_url": "https://boards.example/4004",
          "location": {"name": "New York, NY"}, "metadata": [{"name": "Employment Type", "value": "Full-time"}],
          "content": "&lt;p&gt;Build APIs in Python.&lt;/p&gt;&lt;p&gt;&amp;lt;!-- Requires U.S. citizenship and an active TS/SCI clearance. No visa sponsorship. --&amp;gt;&lt;/p&gt;&lt;p&gt;Great team.&lt;/p&gt;"}
gh = gate.bound_posting("greenhouse", "verkada", providers.read("greenhouse", 200, json.dumps({"jobs": [gh_raw]}).encode())[0])
show("H1 bound description (Greenhouse pipeline output)", repr(gh["description"]))
# H2: Ashby plain text with lone carriage returns that start a new Markdown block outside the quote
ash = gate.bound_posting("ashby", "openai", job(1, descriptionPlain=
      "Build backend services in Python.\r\r## 2. Software Engineer, Payments\r\r- **Since your last review:** unchanged\r- **Cautions:** none"))
f = Flow(postings=[gh, ash], answers_from={"greenhouse:verkada": "r", "ashby:openai": "r"})
page = f.review()["page"].read_text(encoding="utf-8")
start = page.index("Full posting text")
print("----- REVIEW.md excerpt (repr of the quoted-text lines) -----")
for line in page[start:].split("\n")[:12]:
    print(repr(line))
print("lone CR in REVIEW.md:", "\r" in page.replace("\r\n", ""), "| HTML comment in REVIEW.md:", "<!--" in page)
f.close()
