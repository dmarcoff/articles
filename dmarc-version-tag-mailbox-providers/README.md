# v=dmarc1 and other version tags at mailbox providers: data

Data behind the DMARKOFF blog article *Does v=dmarc1 Work? We Tested 21 Mailbox Providers* (not published yet).

A DMARC record has to start with `v=DMARC1`, and RFC 9989 tells receivers to ignore a record whose version tag has another value or isn't first. On 11 December 2026 we sent five cases from subdomains of `mailpath.io` through Mailgun's shared IPs to 47 GlockApps addresses, 41 of them seed mailboxes at 21 mailbox providers, to see which receivers read `v=dmarc1`, `V=DMARC1` and a record with `v` in second place anyway. This folder holds what we recorded: Mailgun's delivery events, where each message landed, and the receivers' own aggregate reports. It also has a count of how DMARC records start in the Tranco top 100,000.

## Quick start

You need Python 3.9 or later; there are no dependencies.

```bash
cd dmarc-version-tag-mailbox-providers
python3 summary.py
```

It prints GlockApps' placement per provider group and case, which providers read which record, how Mailgun's delivery ended per recipient domain, what the aggregate reports say, the domain each refusal names, and the census count. The output is in [results/summary.txt](results/summary.txt). For one check the script also reads the placement of run w1 in [dmarc-tree-walk-mailbox-providers](../dmarc-tree-walk-mailbox-providers/), so run it from a full copy of the repository.

## The cases

The cases are defined in [cases/dmarc-version.yaml](cases/dmarc-version.yaml), with the expectations we wrote down before sending. Each `vNN.mailpath.io` was both the From and the MAIL FROM domain of its case. `_dmarc.mailpath.io` was `p=reject; sp=reject` throughout. SPF was `v=spf1 ip4:192.0.2.1 ~all`, an address from a range reserved for documentation (RFC 5737), so every message got a softfail. Nothing signed with DKIM for our domains; Mailgun adds its own `d=mailgun.org` signature for some receivers, which doesn't align. So every message failed DMARC.

| Case | DMARC record | What it shows |
|---|---|---|
| v00 | none | control: `mailpath.io`'s `reject` |
| v01 | `v=DMARC1; p=none; rua=…` | control: the case's own `none` |
| v02 | `v=dmarc1; p=none; rua=…` | the value in lowercase |
| v03 | `V=DMARC1; p=none; rua=…` | the tag name in uppercase |
| v04 | `p=none; v=DMARC1; rua=…` | `v` in second place |

A receiver that reads a record applies `none` and treats the message like v01. A receiver that ignores it falls back to `mailpath.io` and treats the message like v00. RFC 9989 tells receivers to ignore v02 and v04. It can be read either way on v03: the grammar in section 4.8 ignores the case of `v`, but section 4.7 takes the tag-value syntax from DKIM, where tag names are case-sensitive (RFC 6376, section 3.2).

[results/v1/README.md](results/v1/README.md) tells how the run was sent and reads the results.

## Files

In [results/v1](results/v1/):

