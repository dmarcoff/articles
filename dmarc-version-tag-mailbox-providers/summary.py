#!/usr/bin/env python3
"""Print which providers read each variant of the version tag, and what that is based on.

It reads results/v1, census/version_tag.csv and, for one check, the placement of run w1 in
../dmarc-tree-walk-mailbox-providers, and prints:

1. GlockApps' placement per provider group and case: I inbox, T tab, S spam, N not delivered (refused,
   deferred, or accepted and then not seen); a digit before the letter when a group's seeds differ.
2. The totals per case over the grouped seeds.
3. The same two policies in run w1, sent less than four hours later: the provider groups that treated a
   control differently there.
4. Which policy each provider applied to v02, v03 and v04: "read" (ended like v01, our p=none), "ignored"
   (like v00, mailpath.io's p=reject), "unclear" (like v01, but in run w1 mail under the same p=reject ended
   that way too) or "?" (the two controls look the same). Mail.ru is told apart by its replies.
5. Mailgun's final outcome per recipient domain and case, from events.csv: A accepted by the receiver with
   250 and no bounce, B bounced after the 250, R refused during the SMTP session, X deferred until Mailgun
   gave up, with counts where recipients of the same domain differed. A group that GlockApps counts as N
   while Mailgun says A accepted the message and then didn't show it.
6. The receivers' aggregate reports: the published policy each one reported, the domain it named where we read
   the XML, and whether the reports agree with section 4.
7. The domain that each refusal names, and Mail.ru's and Yandex's reasons.
8. The census: how DMARC records start in the Tranco top 100,000.

Usage: python3 summary.py   (from any folder; standard library only)
"""
import csv
import os
import re
from collections import Counter, OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, "results", "v1")
W1 = os.path.join(HERE, os.pardir, "dmarc-tree-walk-mailbox-providers", "results", "w1")

VARIANTS = OrderedDict([("v02", "v=dmarc1"), ("v03", "V=DMARC1"), ("v04", "v second")])

# GlockApps' provider groups that belong to one provider, as the article counts providers.
PROVIDERS = {
    "AOL": "Yahoo, AOL, AT&T", "att.net": "Yahoo, AOL, AT&T", "Yahoo": "Yahoo, AOL, AT&T",
    "Exchange (Office365)": "Microsoft", "Hotmail": "Microsoft", "Outlook": "Microsoft",
    "Outlook.de": "Microsoft", "Outlook.fr": "Microsoft",
    "Gmail (4 years+)": "Google", "Gmail (6 months+)": "Google", "Google Workspace (4 years+)": "Google",
    "gmx.com": "GMX, WEB.DE, mail.com", "gmx.de": "GMX, WEB.DE, mail.com", "Mail.com": "GMX, WEB.DE, mail.com",
    "Web.de": "GMX, WEB.DE, mail.com",
    "Libero.it": "Libero, Virgilio", "Virgilio.it": "Libero, Virgilio",
}

# The same for the reporters in dmarc.csv.
REPORTERS = {
    "Amazon SES": "Amazon WorkMail", "GMX Mail": "GMX, WEB.DE, mail.com", "mail.com": "GMX, WEB.DE, mail.com",
    "WEB.DE Mail": "GMX, WEB.DE, mail.com", "Microsoft 365": "Microsoft", "Outlook.com": "Microsoft",
    "Yahoo Mail": "Yahoo, AOL, AT&T",
}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def provider(group):
    return PROVIDERS.get(group, group)


def cell(counts, letters):
    used = [l for l in letters if counts[l]]
    return "".join(f"{counts[l]}{l}" if len(used) > 1 else l for l in used) or "."


def by_group(rows):
    return {(r["case"], r["provider_group"]): Counter({
        "I": int(r["inbox"]), "T": int(r["other"]), "S": int(r["spam"]), "N": int(r["not_delivered"])}) for r in rows}


def placement(rows):
    cases = list(OrderedDict.fromkeys(r["case"] for r in rows))
    groups = sorted({r["provider_group"] for r in rows}, key=str.lower)
    by = by_group(rows)
    seeds = {r["provider_group"]: int(r["seeds"]) for r in rows}

    print("=== 1. Placement four and a half hours after sending (GlockApps) ===\n")
    print(f"{'Provider group (seeds)':<34}" + "".join(f"{c:>7}" for c in cases))
    for g in groups:
        print(f"{g + ' (' + str(seeds[g]) + ')':<34}" + "".join(f"{cell(by[c, g], 'ITSN'):>7}" for c in cases))

    print(f"\n=== 2. Totals over the {sum(seeds.values())} grouped seeds ===\n")
    print(f"{'':<34}" + "".join(f"{c:>7}" for c in cases))
    for label, key in [("inbox", "I"), ("tab", "T"), ("spam", "S"), ("not delivered", "N")]:
        print(f"{label:<34}" + "".join(f"{sum(by[c, g][key] for g in groups):>7}" for c in cases))


