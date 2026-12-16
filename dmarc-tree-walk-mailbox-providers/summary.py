#!/usr/bin/env python3
"""Print where each case's messages ended up and which DMARC policy each receiver used.

It reads results/w1 and prints:

1. GlockApps' placement per provider group and case: I inbox, T tab, S spam, N not delivered (refused,
   deferred, or accepted and then not seen); a digit before the letter when a group's seeds differ.
2. The totals per case over the grouped seeds.
3. Which control w01 and w02 matched in each provider group: "w00" (mailpath.io's p=reject) or "w05"
   (p=none), "?" where the two controls look the same.
4. Mailgun's final outcome per recipient domain and case, from events.csv: A accepted by the receiver with
   250 and no bounce, B bounced after the 250, R refused during the SMTP session, X deferred until Mailgun
   gave up, with counts where recipients of the same domain differed. A group that GlockApps counts as N
   while Mailgun says A accepted the message and then didn't show it.
5. The receivers' aggregate reports: the policy published for parts A and C, the DMARC result for part B,
   for w01 and w02 the domain and the discovery method the receiver wrote, and the providers whose DMARC
   result for w04 is known from the headers or the reports.
6. Mail.ru's and Yandex's replies, in the run and in the follow-up.

Usage: python3 summary.py   (from any folder; standard library only)
"""
import csv
import os
from collections import Counter, OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, "results", "w1")

# GlockApps' provider groups that belong to one provider, as the article counts providers.
PROVIDERS = {
    "AOL": "Yahoo", "att.net": "Yahoo", "Yahoo": "Yahoo",
    "Exchange (Office365)": "Microsoft", "Hotmail": "Microsoft", "Outlook": "Microsoft",
    "Outlook.de": "Microsoft", "Outlook.fr": "Microsoft",
    "Gmail (4 years+)": "Google", "Gmail (6 months+)": "Google", "Google Workspace (4 years+)": "Google",
    "gmx.com": "United Internet", "gmx.de": "United Internet", "Mail.com": "United Internet",
    "Web.de": "United Internet",
    "Libero.it": "Italiaonline", "Virgilio.it": "Italiaonline",
}

# The same for the reporters in dmarc.csv.
REPORTERS = {
    "Amazon SES": "Amazon WorkMail", "GMX Mail": "United Internet", "mail.com": "United Internet",
    "WEB.DE Mail": "United Internet", "Microsoft 365": "Microsoft", "Outlook.com": "Microsoft",
    "Yahoo Mail": "Yahoo",
}


