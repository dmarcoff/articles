# DMARC p=quarantine at mailbox providers: data

Data behind the DMARKOFF blog article [What DMARC p=quarantine Actually Does: We Tested 21 Providers](https://dmarkoff.com/blog/dmarc-quarantine-mailbox-providers).

On 25 and 29 November 2026 we sent mail that fails DMARC from subdomains of `mailpath.io` through Mailgun's shared IPs to 47 GlockApps addresses: 41 seed mailboxes at 21 mailbox providers, five filter seeds and GlockApps' monitoring address. Each subdomain published its own DMARC record: `p=none`, `p=quarantine`, `p=reject`, and quarantine with the legacy `pct=0` or RFC 9989's `t=y`. Every case but the control failed SPF on an address that matches no sender and had no aligned DKIM signature, so it failed DMARC with nothing to fall back on. This folder holds what we recorded for every message: Mailgun's delivery events, where it landed, the DMARC part of the receivers' headers, and the receivers' own aggregate reports.

## Quick start

You need Python 3.9 or later; there are no dependencies.

```bash
cd dmarc-quarantine-mailbox-providers
python3 summary.py
```

It prints, run by run, GlockApps' placement per provider group and case (`I` inbox, `T` tab, `S` spam, `N` not delivered, `-` not sent), the totals per case that the article quotes, and how Mailgun's delivery ended per recipient domain (`A` accepted with `250`, `B` bounced after the `250`, `R` refused during the SMTP session, `X` deferred until Mailgun gave up). A provider group that GlockApps counts as `N` while Mailgun says `A` accepted the message and then didn't show it in the inbox or the spam folder. The output is in [results/summary.txt](results/summary.txt).

## The cases

The records are defined in [cases/dmarc-quarantine.yaml](cases/dmarc-quarantine.yaml), with the expectations we wrote down before sending. `192.0.2.1` is from a range reserved for documentation (RFC 5737). Each subdomain was both the From and the MAIL FROM domain, and each sent its aggregate reports to DMARKOFF.

| Case | SPF record | DMARC policy |
|---|---|---|
| q00 | `v=spf1 include:_spf.mailgun.org -all` (pass, control) | `p=quarantine` |
| q01 | `v=spf1 ip4:192.0.2.1 ~all` | `p=none` |
| q02 | `v=spf1 ip4:192.0.2.1 ~all` | `p=quarantine` |
| q03 | `v=spf1 ip4:192.0.2.1 -all` | `p=quarantine` |
| q04 | `v=spf1 ip4:192.0.2.1 ~all` | `p=reject` |
| q05 | `v=spf1 ip4:192.0.2.1 ~all` | `p=quarantine; pct=0` |
| q06 | `v=spf1 ip4:192.0.2.1 ~all` | `p=quarantine; t=y` |

DKIM signing was off for our domains. Mailgun adds its own `d=mailgun.org` signature for Gmail, the Yahoo family and United Internet, which doesn't align.

## The runs

| Run | Date (UTC) | Cases | Addresses per case |
|---|---|---|---|
| [q1](results/q1/) | 2026-11-25, control 13:29, q05 from 13:31, the rest 13:59:03-13:59:37 | q00-q06 | 47; q05 reached 32 before Mailgun refused the domain as unverified |
| [q2](results/q2/) | 2026-11-29, 13:00:28-13:01:07 | q01, q02, q05, q06 | 47 |

Each run's README tells how it was sent, gives the placement and header tables, and reads them.

## Files

Each run folder has:

- **`events.csv`**: every Mailgun event for these messages, one row per event: `time` (UTC), `run`, `case`, `rcpt_domain`, `event` (`accepted`, `delivered`, `failed`), `severity` (`temporary` or `permanent` for `failed`), `code`, `mx` (the receiving host; empty for a bounce that came back after the `250`), `attempt`, `reply` (the receiver's SMTP reply or bounce), `reason`, `enhanced_code` and `provider`, the last two as Mailgun gives them. Recipients are reduced to their domain and masked inside replies (`…@domain`). Mail.ru's support token and error codes and the key in mailo's links are shortened to `…`; the key was shortened on 16 December 2026 (one reply in q1), and nothing else in `events.csv` changed.
- **`dns.json`**: the case records when the run was sent. q1: resolved through 1.1.1.1 at 14:00:50, after the second switch; q2: as a caching resolver returned them right before sending, with `queries` counting the identical answers recorded. Corrected on 16 December 2026: releases 1.2.0 to 1.3.1 said that q2's records were asked of the zone's four Route 53 name servers directly, and listed them in `servers`. The network the script ran on intercepts DNS, so a caching resolver had answered. The records and the article's results are the same.
- **`glockapps.csv`**: GlockApps' placement four hours after sending, per case and provider group: `seeds`, `inbox`, `other` (a tab), `spam`, `not_delivered` (refused, deferred, or accepted and not seen; `events.csv` tells which) and, for q1, `not_sent` (q05's remainder).
- **`headers.csv`**: the DMARC part of the headers GlockApps showed for one seed per provider, and the receivers' own verdict headers: `case`, `provider_group`, `placement`, `header`, `value`. Some values are shortened (`...`), and `(absent)` marks a header we looked for and didn't find. Nothing that names a seed address is kept.
- **`dmarc.csv`**: the receivers' aggregate reports as read in DMARKOFF, one row per case, reporter and authentication result: `case`, `report_date` (the UTC day the report's window begins), `reporter`, `messages`, `disposition`, `dmarc`, `spf_result`, `spf_domain`, `dkim_result`, `dkim_domain_selector`, `policy_override`.

