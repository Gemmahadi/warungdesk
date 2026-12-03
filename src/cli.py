#!/usr/bin/env python3
"""WarungDesk CLI.

Penggunaan:
  python3 src/cli.py triage "teks tiket"
  python3 src/cli.py batch data/tickets.csv [--limit N]
  python3 src/cli.py draft "teks tiket"
"""
import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from agent import draft_reply, queue_draft, triage  # noqa: E402


def cmd_triage(args):
    r = triage(args.text)
    print(json.dumps({"text": args.text, **r}, ensure_ascii=False, indent=2))


def cmd_draft(args):
    d = draft_reply({"text": args.text})
    print(d["draft"])
    print("\nSitasi KB:")
    for c in d["citations"]:
        print("  - [%s] %s (skor %.3f)" % (c["id"], c["title"], c["score"]))
    if args.queue:
        queue_draft({"text": args.text}, d)
        print("\nDraf disimpan ke antrean persetujuan (outbox.jsonl, status draft).")


def cmd_batch(args):
    rows = list(csv.DictReader(open(args.csv, encoding="utf-8")))
    if args.limit:
        rows = rows[:args.limit]
    n_ok = 0
    for row in rows:
        r = triage(row["text"])
        ok = r["category"] == row["category"]
        n_ok += ok
        print("%s | benar=%-10s pred=%-10s prio=%-7s conf=%.2f | %s"
              % (row["id"], row["category"], r["category"], r["priority"],
                 r["confidence"], row["text"][:60]))
    print("\nAkurasi batch: %d/%d = %.4f" % (n_ok, len(rows), n_ok / len(rows)))


def main():
    p = argparse.ArgumentParser(description="WarungDesk CLI")
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("triage")
    t.add_argument("text")
    t.set_defaults(fn=cmd_triage)
    d = sub.add_parser("draft")
    d.add_argument("text")
    d.add_argument("--queue", action="store_true",
                   help="simpan draf ke antrean persetujuan")
    d.set_defaults(fn=cmd_draft)
    b = sub.add_parser("batch")
    b.add_argument("csv")
    b.add_argument("--limit", type=int, default=None)
    b.set_defaults(fn=cmd_batch)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
