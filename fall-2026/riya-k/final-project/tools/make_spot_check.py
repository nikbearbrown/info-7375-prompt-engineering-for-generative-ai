"""Hand spot-check of the answer key against RAW ROWS (no SQL needed). Writes eval/spot-check.html.

    python3 tools/make_spot_check.py
Each card shows the raw table rows a question depends on (plain row listings, no aggregates computed for the checker),
the gold answer, and asks the checker to count or add by hand (calculator allowed) and compare. This is a third method,
independent of both the gold SQL and the plain-Python recompute.
"""
import html, json, sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
con = sqlite3.connect(f"file:{ROOT/'data'/'Chinook_Sqlite.sqlite'}?mode=ro", uri=True)
ROCK = "(SELECT il.InvoiceId FROM InvoiceLine il JOIN Track t ON t.TrackId=il.TrackId JOIN Genre g ON g.GenreId=t.GenreId WHERE g.Name='Rock')"
CARDS = [
 ("Q01", "How many customers are there?", "59",
  "Count the rows (they are numbered).", ["#", "First", "Last", "Country"],
  "SELECT ROW_NUMBER() OVER (ORDER BY CustomerId), FirstName, LastName, Country FROM Customer"),
 ("Q02", "Which 5 countries have the most customers?", "USA 13, Canada 8, Brazil 5, France 5, Germany 4",
  "Rows are sorted by country. Count customers per country for USA, Canada, Brazil, France, Germany, and check no other "
  "country has 4 or more. Is it fair that Brazil and France (a tie) could come in either order?",
  ["Country", "First", "Last"], "SELECT Country, FirstName, LastName FROM Customer ORDER BY Country, LastName"),
 ("Q05", "Which employee supports the most customers?", "Jane Peacock, 21",
  "Rows are sorted by support employee. Count the customers for each employee.",
  ["Support employee", "Customer"],
  "SELECT e.FirstName||' '||e.LastName, c.FirstName||' '||c.LastName FROM Customer c JOIN Employee e ON e.EmployeeId=c.SupportRepId ORDER BY 1, 2"),
 ("H09", "How many employees have nobody reporting to them?", "5",
  "Each row shows an employee and who they report to. Count the employees whose name never appears in the 'reports to' column.",
  ["Employee", "Title", "Reports to"],
  "SELECT e.FirstName||' '||e.LastName, e.Title, COALESCE(m.FirstName||' '||m.LastName,'(nobody)') FROM Employee e LEFT JOIN Employee m ON m.EmployeeId=e.ReportsTo ORDER BY e.EmployeeId"),
 ("H19", "Who was the earliest-hired employee, and who is their manager?", "Jane Peacock; manager Nancy Edwards",
  "Find the earliest hire date, then read who that person reports to.",
  ["Employee", "Hire date", "Reports to"],
  "SELECT e.FirstName||' '||e.LastName, substr(e.HireDate,1,10), COALESCE(m.FirstName||' '||m.LastName,'(nobody)') FROM Employee e LEFT JOIN Employee m ON m.EmployeeId=e.ReportsTo ORDER BY e.EmployeeId"),
 ("D10", "Revenue (sum of invoice totals) from invoices with at least one Rock track: the Germany part", "Germany 102.96",
  "These are Germany's invoices that contain a Rock track. Add up the Total column ONCE per invoice (calculator is fine). "
  "Then look at the 'Rock lines' column: the fan-out mistake adds each Total once PER ROCK LINE instead. What would that give?",
  ["Invoice", "Date", "Total", "Rock lines on it"],
  f"SELECT i.InvoiceId, substr(i.InvoiceDate,1,10), i.Total, (SELECT COUNT(*) FROM InvoiceLine il JOIN Track t ON t.TrackId=il.TrackId JOIN Genre g ON g.GenreId=t.GenreId WHERE g.Name='Rock' AND il.InvoiceId=i.InvoiceId) FROM Invoice i WHERE i.BillingCountry='Germany' AND i.InvoiceId IN {ROCK} ORDER BY i.InvoiceId"),
 ("H13", "Which billing city has the highest total revenue? (the Prague part)", "Prague 90.24",
  "These are all invoices billed to Prague. Add up the Total column. (This checks Prague's total, not that it is the highest.)",
  ["Invoice", "Date", "Total"],
  "SELECT InvoiceId, substr(InvoiceDate,1,10), Total FROM Invoice WHERE BillingCity='Prague' ORDER BY InvoiceId"),
 ("H04", "Customers who spent more than $45 in total (the Helena Holý part)", "Helena Holý 49.62",
  "These are all of Helena Holý's invoices. Add up the Total column. Is it more than 45?",
  ["Invoice", "Date", "Total"],
  "SELECT i.InvoiceId, substr(i.InvoiceDate,1,10), i.Total FROM Invoice i JOIN Customer c ON c.CustomerId=i.CustomerId WHERE c.FirstName='Helena' AND c.LastName='Holý' ORDER BY i.InvoiceId"),
]
e = html.escape
out = ["<!DOCTYPE html><html><head><meta charset='utf-8'><title>gtsql spot check</title><style>"
       "body{font:15px/1.5 -apple-system,Helvetica,Arial,sans-serif;max-width:900px;margin:24px auto;padding:0 16px}"
       ".c{border:2px solid #222;padding:10px 14px;margin:16px 0}table{border-collapse:collapse}td,th{border:1px solid #bbb;"
       "padding:2px 8px;font-size:13px}th{background:#eee}.top{position:sticky;top:0;background:#fff;padding:8px 0;"
       "border-bottom:2px solid #000}input[type=text]{width:240px}textarea{width:100%;height:44px}.ans{background:#eef6ff;padding:4px 8px}"
       "</style></head><body><div class='top'><b>Answer-key spot check (raw rows)</b> · done: <span id=n>0</span>/8 · "
       "<button onclick=dl()>Download my spot check (JSON)</button></div>"
       "<p>For each card: do the counting or adding yourself from the rows shown (a calculator is fine), type what you got, "
       "compare with the answer key, and say in a sentence what you did. No SQL needed.</p>"]
