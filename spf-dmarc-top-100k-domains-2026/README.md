# SPF and DMARC in the Tranco top 100,000: data

Aggregate tables behind the DMARKOFF blog article [SPF and DMARC in the Tranco Top 100,000: Our October 2026 DNS Snapshot](https://dmarkoff.com/blog/spf-dmarc-top-100k-domains-2026).

On 27 October 2026 we queried the DNS of the first 100,000 domains of the Tranco list [W3ZV9](https://tranco-list.eu/list/W3ZV9/1000000) for SPF, DMARC and its reporting addresses, MX, MTA-STS, TLS-RPT, BIMI and DNSSEC. 99,441 domains were analyzed. This folder holds every count the article quotes or charts, the queries that produced them and the list we used to match DMARC reporting addresses to organizations.

We publish aggregates only. Per-domain results stay private: some of them show misconfigurations that could be abused, such as SPF includes of domains anyone could register.

## Quick start

You need Python 3.9 or later; there are no dependencies.

```bash
cd spf-dmarc-top-100k-domains-2026
python3 summary.py
```

It prints every share in the article with its numerator and denominator. The output is in [summary.txt](summary.txt).

## Definitions

- **Analyzed domains:** the 99,441 domains that weren't left out. A domain was retried, and left out if it failed again, when its checks didn't finish within the time budget, its SPF evaluation returned temperror or its DMARC lookup failed; that left out 559. NXDOMAIN and empty answers count as answers. Lookup errors in other checks don't exclude a domain and are counted where they occur: the authorization lookup failed for outside `rua` addresses of 12 domains (`counts.csv`), and 2 domains with DNSSEC failed validation (`mail_records_mx.csv`), which the checker reports as a validation failure rather than a temporary one.
- **Rank groups:** ranks 1 to 1,000, 1,001 to 10,000 and 10,001 to 100,000 in the Tranco list.
- **Non-null MX:** at least one MX record that isn't a null MX (RFC 7505). It's a DNS-defined subset, not a list of domains that send mail.
- **SPF lookups:** the DNS-querying terms evaluated for a sender the record doesn't list: the documentation address `192.0.2.1` with the envelope sender `postmaster@` plus the domain. That evaluation reaches every term, nested includes included, and a `redirect` where one applies (a `redirect` is ignored when the record has an `all` term), and the count continues past 10. Sender- or IP-dependent macros are expanded with those values; 2,844 single records use macros in their own terms. The counts are estimates from the checker's evaluation model. The include costs in `spf_includes_top50.csv` count the include term itself plus everything it pulls in, as published on the scan day.
- **SPF permerror:** one of five checks fails, the ones the checker treats as causes of permerror: syntax, two or more records, an include or redirect target without an SPF record, the lookup limit (which a loop, such as an include of the record itself, also fails) and the void-lookup limit. Other critical findings, such as `+all`, don't make SPF fail. 4,241 of the 71,117 analyzed domains with an SPF record have permerror (`counts.csv`).
- **DMARC record:** found with the DNS tree walk of RFC 9989. A record found only in the domain's own TXT records, with nothing at `_dmarc`, is *misplaced*. A `p=` value receivers don't recognize is *malformed*. Legacy tags such as `pct` are reported as published. A domain with two or more DMARC records counts as having none, even when a record higher up would apply (5 domains). 38 domains are covered by a record with the version in another letter case, such as `v=dmarc1`; we count them, although RFC 9989, section 4.7, says to ignore such a record.
- **DMARC policy:** the `p` value of the domain's own record. 237 domains have no record of their own and are covered by one higher up, for example at `gov` or `gov.in`. They count as having a DMARC record, and their policy is that record's `sp` value, or its `p` if it has no `sp`, as RFC 9989, section 4.10.1, specifies for subdomains that exist. `sp` differs from `p` for 118 of them. Releases before 1.3.1 used `p`; see [Corrections](#corrections).
- **Reporting addresses:** each `rua` address is grouped by its organizational domain under the Public Suffix List. *Own* means the same organizational domain as the policy domain; anything else is *outside*. Outside addresses are checked for the authorization record of RFC 9990, section 4 (`<policy domain>._report._dmarc.<report domain>`, wildcards included).
- **Outside destinations** are matched to organizations with [rua-organizations.csv](rua-organizations.csv): 108 organizational domains, each a DMARC `vendor`, an `in-house` sister domain (such as youtube.com reporting to google.com), a `government` collector or personal `mailbox` addresses at a mailbox provider. Organizations not in the list are *unidentified*. A domain with several addresses can fall into several groups.
- **BIMI:** the record at the default selector; the mark certificate from its `a=` URL, one per domain, with the expiry date read from the certificate itself.

## Files

All files are in [data/](data/). Counts are domains unless the column says otherwise.

| File | In the article | Columns |
|---|---|---|
| `populations.csv` | lead, key numbers, first table | `group` (analyzed, non_null_mx, no_mx, null_mx), domains with SPF, with a DMARC record, with a `reject` or `quarantine` policy |
| `rank_groups.csv` | rank group table | analyzed domains, non-null MX, one SPF record, two or more, DMARC record at `_dmarc`, misplaced DMARC record, BIMI record |
| `counts.csv` | single figures | `measure`, `value`, `note` |
| `spf_lookups.csv` | Figure 1 | single SPF records by lookups; `20+` is 20 or more |
| `spf_over_limit_by_rank.csv` | SPF section | single SPF records, how many need more than 10 lookups, median lookups |
| `spf_permerror_checks.csv` | Figure 2 | domains with SPF permerror by `scope` (`record`: the record itself is broken; `evaluation`: it fails while evaluated) and the checker's `failed_check` id, with a description; a domain can fail more than one check |
| `spf_all_terms.csv` | SPF section | single SPF records by `all` term (`none` for no `all`), with `ptr`, with more than two void lookups |
| `spf_includes_top50.csv` | include cost table | the 50 includes found on the most domains, and the lookups each costs |
| `spf_missing_include_targets.csv` | "Includes that point nowhere" | domains with an include or redirect target that returned NXDOMAIN, by what its registrable domain is: `registered`, `unregistered` (doesn't resolve while its suffix does), `no-such-suffix`, `malformed` (not a host name), `unknown`; `names` is distinct target names |
| `dmarc_policy_by_rank_mx.csv` | Figure 3 | domains with a non-null MX by rank group and policy (`no_record` for no DMARC record) |
| `dmarc_policy_by_rank_all.csv` | not charted | the same for all analyzed domains |
| `dmarc_malformed_p.csv` | DMARC section | malformed `p=` values as written, lowercased |
| `dmarc_enforcing.csv` | DMARC section | domains with a `reject` or `quarantine` policy by the `sp` value of the record that covers them (a missing `sp` counts as the `p` value), legacy `pct` below 100 and `pct=0`, and SPF `permerror` on the domain itself by scope |
| `dmarc_pct_below_100.csv` | DMARC section | DMARC records by `pct` value, for values below 100 |
| `rua_by_rank.csv` | Figure 4 | domains with a DMARC record by rank group and where their `rua` addresses point |
| `dmarc_policy_by_rua.csv` | Figure 5 | domains with a DMARC record by whether they have a `rua` address, and policy |
| `rua_outside_kinds.csv` | reporting section | domains with outside addresses by kind of destination; groups overlap |
| `rua_authorization_mailboxes.csv` | reporting section | outside addresses at mailbox providers, and how many lack the authorization record |
| `rua_vendors_top12.csv` | Figure 6 | the 12 vendors with the most domains; the denominator is the `vendor` row of `rua_outside_kinds.csv` |
| `rua_vendor_count.csv` | reporting section | domains with vendor addresses by the number of distinct vendors |
| `spf_permerror_by_rua.csv` | Figure 7 | analyzed domains by reporting address group: domains, with at least one SPF record, with SPF `permerror` |
| `spf_permerror_by_rua_rank.csv` | Figure 7 text | the same for four groups by rank group |
| `mail_records_mx.csv` | Figure 8 | domains with a non-null MX publishing each record; `dnssec` is a signed delegation (a DS record in the parent zone), `dnssec_bogus` signed but failing validation |
| `mta_sts_modes.csv` | MTA-STS paragraph | domains with an MTA-STS record by the mode of the policy they serve, and how many publish TLS-RPT |
| `bimi_certificates.csv` | Figure 9 | mark certificates by type (`VMC`, `CMC`) and time to expiry on the scan day |
| `bimi_by_dmarc.csv` | BIMI paragraph | BIMI records by the domain's DMARC, and how many have a certificate |
| `spf_syntax_errors.csv` | *SPF Record Syntax*, error table (see [Syntax errors by cause](#syntax-errors-by-cause)) | the 355 domains whose record fails the syntax check (`spf_syntax_is_ok` in `spf_permerror_checks.csv`) by the `cause` of the first syntax error, with a description and an example; each domain is counted once |
| `spf_syntax_error_details.csv` | *SPF Record Syntax*, text under the table | domains within a `cause` that share the detail in `measure`, such as `ipv4:` among wrong mechanism names; `all` is the 355 |

## Queries

[queries.sql](queries.sql) holds the ClickHouse queries every table comes from, as we ran them on scan `full-100k` (`clickhouse-client --param_scan_id=full-100k`). The scanner and its tables aren't published; the comment above each query says what it reads.

## Missing include targets

The 14 registrable domains in the `unregistered` row of `spf_missing_include_targets.csv` were checked by hand with RDAP and registry WHOIS on 28 October 2026:

| Result | Registrable domains |
|---|---|
| registered, but not resolving (held or without name servers) | 5 |
| in a zone the public can't register in (`gov.sg`, `ne.jp`) | 3 |
| reserved by the registry | 1 |
| in its redemption period | 1 |
| no registration in the registry's WHOIS | 2 |
| no answer from the ccTLD registry | 2 |

Each is included by one domain. We don't publish the names.

## Syntax errors by cause

Added on 7 November 2026, after release 1.0.1, for the DMARKOFF blog article [SPF Record Syntax: Mechanisms, Qualifiers, Modifiers and Common Errors](https://dmarkoff.com/blog/spf-record-syntax). The numbers of the census article don't change.

The 355 records come from the query above the scan health list in [queries.sql](queries.sql), run on the same scan on 7 November 2026. We decoded each record's TXT escapes (the scan stores a non-breaking space as `\194\160`) and ran it through the SPF parser of our record checker, the one behind the [SPF Checker](https://dmarkoff.com/tools/spf-checker), in its version of 5 November 2026. The parser isn't published. Each domain is counted once, by the first error the parser reported, and the errors are grouped into the causes in `spf_syntax_errors.csv`. 98 records have more than one error; the later ones aren't counted.

The causes are our grouping of the parser's messages, and another parser could put a few records elsewhere. The examples use documentation addresses and example names, not the records we found. As with the other tables, the records themselves aren't published.

## Corrections

**1.3.1, 16 December 2026.** Releases before this one counted the 237 domains covered by a DMARC record higher up under that record's `p` value. RFC 9989, section 4.10.1, applies `sp` to them, and they now count under it:

| All 99,441 analyzed domains | Before | Now |
|---|---:|---:|
| `reject` | 21,569 | 21,456 |
| `quarantine` | 17,026 | 17,023 |
| `none` | 21,134 | 21,250 |
| `reject` or `quarantine` | 38,595 | 38,479 |
| `reject` or `quarantine` with `sp=none` | 2,756 | 2,639 |
| `reject` or `quarantine` with SPF `permerror` | 1,748 | 1,745 |
| `none` without a `rua` address | 7,218 | 7,220 |
| `reject` or `quarantine` without a `rua` address | 5,296 | 5,294 |
| No mail server in MX, `v=spf1 -all` and `reject` | 2,094 | 2,087 |

The article quotes some of these counts and shares based on them, so its numbers change too. No percentage in it moves by more than 0.3 points.

The changed files are `populations.csv`, `counts.csv`, `dmarc_enforcing.csv`, `dmarc_policy_by_rank_all.csv`, `dmarc_policy_by_rank_mx.csv`, `dmarc_policy_by_rua.csv`, `summary.txt` and `queries.sql`. `counts.csv` also has three new rows, and the note on `no_mx_spf_minus_all` now says that it includes domains with a null MX (289 of the 2,591). The number of domains with a DMARC record stays the same, and so does every other table.

## Caveats

- One snapshot: DNS on 27 October 2026, 20:48 to 21:10 UTC.
- The Tranco list ranks domains by popularity signals such as traffic, not by mail volume.
- The scan reads published DNS configuration. It doesn't show which identities real mail uses, delivery outcomes, or whether DMARC reports are received or read.
- 7,284 domains report to organizations we couldn't identify, so vendor counts are floors. They count domains, not customers, revenue or mail volume.

## Domain list

The domains come from the Tranco list [W3ZV9](https://tranco-list.eu/list/W3ZV9), generated on 25 October 2026 from the Chrome UX Report, Farsight, Majestic, Cloudflare Radar and Cisco Umbrella rankings of 26 September to 25 October 2026, pay-level domains only. This folder doesn't contain the list or any part of it. Tranco asks users to cite its paper:

> Le Pochat, V., Van Goethem, T., Tajalizadehkhoob, S., Korczyński, M., & Joosen, W. (2019). Tranco: A Research-Oriented Top Sites Ranking Hardened Against Manipulation. In *Proceedings of the 26th Annual Network and Distributed System Security Symposium (NDSS 2019)*. https://doi.org/10.14722/ndss.2019.23386

## How to cite

This folder:

> Markau, A. (2026). *SPF and DMARC in the Tranco top 100,000: data* [Data set]. GitHub. https://github.com/dmarcoff/articles/tree/main/spf-dmarc-top-100k-domains-2026

The article:

> Markau, A. (2026, November 11). *SPF and DMARC in the Tranco Top 100,000: Our October 2026 DNS Snapshot*. DMARKOFF blog. https://dmarkoff.com/blog/spf-dmarc-top-100k-domains-2026

If you use these counts, cite the Tranco paper above as well. For licensing, see [License](../README.md#license) in the repository README.
