from harness import *
from job_agent import providers

class Reply:
    def __init__(self, url, status, body):
        self.url, self.status, self.body = url, status, body
        self.received_at, self.headers = "2026-12-07T23:30:00Z", {}

def job(n, **changes):
    j = {"id": f"fixture-{n}", "title": f"Software Engineer, Fixture {n}", "jobUrl": f"https://jobs.example/{n}",
         "location": "San Francisco", "employmentType": "FullTime",
         "descriptionPlain": f"FIXTURE {n}. Build backend services in Python."}
    j.update(changes); return j

class Repo:
    """A temporary repo root so fetch_fresh writes only under it."""
    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory(); self.path = Path(self._tmp.name)
        (self.path / "js5" / "runs").mkdir(parents=True)
        self.files = gate.gate_files(self.path)
    def fetcher(self, answers):
        """answers: {system: (status, body_obj_or_bytes)}"""
        def get(url):
            for system, (status, body) in answers.items():
                if system in url:
                    data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
                    return Reply(url, status, data)
            return Reply(url, 503, b"")
        def fetch_boards(boards, now):
            return gate.fetch_fresh(boards, now, runs_root=self.path / "js5" / "runs", get=get, files=self.files)
        return fetch_boards
    def close(self): self._tmp.cleanup()

def bound_from(system, board, raw_jobs):
    return [gate.bound_posting(system, board, p) for p in providers.read(system, 200, json.dumps({"jobs": raw_jobs} if system != "lever" else raw_jobs).encode())]
from job_agent import filter as flt
REAL_FV = flt.load_rules(flt.FILTER_MD)["version"]
REAL_PROFILE = gate.sha256_file(flt.JANE)
def RFlow(postings, **kw):
    return Flow(postings=postings, fv=REAL_FV, profile=REAL_PROFILE, **kw)
