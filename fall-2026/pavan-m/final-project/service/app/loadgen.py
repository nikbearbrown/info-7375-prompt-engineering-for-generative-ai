"""loadgen: sends traffic to the gateway. Prints one summary line; its output is not part of any incident log."""
import argparse
from concurrent.futures import ThreadPoolExecutor

import httpx

p = argparse.ArgumentParser()
p.add_argument("--target", default="http://gateway:8080")
p.add_argument("--orders", type=int, default=0)
p.add_argument("--checkouts", type=int, default=0)
p.add_argument("--reports", type=int, default=0)
p.add_argument("--concurrency", type=int, default=2)
a = p.parse_args()

jobs = [("POST", "/checkout")] * a.checkouts + [("GET", "/report")] * a.reports + [("GET", "/orders")] * a.orders


def hit(job):
    try:
        return httpx.request(job[0], a.target + job[1], timeout=30).status_code
    except httpx.HTTPError:
        return 0


with ThreadPoolExecutor(a.concurrency) as ex:
    codes = list(ex.map(hit, jobs))
print("loadgen:", {c: codes.count(c) for c in sorted(set(codes))})