for cid, q, gold, how, cols, sql in CARDS:
    rows = con.execute(sql).fetchall()
    t = "<tr>" + "".join(f"<th>{e(c)}</th>" for c in cols) + "</tr>" + "".join(
        "<tr>" + "".join(f"<td>{e(str(v))}</td>" for v in r) + "</tr>" for r in rows)
    out.append(f"<div class='c'><b>{cid}</b> · {e(q)}<p class='ans'>Answer key says: <b>{e(gold)}</b></p>"
               f"<p><b>How to check:</b> {e(how)}</p><table>{t}</table>"
               f"<p>What I got: <input type=text id='g_{cid}'></p><p>"
               + "".join(f"<label><input type=radio name={cid} value={v} onchange=cnt()> {v}</label> "
                         for v in ("matches", "does not match", "unsure"))
               + f"</p><textarea id='w_{cid}' placeholder='what I did and what I saw, in my words'></textarea></div>")
ids = json.dumps([c[0] for c in CARDS])
out.append(f"""<script>const IDS={ids};
function cnt(){{document.getElementById('n').textContent=IDS.filter(i=>document.querySelector('input[name='+i+']:checked')).length}}
function dl(){{const c={{}};for(const i of IDS){{const r=document.querySelector('input[name='+i+']:checked');
c[i]={{verdict:r?r.value:null,i_got:document.getElementById('g_'+i).value,why:document.getElementById('w_'+i).value}}}}
const rec={{method:'raw rows, counted/added by hand',checker_name:prompt('Your full name'),downloaded:new Date().toISOString(),checks:c}};
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(rec,null,1)]));
a.download='gtsql-spot-check.json';a.click()}}</script></body></html>""")
(ROOT / "eval" / "spot-check.html").write_text("\n".join(out))
print("wrote eval/spot-check.html")