def controls(rows, w1):
    """Returns the groups whose outcome under p=reject in run w1 was the one of p=none here."""
    by, later = by_group(rows), by_group(w1)
    groups = sorted({r["provider_group"] for r in rows}, key=str.lower)
    print("\n=== 3. The same two policies in run w1, less than four hours later ===\n")
    print("v00 and w00: mailpath.io's p=reject. v01 and w05: p=none.\n")
    blurred = set()
    same = 0
    for g in groups:
        a, b = (by["v00", g], later["w00", g]), (by["v01", g], later["w05", g])
        if a[0] == a[1] and b[0] == b[1]:
            same += 1
            continue
        print(f"{g:<14}v00 {cell(a[0], 'ITSN')}, w00 {cell(a[1], 'ITSN')}; v01 {cell(b[0], 'ITSN')}, w05 {cell(b[1], 'ITSN')}")
        if by["v00", g] != by["v01", g] and a[1] == by["v01", g]:
            blurred.add(g)
    print(f"the other {same} of {len(groups)} groups: the same outcome for each policy in both runs")
    return blurred


def final_reply(events, case, domain):
    ends = [e for e in events if e["case"] == case and e["rcpt_domain"] == domain and e["event"] != "accepted"]
    return ends[-1] if ends else None


def reason(event):
    if event["event"] == "delivered":
        return "accepted"
    if "DMARC policy" in event["reply"]:
        return "DMARC policy"
    if "spam message rejected" in event["reply"] or "suspicion of SPAM" in event["reply"]:
        return "spam"
    return event["reply"]


def verdicts(rows, events, blurred):
    by = by_group(rows)
    seeds = Counter()
    found = defaultdict(lambda: defaultdict(set))
    for g in sorted({r["provider_group"] for r in rows}, key=str.lower):
        p = provider(g)
        seeds[p] += next(int(r["seeds"]) for r in rows if r["provider_group"] == g)
        outcome = {c: cell(by[c, g], "ITSN") for c in ("v00", "v01", *VARIANTS)}
        if g == "Mail.ru":
            outcome = {c: reason(final_reply(events, c, "mail.ru")) for c in outcome}
        for c in VARIANTS:
            if outcome["v00"] == outcome["v01"]:
                v = "?"
            elif outcome[c] == outcome["v00"]:
                v = "ignored"
            elif outcome[c] == outcome["v01"]:
                v = "unclear" if g in blurred else "read"
            else:
                v = "mixed"
            found[p][c].add(v)
    result = {p: {c: "/".join(sorted(v)) for c, v in cs.items()} for p, cs in found.items()}

    print("\n=== 4. Who read which record ===\n")
    print(f"{'Provider (mailboxes)':<34}" + "".join(f"{c + ' ' + t:>15}" for c, t in VARIANTS.items()))
    order = {"read": 0, "unclear": 1, "ignored": 2, "?": 3}
    for p in sorted(result, key=lambda p: ([order.get(result[p][c], 9) for c in VARIANTS], p.lower())):
        print(f"{p + ' (' + str(seeds[p]) + ')':<34}" + "".join(f"{result[p][c]:>15}" for c in VARIANTS))
    told = [p for p in result if "?" not in result[p].values()]
    print(f"\n{len(told)} of {len(result)} providers told apart, {sum(seeds[p] for p in told)} of {sum(seeds.values())} mailboxes")
    for v in ("read", "ignored", "unclear"):
        print(f"{v:<34}" + "".join(f"{sum(result[p][c] == v for p in told):>15}" for c in VARIANTS))
    every = [p for p in told if set(result[p].values()) == {"read"}]
    none = [p for p in told if set(result[p].values()) == {"ignored"}]
    print(f"\nread all three: {'; '.join(sorted(every, key=str.lower))}")
    print(f"ignored all three: {len(none)} ({'; '.join(sorted(none, key=str.lower))})")
    return result