def read(name):
    with open(os.path.join(RUN, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def cell(counts, letters):
    used = [l for l in letters if counts[l]]
    return "".join(f"{counts[l]}{l}" if len(used) > 1 else l for l in used) or "."


def placement(rows):
    cases = list(OrderedDict.fromkeys(r["case"] for r in rows))
    groups = sorted({r["provider_group"] for r in rows}, key=str.lower)
    by = {(r["case"], r["provider_group"]): Counter({
        "I": int(r["inbox"]), "T": int(r["other"]), "S": int(r["spam"]), "N": int(r["not_delivered"])}) for r in rows}
    seeds = {r["provider_group"]: int(r["seeds"]) for r in rows}

    print("=== 1. Placement four hours after sending (GlockApps) ===\n")
    print(f"{'Provider group (seeds)':<34}" + "".join(f"{c:>7}" for c in cases))
    for g in groups:
        print(f"{g + ' (' + str(seeds[g]) + ')':<34}" + "".join(f"{cell(by[c, g], 'ITSN'):>7}" for c in cases))

    print(f"\n=== 2. Totals over the {sum(seeds.values())} grouped seeds ===\n")
    print(f"{'':<34}" + "".join(f"{c:>7}" for c in cases))
    for label, key in [("inbox", "I"), ("tab", "T"), ("spam", "S"), ("not delivered", "N")]:
        print(f"{label:<34}" + "".join(f"{sum(by[c, g][key] for g in groups):>7}" for c in cases))

    print("\n=== 3. The control that w01 and w02 matched ===\n")
    print("w00: mailpath.io's p=reject. w05: p=none. ?: the two look the same.\n")
    print(f"{'Provider group (seeds)':<34}{'w01':>8}{'w02':>8}")
    told = defaultdict(list)
    for g in groups:
        verdict = []
        for c in ("w01", "w02"):
            if by["w00", g] == by["w05", g]:
                verdict.append("?")
            elif by[c, g] == by["w00", g]:
                verdict.append("w00")
            elif by[c, g] == by["w05", g]:
                verdict.append("w05")
            else:
                verdict.append("mixed")
        told[tuple(verdict)].append(g)
        print(f"{g + ' (' + str(seeds[g]) + ')':<34}{verdict[0]:>8}{verdict[1]:>8}")
    print()
    total = len({PROVIDERS.get(g, g) for g in groups})
    for (a, b), gs in told.items():
        n = len({PROVIDERS.get(g, g) for g in gs})
        print(f"w01 as {a}, w02 as {b}: {sum(seeds[g] for g in gs)} of {sum(seeds.values())} mailboxes at {n} of {total} providers")

    passed = [r for r in rows if r["case"] == "w04" and r["dmarc_in_headers"]]
    print(f"\nDMARC result for w04 in the headers: "
          + ", ".join(f"{k} in {sum(int(r['seeds']) for r in passed if r['dmarc_in_headers'] == k)} mailboxes"
                      for k in sorted({r["dmarc_in_headers"] for r in passed})))


def outcomes(rows):
    events = defaultdict(list)
    for r in rows:
        events[r["case"], r["rcpt_domain"]].append(r)
    cases = sorted({c for c, _ in events})
    print("\n=== 4. How Mailgun's delivery ended (events.csv) ===\n")
    print(f"{'Recipient domain':<38}" + "".join(f"{c:>7}" for c in cases))
    totals = {c: Counter() for c in cases}
    for d in sorted({d for _, d in events}):
        line = f"{d:<38}"
        for c in cases:
            evs = events[c, d]
            delivered = sum(1 for e in evs if e["event"] == "delivered")
            perm = [e for e in evs if e["event"] == "failed" and e["severity"] == "permanent"]
            gave_up = sum(1 for e in perm if e["code"] == "602")
            # A bounce that came back after the 250 has no MX and quotes the receiver's DSN ("smtp;550 ...").
            bounced = sum(1 for e in perm if not e["mx"] and e["reply"].startswith("smtp;"))
            n = Counter({"A": delivered - bounced, "B": bounced, "R": len(perm) - gave_up - bounced, "X": gave_up})
            totals[c].update(n)
            line += f"{cell(n, 'ABRX'):>7}"
        print(line)
    print()
    for label, key in [("accepted", "A"), ("bounced after the 250", "B"), ("refused at SMTP", "R"), ("gave up", "X")]:
        print(f"{label:<38}" + "".join(f"{totals[c][key]:>7}" for c in cases))
    print(f"{'messages':<38}" + "".join(f"{sum(totals[c].values()):>7}" for c in cases))


def reports(rows, placed):
    cases = sorted({r["case"] for r in rows})
    reporters = sorted({r["reporter"] for r in rows}, key=str.lower)
    by = {(r["reporter"], r["case"]): r for r in rows}
    print("\n=== 5. The receivers' aggregate reports (dmarc.csv) ===\n")
    print("w00-w02, w05, w06: the published policy the receiver reported. w03, w04: the DMARC result.\n")
    print(f"{'Reporter':<16}" + "".join(f"{c:>8}" for c in cases))
    for p in reporters:
        line = f"{p:<16}"
        for c in cases:
            r = by.get((p, c))
            line += f"{(r['dmarc'] if c in ('w03', 'w04') else r['published_p']) if r else '-':>8}"
        print(line)
    print(f"\n{'Reporter':<16}{'domain, w01':<24}{'domain, w02':<24}discovery_method")
    for p in reporters:
        if (p, "w01") in by:
            a, b = by[p, "w01"], by[p, "w02"]
            print(f"{p:<16}{a['published_domain']:<24}{b['published_domain']:<24}{b['discovery_method'] or 'not given'}")
    results = defaultdict(set)
    for r in placed:
        if r["case"] == "w04" and r["dmarc_in_headers"]:
            results[PROVIDERS.get(r["provider_group"], r["provider_group"])].add(r["dmarc_in_headers"])
    for r in rows:
        if r["case"] == "w04":
            results[REPORTERS.get(r["reporter"], r["reporter"])].add(r["dmarc"])
    total = len({PROVIDERS.get(r["provider_group"], r["provider_group"]) for r in placed})
    print(f"\nw04's DMARC result, from headers or reports: pass at {sum(v == {'pass'} for v in results.values())} "
          f"of the {len(results)} providers where it is known, of {total}")
    print(f"\n{sum(int(r['messages']) for r in rows)} messages in {len(rows)} rows")


def kind(reply):
    if "DMARC policy" in reply:
        return "DMARC policy"
    if "spam message rejected" in reply or "suspicion of SPAM" in reply:
        return "spam"
    if "sender verification failed" in reply:
        return "MAIL FROM domain"
    return reply


def replies(events, followup):
    print("\n=== 6. What Mail.ru and Yandex gave as the reason ===\n")
    print("The run:")
    for d in ("mail.ru", "yandex.ru"):
        ends = {e["case"]: e for e in events if e["rcpt_domain"] == d and e["event"] != "accepted"}
        print(f"  {d:<10} " + ", ".join(
            f"{c} {'accepted' if e['event'] == 'delivered' else 'refused: ' + kind(e['reply'])}" for c, e in sorted(ends.items())))
    print("\nThe follow-up:")
    for r in sorted(followup, key=lambda r: r["id"]):
        print(f"  {r['id']}  {r['recipient_domain']:<10} MAIL FROM {r['mail_from_domain']:<16} From {r['header_from']:<20} "
              f"refused: {kind(r['reply'])}")


def main():
    events = read("events.csv")
    placed = read("glockapps.csv")
    placement(placed)
    outcomes(events)
    reports(read("dmarc.csv"), placed)
    replies(events, read("followup.csv"))


if __name__ == "__main__":
    main()
