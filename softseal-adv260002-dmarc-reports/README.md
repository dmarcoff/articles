# SoftSeal (ADV260002): data and a script for your DMARC reports

Aggregate tables and a script behind the DMARKOFF blog article [SoftSeal (ADV260002): Why DMARC Passed and What to Check in Your Reports](https://dmarkoff.com/blog/softseal-adv260002-dmarc-reports).

SoftSeal is [Guardio's name](https://guard.io/labs/softseal---microsoft-365-flaw-let-attackers-forge-emails-from-major-brands) for a Microsoft 365 flaw, advisory [ADV260002](https://msrc.microsoft.com/update-guide/vulnerability/ADV260002), that let attackers send mail in other domains' names through Microsoft's shared outbound servers. SPF passed at the receiver, and so did DMARC. This folder holds two things:

- `find_softseal_in_rua.py`, which makes a first pass through your own DMARC aggregate reports.
- The counts the article quotes: how many domains in the Tranco top 100,000 list Microsoft 365 in SPF, what DMARC policy they have, and how many publish a Microsoft 365 DKIM key.

We didn't reproduce the attack. Nothing here comes from the DMARC reports of DMARKOFF's customers.

## Quick start

You need Python 3.9 or later; there are no dependencies.

```bash
cd softseal-adv260002-dmarc-reports
python3 find_softseal_in_rua.py PATH_TO_YOUR_REPORTS
python3 summary.py
```

The first command checks your reports. Put `> review.tsv` after it to save the table. The second prints the article's counts and shares of Tranco domains, each with its numerator and denominator; the output is in [summary.txt](summary.txt). `python3 test_find_softseal_in_rua.py` runs the script's tests on made-up reports.

## Checking your reports

[find_softseal_in_rua.py](find_softseal_in_rua.py) reads one file or a folder with its subfolders: `.xml`, `.xml.gz`, `.zip`, and archives inside a `.zip`. It runs on your machine and sends nothing anywhere. It lists a record when:

1. `source_ip` is in the ranges of `spf.protection.outlook.com`;
2. `policy_evaluated` says `spf` is `pass`, so the receiver found an aligned SPF pass;
3. `policy_evaluated` doesn't say `dkim` is `pass`.

Give it reports from August and September too, if you have them. Reports that end before `--since` (1 October 2026 by default) are the baseline: the Microsoft 365 tenants whose signatures verified on your own mail, separately for each From domain. A report that starts before `--since` and has no valid end date may reach past it, so it isn't used as baseline: its records are listed, and a note names it. Reports that start after `--until` (6 December 2026, Guardio's date for Microsoft's fix) are marked in the `after fix` column. Both options take `YYYY-MM-DD`.

The first label that fits is used:

| Label | Meaning |
|---|---|
| `UNKNOWN TENANT, VERIFIED` | A signature of an `onmicrosoft.com` tenant that isn't in the baseline, and it verified. Look at these first |
| `UNKNOWN TENANT, NOT VERIFIED` | The same, but the signature didn't verify, so the name proves nothing |
| `NO DKIM REPORTED` | The report has no DKIM result for the record, or only `none`, which means the mail wasn't signed |
| `OTHER DOMAIN` | A verified signature of another domain, or only signatures of other domains |
| `OWN NAME, NOT VERIFIED` | Your own DKIM domain or a tenant from the baseline, but no signature verified |
| `known` | A verified signature of your own DKIM domain or of a tenant from the baseline, and none of the above |

The table goes to standard output, tab-separated, one line per record:

| Column | Meaning |
|---|---|
| `label` | See above |
| `day` | The day the report period starts, UTC |
| `after fix` | `yes` if that day is after `--until` |
| `reporter` | Who sent the report, `org_name` |
| `count` | Messages in the record, `?` if the report has no valid number |
| `from`, `envelope_to` | The From domain and the recipient's domain, `-` if the report doesn't have it |
| `source_ip` | The address the mail came from |
| `dkim evaluated` | The DKIM result in `policy_evaluated`, `missing` if it isn't there |
| `dkim signatures` | Every signing domain with its result |

Notes go to standard error: how many reports and records were read, every file that was skipped and why, how many records couldn't be checked because `source_ip` or the SPF evaluation is missing, the From domains without a baseline, and whether any report covers the period at all. Hidden files and folders are ignored without a note, inside a `.zip` too. If no report could be read, the script says so and exits with an error. Byte-identical copies of a report are counted once if it has a `report_id`.

Things to know when you read the result:

- A label is a reason to look, not proof of a forgery. An unknown tenant can be a second one of yours, a contractor's, or a recipient's that forwards your mail and keeps the Return-Path.
- That a forged message would show the attacker's tenant in the DKIM results is our hypothesis. Guardio's published samples don't show it, and we had no confirmed SoftSeal message to try the script on.
- Without a verified tenant signature in the baseline, your own tenant is listed as unknown. The notes name the domains this applies to.
- If a subdomain has its own DMARC record, a signature of a neighboring subdomain is listed as `OTHER DOMAIN`.
- Anyone can mail a report to a `rua` address, and a forged one can add a tenant to the baseline or a record to the list. The script replaces control characters and separators in report text with `?`, refuses XML entity declarations, and skips reports that unpack to more than 100 MB or have more than 3 million XML elements.

## Files

Counts are domains.

| File | What it holds |
|---|---|
| `data/populations.csv` | By rank group: domains on the list, domains analyzed, and where Microsoft 365 is in the SPF tree. `include_own_record`: an include of `spf.protection.outlook.com` in the domain's own record. `include_nested`: only through another include or a redirect. The three `not_counted_*` columns are domains we left out of the Microsoft 365 count: reached only through a `?` qualifier, `ip4:40.107.0.0/16`, one of Microsoft's ranges, listed without the include, and the host named in the record but not evaluated, mostly because of a syntax error |
| `data/microsoft365_by_policy.csv` | Domains with Microsoft 365 in SPF by rank group and DMARC policy. `no_record`: no DMARC record found. `invalid`: a record with another policy value than the three. Of these: `record_on_parent`, the DMARC record is on a parent domain; `no_rua`, no DMARC record or no valid `rua` address in it; `spf_permerror`, the SPF evaluation ends in `permerror`; and four `dkim_*` columns that add up to `domains` |
| `data/ms_ranges_2026-12-15.txt` | The address ranges in the SPF record of `spf.protection.outlook.com` on 15 December 2026, the same as on 27 October. The script has the same ranges built in |
| `find_softseal_in_rua.py`, `test_find_softseal_in_rua.py` | The report script and its tests |
| `summary.py`, `summary.txt` | The article's counts and shares, computed from `data/` |
| `queries.sql` | The ClickHouse queries on the scan behind the counts. Two counts of single domains in the article, DMARC test mode and a `?` on the Microsoft include, are in its comments |

## Definitions

- **Analyzed domains:** the same 99,441 domains as in our [October census](../spf-dmarc-top-100k-domains-2026/). It left out a domain when, after a retry, its checks didn't finish in time, its SPF evaluation returned `temperror` or its DMARC lookup failed.
- **Microsoft 365 in SPF:** `spf.protection.outlook.com` is in the domain's SPF tree, through includes and redirects, up to an `all` mechanism. If the evaluation of a valid record ends in `permerror`, because of the lookup limits or a broken include, the domain stays in the count: a match that comes before the error still decides the result (RFC 7208, section 4.6), and we didn't work out the order for each record. Domains with two or more SPF records (779 of the analyzed domains) or a syntax error in their own record (355) aren't counted, because SPF can't pass for them.
- **DMARC policy:** the record is found with the DNS tree walk of RFC 9989. If it's the domain's own, we count `p`. If it's on a parent domain, we count its `sp`, or `p` when there is no `sp` (section 4.10.1). Since release 1.3.1 the census applies the same rule. It lists misplaced records separately; here they are in `no_record`. Test mode (`t=y`) isn't taken into account; one of the 5,793 domains with `reject` has it.
- **Microsoft 365 DKIM key:** `selector1._domainkey` or `selector2._domainkey` of the domain is a CNAME to Microsoft (`onmicrosoft.com`, `dkim.mail.microsoft`, or the national clouds `onmicrosoft.us` and `partner.onmschina.cn`) with a public key behind it. `dkim_cname_without_key`: the CNAME is there, the key isn't. `dkim_no_microsoft_cname`: neither selector points to Microsoft. `dkim_unknown`: no key found and at least one lookup failed.

## How the data was collected

- **SPF and DMARC:** 27 October 2026, 20:48 to 21:10 UTC, during the campaign. It's the same scan as the census.
- **DKIM selectors:** 15 December 2026, 09:13 to 09:31 UTC, TXT queries over TCP through our own recursive resolver. 26 of 37,000 selector lookups got no answer.
- **Check:** on 15 December we looked up 50 random domains again with `dig` through another resolver. 49 agreed on SPF, DMARC, MX and DKIM. The other one has a record without a `p` tag, which the scan counts as `none`.

Per-domain results aren't published, for the reason given in the census: some of them show misconfigurations that could be abused.

## Caveats

- A domain in these counts lists Microsoft 365 in SPF. That doesn't mean it could be impersonated or that anyone tried. The attack also needed an address from the domain's SPF record that Microsoft would accept, and DNS doesn't show that.
- The SPF count can be off in both directions, because of the `permerror` domains in it and of records that list Microsoft's ranges without the include or hide it behind SPF macros.
- A published DKIM key doesn't show that mail was signed, and the keys were looked up after the campaign.
- Aggregate reports come only from receivers that send them, and some leave out DKIM results or the recipient's domain (`envelope_to`).
- The Tranco list ranks domains by popularity signals such as traffic, not by mail volume.

## Domain list

The domains come from the Tranco list [W3ZV9](https://tranco-list.eu/list/W3ZV9), generated on 25 October 2026, pay-level domains only. This folder doesn't contain the list or any part of it. Tranco asks users to cite its paper:

> Le Pochat, V., Van Goethem, T., Tajalizadehkhoob, S., Korczyński, M., & Joosen, W. (2019). Tranco: A Research-Oriented Top Sites Ranking Hardened Against Manipulation. In *Proceedings of the 26th Annual Network and Distributed System Security Symposium (NDSS 2019)*. https://doi.org/10.14722/ndss.2019.23386

## How to cite

This folder:

> Markau, A. (2026). *SoftSeal (ADV260002): data and a script for DMARC reports* [Data set]. GitHub. https://github.com/dmarcoff/articles/tree/main/softseal-adv260002-dmarc-reports

The article:

> Markau, A. (2026, December 15). *SoftSeal (ADV260002): Why DMARC Passed and What to Check in Your Reports*. DMARKOFF blog. https://dmarkoff.com/blog/softseal-adv260002-dmarc-reports

If you use the counts, cite the Tranco paper above as well. For licensing, see [License](../README.md#license) in the repository README.
