"""The read-only DuckDB tool (CONTRACT.md > Tools).

Data files are checked by the Policy, loaded into in-memory tables, and then external
access is switched off and the configuration locked: after __init__, no query can read
or write a file, whatever SQL reaches the connection.
"""

from __future__ import annotations

from pathlib import Path

import duckdb

from sf import spec as SP
from sf.policy import Policy


class Sandbox:
    def __init__(self, paths: dict, policy: Policy):
        self.policy = policy
        self._con = duckdb.connect(":memory:")
        self._con.execute("set threads = 1")
        for name, path in paths.items():
            real = policy.check_read(path)
            self._con.execute(
                f"create table {SP._q(name)} as select * rename (file_row_number as _rid) "
                f"from read_parquet('{real.as_posix()}', file_row_number = true)")
        self._con.execute("set enable_external_access = false")
        self._con.execute("set lock_configuration = true")

    # ---- reads -------------------------------------------------------------------------------

    def tables(self) -> list[str]:
        return [r[0] for r in self._con.execute("select table_name from information_schema.tables").fetchall()]

    def columns(self, table: str) -> dict:
        rows = self._con.execute(f"describe {SP._q(table)}").fetchall()
        return {r[0]: r[1] for r in rows if r[0] != "_rid"}

    def row_count(self, table: str) -> int:
        return self._con.execute(f"select count(*) from {SP._q(table)}").fetchone()[0]

    def failing(self, spec: dict, table: str) -> int:
        """Failing-row count for a validated spec (validated again here against this table)."""
        s = SP.validate(spec, self.columns(table))
        return int(self._con.execute(SP.compile_sql(s, table)).fetchone()[0])

    def table_digest(self, table: str) -> str:
        T = SP._q(table)
        return self._con.execute(
            f"select md5(string_agg(cast(x as varchar), '|' order by x._rid)) from {T} as x").fetchone()[0]

    def diff_rows(self, a: str, b: str) -> int:
        A, B = SP._q(a), SP._q(b)
        return self._con.execute(
            f"select count(*) from {A} as l full outer join {B} as r on l._rid = r._rid "
            f"where l._rid is null or r._rid is null or cast(l as varchar) <> cast(r as varchar)").fetchone()[0]

    def profile(self, table: str, top: int = 15) -> dict:
        T = SP._q(table)
        out = {"table": table, "rows": self.row_count(table), "columns": {}}
        for c, typ in self.columns(table).items():
            C = SP._q(c)
            nulls, distinct, lo, hi = self._con.execute(
                f"select count(*) - count({C}), count(distinct {C}), cast(min({C}) as varchar), cast(max({C}) as varchar) "
                f"from {T}").fetchone()
            col = {"type": typ, "nulls": nulls, "distinct": distinct, "min": lo, "max": hi}
            if distinct <= top:
                col["values"] = [[str(v), n] for v, n in self._con.execute(
                    f"select cast({C} as varchar), count(*) from {T} where {C} is not null group by 1 order by 2 desc, 1"
                ).fetchall()]
            if any(typ.upper().startswith(n) for n in SP.NUMERIC):
                q = self._con.execute(f"select quantile_cont({C}, [0.001, 0.01, 0.5, 0.99, 0.999]) from {T}").fetchone()[0]
                col["quantiles"] = {"p0.1": q[0], "p1": q[1], "p50": q[2], "p99": q[3], "p99.9": q[4]} if q else None
            out["columns"][c] = col
        return out

    # ---- writes inside memory only (used by sf.faults) ------------------------------------------

    def _exec(self, sql: str, params=None):
        return self._con.execute(sql, params or [])

    def rids(self, table: str) -> list[int]:
        return [r[0] for r in self._con.execute(f"select _rid from {SP._q(table)} order by _rid").fetchall()]
