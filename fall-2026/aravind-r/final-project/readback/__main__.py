"""Command line: python3 -m readback <command> ..."""
import argparse
import sys

from . import ami


def main(argv=None):
    ap = argparse.ArgumentParser(prog="readback")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("convert-ami", help="copy the AMI case study into the generic input format")
    p.add_argument("--source", default="_source", help="read-only snapshot (default: _source)")
    p.add_argument("--out", default="data/ami", help="output folder (default: data/ami)")

    args = ap.parse_args(argv)
    if args.cmd == "convert-ami":
        try:
            written = ami.convert(args.source, args.out)
        except ami.ConvertError as e:
            print(f"convert-ami: refused: {e}", file=sys.stderr)
            return 2
        for rel, status in written:
            print(f"{status}\t{rel}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