- **`events.csv`**: every Mailgun event for these messages up to 13 December 06:06 UTC, one row per event: `time` (UTC), `run`, `case`, `rcpt_domain`, `event` (`accepted`, `delivered`, `failed`), `severity` (`temporary` or `permanent` for `failed`), `code`, `mx` (the receiving host; empty for a bounce that came back after the `250`), `attempt`, `reply` (the receiver's SMTP reply or bounce), `reason`, `enhanced_code` and `provider`, the last two as Mailgun gives them. Recipients are reduced to their domain and masked inside replies (`…@domain`). Mail.ru's support token, error code and ID and the key in mailo's links are shortened to `…`.
- **`glockapps.csv`**: GlockApps' placement four and a half hours after sending, per case and provider group: `test_id`, `seeds`, `inbox`, `other` (a tab), `spam` and `not_delivered` (refused, deferred, or accepted and not seen; `events.csv` tells which).
- **`dmarc.csv`**: the receivers' aggregate reports, one row per case and reporter. `messages` and `reports` (files that cover the case; one file can cover several cases), `published_domain`, `published_p`, `published_sp` and `published_np` from `policy_published`, `disposition`, `dmarc`, `spf_result`, `dkim_domains` (any DKIM domain in the rows, aligned or not), `discovery_method` and `testing` (RFC 9990's fields, empty where the receiver leaves them out), `filed_under` (the domain DMARKOFF files the report under, our choice and not the receiver's), `window_begin` and `window_end` of the report, and `received`, when it arrived. `published_domain` comes from the raw XML and is empty where we didn't read the file. `published_sp` equals `p` where the report has no `sp`.
- **`dns.json`**: the case records with the MX records of v00 to v04, the empty `_dmarc.v00` and `mailpath.io`'s record, right before sending, as a caching resolver returned them. `queries` counts the identical answers recorded.

In [census](census/):

- **`version_tag.csv`**: the domains with a DMARC record in our [October 2026 census](../spf-dmarc-top-100k-domains-2026/) of the Tranco top 100,000, by how the record starts. `record_start` is the version tag as published; `misplaced` is a record found only in the domain's own TXT records, with nothing at `_dmarc`. `record` tells whether the record is the domain's `own` or one `higher up`. `policy` is the one that applies to the domain (`malformed` is a `p` value receivers don't recognize), `domains` the number of domains and `records` the number of different records behind them. `policy` and `records` are empty for `misplaced`. The domains add up to the census's 59,896.
- **`version_tag.sql`**: the query. It reads the 99,441 analyzed domains of the census, without the 559 whose checks timed out or hit a temporary DNS failure.

The files in `results` were written by scripts in our private repository from Mailgun's events, GlockApps' results and the reports. GlockApps' provider groups cover 41 of the 47 addresses; the five filter seeds and the monitoring address appear in `events.csv` only.

Seed domains that identify the service are replaced with labels, as in [dmarc-tree-walk-mailbox-providers](../dmarc-tree-walk-mailbox-providers/), and the same label stands for the same domain in all folders:

| Label | Seed |
|---|---|
| `microsoft365-a.seed.example`, `microsoft365-c.seed.example`, `microsoft365-d.seed.example` | Microsoft 365 (Exchange Online) tenants |
| `workspace-4y-b.seed.example` | Google Workspace (4 years+) |
| `workmail-b.seed.example` | Amazon WorkMail |
| `barracuda-filter.seed.example` | Barracuda filter |
| `spamassassin-filter.seed.example` | SpamAssassin filter (its MX is `mx.spamassassin-filter.seed.example`) |
| `microsoft-eop-filter.seed.example` | Microsoft EOP filter |
| `proofpoint-filter.seed.example` | Proofpoint filter |

Three labels stand for two addresses each. Behind `microsoft-eop-filter` is also the fourth Microsoft 365 seed, behind `workspace-4y-b` also GlockApps' Google filter seed, and behind `spamassassin-filter` also the monitoring address.

Microsoft's MX host names carry the label in their own form (`microsoft365-a-seed-example.mail.protection.outlook.com`).

The [screenshots](screenshots/) are the article's, with a README that says how each was made.

## Caveats

- One run, one message per address and case, one or two seeds at most providers.
- Four providers treated both controls alike, so nothing can be said about them: Rambler, ukr.net and freenet put all five messages in spam, and Interia deferred them because of SPF. Mail.ru refused all five and is told apart by its replies and reports.
- Yandex put v03 and v04 in spam like v01. Less than four hours later, in run w1, the same mailbox also put mail under `mailpath.io`'s `p=reject` in spam, so spam there doesn't show which record was read. `summary.py` marks both as unclear. Its refusal of v02 names `mailpath.io`.
- Proton, Naver, Libero, Virgilio, mailo and Onet sent no reports, and their replies don't mention DMARC. Their messages ended like one control and not like the other.
- We tested `p=none` under a parent with `reject`. The data doesn't show how receivers apply `quarantine` or `reject` from a miswritten record, or what they do for a domain with no record above it.
- Other mistakes weren't tested, such as a space or a quotation mark before `v`, another version number, or `P=none`.
- The failing mail is SPF softfails from Mailgun's shared IPs, which carry their own reputation, not a real spoofing source.
- Placement was read twice, 25 minutes and four and a half hours after sending, with the same result. "Not delivered" with a `250` in `events.csv` means not in the inbox or the spam folder at that time.
- The scanner behind the census keeps only records that begin with `v=DMARC1`, in any letter case and without spaces around `=`. Records with `v` in another place, or with spaces or a quotation mark there, can't be counted.
- Some things the article says can't be checked here: the first placement reading, the number of report files and the comparison with the raw XML, the XML excerpt from Yahoo's reports (its domain and `p` are in `dmarc.csv`), and what OpenDMARC's code does, which we read but didn't run.
- Receivers change their filtering without notice. This describes 11 December 2026.

## How to cite

This folder:

> Markau, A. (2026). *v=dmarc1 and other version tags at mailbox providers: data* [Data set]. GitHub. https://github.com/dmarcoff/articles/tree/main/dmarc-version-tag-mailbox-providers

The census count builds on the Tranco list [W3ZV9](https://tranco-list.eu/list/W3ZV9/1000000); see [spf-dmarc-top-100k-domains-2026](../spf-dmarc-top-100k-domains-2026/) for its reference.

For licensing, see [License](../README.md#license) in the repository README.
