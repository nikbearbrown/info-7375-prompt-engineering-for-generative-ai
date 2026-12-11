"""Run jobwatch/postingfacts.py over one saved capture and print aggregate counts.

Usage, from the JS5 folder:  python3 -B evidence/readers/reader_counts.py runs/<capture-run-id>

Reads saved files only: no network, and no filter or gate runs. Each body is checked against
the sha256 in the run's trace.json by jobwatch.corpus.load."""

import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from jobwatch import corpus, evidence  # noqa: E402
from jobwatch.postingfacts import authorization, pay_ranges  # noqa: E402

KINDS = ("sponsors", "hedged", "does-not-sponsor", "citizen-or-clearance", "unclassified")


def main(run_dir):
    items, boards = corpus.load(run_dir)
    print(f"capture: {run_dir}; " + ", ".join(f"{b['board']} {b['count']}" for b in boards))
    postings_by_sentence = collections.Counter()
    unusual = []
    for board in [b["board"] for b in boards]:
        mine = [item for item in items if item.board == board]
        with_pay, currencies, overall = 0, collections.Counter(), collections.Counter()
        for item in mine:
            text = evidence.plain(item.description)
            ranges = pay_ranges(text)
            with_pay += bool(ranges)
            currencies.update(r.currency or "$ (no code)" for r in ranges)
            for r in ranges:
                if r.low_cents < 2_000_000 or r.high_cents > 3 * r.low_cents:
                    unusual.append((board, item.key, text[max(0, r.start - 40):r.end]))
            found = authorization(text)
            overall[found.overall] += 1
            postings_by_sentence.update({(s.kind, s.sentence[:150]) for s in found.statements})
        print(f"\n{board}: {len(mine)} postings")
        print(f"  pay: {with_pay} with at least one range, {len(mine) - with_pay} with none"
              f" ('no pay stated'); ranges by currency: {dict(currencies.most_common())}")
        print(f"  authorization, overall reading: {dict(overall.most_common())}")
    print("\nRanges under $20,000 at the low end, or with a high end over 3x the low end"
          " (each as the posting states it, with the 40 characters before it):")
    for board, key, context in unusual:
        print(f"  {board} {key} | {context}")
    print("\nEach statement the reader found, by kind (first 150 characters), with the number"
          " of postings that carry it:")
    for kind in KINDS:
        rows = sorted(((n, s) for (k, s), n in postings_by_sentence.items() if k == kind),
                      key=lambda row: (-row[0], row[1]))
        print(f"\n[{kind}] {len(rows)} distinct")
        for n, sentence in rows:
            print(f"  {n:4} | {sentence}")


if __name__ == "__main__":
    main(sys.argv[1])
