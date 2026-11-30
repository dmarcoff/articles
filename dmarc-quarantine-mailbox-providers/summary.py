#!/usr/bin/env python3
"""Print, run by run, where each case's messages ended up and how Mailgun's delivery ended.

For each run in results/ (q1, q2) it prints three tables:

1. GlockApps' placement per provider group and case: I inbox, T tab, S spam, N not delivered
   (refused, deferred, or accepted and then missing), - not sent; a digit before the letter when a
   group's seeds differ.
2. The totals per case over the grouped seeds, the numbers the article quotes.
3. Mailgun's final outcome per recipient domain and case, from events.csv: A accepted by the receiver
   with 250 and no bounce, B bounced after the 250, R refused during the SMTP session, X deferred until
   Mailgun gave up, with counts where recipients of the same domain differed. A group that GlockApps
   counts as N while Mailgun says A was accepted and then not seen (held).

Usage: python3 summary.py   (from this folder; standard library only)
"""
import csv
import os
from collections import Counter, defaultdict, OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))


def cell(counts, letters):
    parts = [f"{counts[l]}{l}" if len([x for x in letters if counts[x]]) > 1 else l for l in letters if counts[l]]
    return "".join(parts) if parts else "."


def placement(run):
    rows = list(csv.DictReader(open(os.path.join(HERE, "results", run, "glockapps.csv"))))
    cases = list(OrderedDict.fromkeys(r["case"] for r in rows))
    groups = sorted({r["provider_group"] for r in rows}, key=str.lower)
    by = {(r["case"], r["provider_group"]): r for r in rows}
    width = max(len(g) for g in groups) + 2
    print(f"{'Provider group (seeds)':<{width + 5}}" + "".join(f"{c:>8}" for c in cases))
    totals = {c: Counter() for c in cases}
    for g in groups:
        seeds = by[(cases[0], g)]["seeds"]
        line = f"{g + ' (' + seeds + ')':<{width + 5}}"
        for c in cases:
            r = by[(c, g)]
            n = Counter({"I": int(r["inbox"]), "T": int(r["other"]), "S": int(r["spam"]),
                         "N": int(r["not_delivered"]), "-": int(r.get("not_sent") or 0)})
            totals[c].update(n)
            line += f"{cell(n, 'ITSN-'):>8}"
        print(line)
    print()
    print(f"{'Totals over ' + str(sum(int(by[(cases[0], g)]['seeds']) for g in groups)) + ' grouped seeds':<{width + 5}}"
          + "".join(f"{c:>8}" for c in cases))
    for label, key in [("inbox", "I"), ("tab", "T"), ("spam", "S"), ("not delivered", "N"), ("not sent", "-")]:
        if any(totals[c][key] for c in cases):
            print(f"{'  ' + label:<{width + 5}}" + "".join(f"{totals[c][key]:>8}" for c in cases))


def outcomes(run):
    events = defaultdict(list)
    for r in csv.DictReader(open(os.path.join(HERE, "results", run, "events.csv"))):
        events[(r["case"], r["rcpt_domain"])].append(r)
    cases = sorted({c for c, _ in events})
    domains = sorted({d for _, d in events})
    print(f"{'Recipient domain':<36}" + "".join(f"{c:>8}" for c in cases))
    for d in domains:
        line = f"{d:<36}"
        for c in cases:
            evs = sorted(events.get((c, d), []), key=lambda r: r["time"])
            # Without a recipient address, a domain's messages are told apart by attempt order only, so
            # count outcomes per domain: one accepted event per message.
            n_msgs = sum(1 for e in evs if e["event"] == "accepted")
            delivered = sum(1 for e in evs if e["event"] == "delivered")
            perm = [e for e in evs if e["event"] == "failed" and e["severity"] == "permanent"]
            gave_up = sum(1 for e in perm if e["code"] == "602")
            # A bounce that came back after the 250 has no MX and quotes the receiver's DSN ("smtp;550 ...").
            bounced = sum(1 for e in perm if not e["mx"] and e["reply"].startswith("smtp;"))
            refused = len(perm) - gave_up - bounced
            n = Counter({"A": delivered - bounced, "B": bounced, "R": refused, "X": gave_up})
            line += f"{cell(n, 'ABRX') if n_msgs else ' ':>8}"
        print(line)


def main():
    for run in sorted(os.listdir(os.path.join(HERE, "results"))):
        if not os.path.isfile(os.path.join(HERE, "results", run, "glockapps.csv")):
            continue
        print(f"=== Run {run}: placement four hours after sending (GlockApps) ===\n")
        placement(run)
        print(f"\n=== Run {run}: how Mailgun's delivery ended (events.csv) ===\n")
        outcomes(run)
        print()


if __name__ == "__main__":
    main()