def outcomes(rows):
    events = defaultdict(list)
    for r in rows:
        events[r["case"], r["rcpt_domain"]].append(r)
    cases = sorted({c for c, _ in events})
    print("\n=== 5. How Mailgun's delivery ended (events.csv) ===\n")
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


def reports(rows, result):
    cases = sorted({r["case"] for r in rows})
    reporters = sorted({r["reporter"] for r in rows}, key=str.lower)
    by = {(r["reporter"], r["case"]): r for r in rows}
    print("\n=== 6. The receivers' aggregate reports (dmarc.csv) ===\n")
    print("The published policy each receiver reported. none: the case's record. reject: mailpath.io's.\n")
    print(f"{'Reporter':<16}" + "".join(f"{c:>8}" for c in cases))
    for p in reporters:
        print(f"{p:<16}" + "".join(f"{by[p, c]['published_p'] if (p, c) in by else '-':>8}" for c in cases))
    print(f"\n{'Domain named':<16}" + "".join(f"{c:>18}" for c in cases))
    for p in reporters:
        line = "".join(f"{(by[p, c]['published_domain'] or 'XML not read') if (p, c) in by else '-':>18}" for c in cases)
        print(f"{p:<16}{line}")
    agree = differ = 0
    for (p, c), r in by.items():
        if c in VARIANTS:
            same = {"read": "none", "ignored": "reject"}.get(result[REPORTERS.get(p, p)][c])
            agree += r["published_p"] == same
            differ += r["published_p"] != same
    print(f"\nv02 to v04, reports against section 4: {agree} agree, {differ} differ")
    print(f"disposition equals the published policy in {sum(r['disposition'] == r['published_p'] for r in rows)} of {len(rows)} rows")
    print(f"{sum(int(r['messages']) for r in rows)} messages in {len(rows)} rows from {len(reporters)} reporters")


def refusals(events):
    print("\n=== 7. The domain each refusal names ===\n")
    print("own: the subdomain in From. parent: mailpath.io. -: a refusal that names neither. Blank: not refused.\n")
    cases = sorted({e["case"] for e in events})
    named = defaultdict(dict)
    for e in events:
        if e["event"] != "failed" or e["severity"] != "permanent" or e["code"] == "602":
            continue
        own = re.search(re.escape(e["case"]) + r"\.mailpath\.io", e["reply"], re.I)
        parent = re.search(r"(?<![\w.])mailpath\.io", e["reply"], re.I)
        named[e["rcpt_domain"]].setdefault(e["case"], set()).add("own" if own else "parent" if parent else "-")
    print(f"{'Recipient domain':<38}" + "".join(f"{c:>8}" for c in cases))
    for d in sorted(named):
        print(f"{d:<38}" + "".join(f"{'/'.join(sorted(named[d].get(c, {''}))):>8}" for c in cases).rstrip())
    print()
    for d in ("mail.ru", "yandex.ru"):
        print(f"{d:<10} " + ", ".join(f"{c} {'accepted' if reason(e) == 'accepted' else 'refused: ' + reason(e)}"
                                      for c in cases for e in [final_reply(events, c, d)]))


def census(rows):
    print("\n=== 8. How DMARC records start in the Tranco top 100,000 (October 2026) ===\n")
    total = sum(int(r["domains"]) for r in rows)
    print(f"domains with a DMARC record: {total:,}\n")
    print(f"{'Record starts with':<20}{'domains':>9}{'own record':>12}{'higher up':>11}{'own, quarantine or reject':>27}")
    for start in OrderedDict.fromkeys(r["record_start"] for r in rows):
        rs = [r for r in rows if r["record_start"] == start]
        own = [r for r in rs if r["record"] == "own"]
        print(f"{start:<20}{sum(int(r['domains']) for r in rs):>9,}{sum(int(r['domains']) for r in own):>12,}"
              f"{sum(int(r['domains']) for r in rs if r['record'] != 'own'):>11,}"
              f"{sum(int(r['domains']) for r in own if r['policy'] in ('quarantine', 'reject')):>27,}")


def main():
    events = read(os.path.join(RUN, "events.csv"))
    placed = read(os.path.join(RUN, "glockapps.csv"))
    placement(placed)
    blurred = controls(placed, read(os.path.join(W1, "glockapps.csv")))
    result = verdicts(placed, events, blurred)
    outcomes(events)
    reports(read(os.path.join(RUN, "dmarc.csv")), result)
    refusals(events)
    census(read(os.path.join(HERE, "census", "version_tag.csv")))


if __name__ == "__main__":
    main()