The four files besides `events.csv` were written by scripts in our private repository from GlockApps' results, the headers and the reports. GlockApps' provider groups cover 41 of the 46 seeds; the other five are filter seeds without a group, which appear in `events.csv` only.

Seed domains that identify the service are replaced with labels, as in [broken-spf-records-mailbox-providers](../broken-spf-records-mailbox-providers/), and the same label always stands for the same domain in both folders:

| Label | Seed |
|---|---|
| `microsoft365-a.seed.example`, `microsoft365-c.seed.example`, `microsoft365-d.seed.example` | Microsoft 365 (Exchange Online) tenants |
| `workspace-4y-b.seed.example` | Google Workspace (4 years+) |
| `workmail-b.seed.example` | Amazon WorkMail |
| `barracuda-filter.seed.example` | Barracuda filter |
| `spamassassin-filter.seed.example` | SpamAssassin filter (its MX is `mx.spamassassin-filter.seed.example`) |
| `microsoft-eop-filter.seed.example` | Microsoft EOP filter |
| `proofpoint-filter.seed.example` | Proofpoint filter |

Microsoft's MX host names carry the label in their own form (`microsoft365-a-seed-example.mail.protection.outlook.com`).

The [screenshots](screenshots/) are the article's, with a README that says how each was made.

## Caveats

- One message per seed per case and run, one to six seeds per provider. Placement can vary between runs: in q2, Mail.ru and La Poste refused messages they had filed in spam in q1.
- Placement was read once, four hours after sending. GlockApps deletes seed messages soon after reading them, so "not delivered" with a `250` in `events.csv` means not in the inbox or the spam folder at that time; where the message went isn't recorded.
- Seed mailboxes are test accounts with their own history, and the Microsoft 365 tenants' settings belong to GlockApps.
- All seven subdomains were created for this test. Mailgun's shared IPs carry their own reputation.
- Headers were read for selected seeds, not for every case.
- 12 of the 21 providers sent no aggregate reports.
- Receivers change their filtering without notice. This describes 25 and 29 November 2026.

## How to cite

This folder:

> Markau, A. (2026). *DMARC p=quarantine at mailbox providers: data* [Data set]. GitHub. https://github.com/dmarcoff/articles/tree/main/dmarc-quarantine-mailbox-providers

The article:

> Markau, A. (2026, December 10). *What DMARC p=quarantine Actually Does: We Tested 21 Providers*. DMARKOFF blog. https://dmarkoff.com/blog/dmarc-quarantine-mailbox-providers

For licensing, see [License](../README.md#license) in the repository README.
