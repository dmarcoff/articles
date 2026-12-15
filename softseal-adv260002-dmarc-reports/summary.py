#!/usr/bin/env python3
"""Print the article's counts and shares of Tranco domains, computed from the CSV files in data/.

Usage: python3 summary.py
"""
import csv
import os

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
TOPS = (("top 10,000", ("1-10000",)), ("top 100,000", ("1-10000", "10001-100000")))


def rows(name):
    with open(os.path.join(DATA, name + ".csv"), newline="") as f:
        return list(csv.DictReader(f))


def total(table, column, groups, policy=None):
    return sum(int(r[column]) for r in table if r["rank_group"] in groups and policy in (None, r.get("dmarc_policy")))


def line(label, n, d):
    print(f"  {label:<58} {n:>7,} of {d:>7,}  {100 * n / d:>5.1f}%")


def main():
    pop, pol = rows("populations"), rows("microsoft365_by_policy")
    for title, groups in TOPS:
        listed, analyzed = total(pop, "listed", groups), total(pop, "analyzed", groups)
        ms = total(pop, "include_own_record", groups) + total(pop, "include_nested", groups)
        assert ms == total(pol, "domains", groups)
        reject = total(pol, "domains", groups, "reject")
        key = total(pol, "dkim_key", groups, "reject")
        print(title)
        line("analyzed", analyzed, listed)
        line("Microsoft 365 in SPF", ms, analyzed)
        line("  in the domain's own record", total(pop, "include_own_record", groups), analyzed)
        line("  only through another include or a redirect", total(pop, "include_nested", groups), analyzed)
        print(" of the domains with Microsoft 365 in SPF:")
        for p in ("reject", "quarantine", "none", "no_record", "invalid"):
            line(f"DMARC policy: {p}", total(pol, "domains", groups, p), ms)
        line("published Microsoft 365 DKIM key", total(pol, "dkim_key", groups), ms)
        line("policy reject and a published key", key, ms)
        line("no DMARC record, or no valid rua in the record found", total(pol, "no_rua", groups), ms)
        line("DMARC record on a parent domain", total(pol, "record_on_parent", groups), ms)
        line("SPF evaluation ends in permerror", total(pol, "spf_permerror", groups), ms)
        print(" of the domains with Microsoft 365 in SPF and policy reject:")
        line("published Microsoft 365 DKIM key", key, reject)
        line("no valid rua address", total(pol, "no_rua", groups, "reject"), reject)
        print()


if __name__ == "__main__":
    main()
