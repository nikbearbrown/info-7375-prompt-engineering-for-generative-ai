import sys
from datetime import date

d = date.fromisoformat(sys.argv[1])
print(f"{d:%A}, {d.day} {d:%B %Y}")
