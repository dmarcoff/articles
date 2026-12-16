# DMARC tree walk and psd at mailbox providers: data

Data behind the DMARKOFF blog article *Do Mailbox Providers Use the RFC 9989 DMARC Tree Walk? We Tested 21* (not published yet).

RFC 9989 replaced the public suffix list of RFC 7489 with a DNS tree walk: a receiver looks for DMARC records up the tree from the From domain, and a `psd` tag tells it where to stop. On 11 December 2026 we sent seven cases from subdomains of `mailpath.io` through Mailgun's shared IPs to 47 GlockApps addresses, 41 of them seed mailboxes at 21 mailbox providers, to see which policy and which organizational domain the receivers find. This folder holds what we recorded: Mailgun's delivery events, where each message landed, and the receivers' own aggregate reports.

## Quick start

You need Python 3.9 or later; there are no dependencies.

```bash
cd dmarc-tree-walk-mailbox-providers
python3 summary.py
```

It prints GlockApps' placement per provider group and case, the totals, which control w01 and w02 matched in each group, how Mailgun's delivery ended per recipient domain, what the aggregate reports say, and the reasons Mail.ru and Yandex gave. The output is in [results/summary.txt](results/summary.txt).

## The cases

The cases are defined in [cases/dmarc-tree-walk.yaml](cases/dmarc-tree-walk.yaml), with the expectations we wrote down before sending. `192.0.2.1` is from a range reserved for documentation (RFC 5737), so it matches no sender. Each `wNN.mailpath.io` was the MAIL FROM domain of its case. `_dmarc.mailpath.io` was `p=reject; sp=reject` throughout. Nothing signed with DKIM for our domains; Mailgun adds its own `d=mailgun.org` signature for some receivers, which doesn't align.

| Case | From | SPF for `wNN` | DMARC record | Suffix list (RFC 7489) | Tree walk (RFC 9989) |
|---|---|---|---|---|---|
| w00 | `a.b.w00` | softfail | none below `mailpath.io` | reject | reject |
| w01 | `a.b.w01` | softfail | `_dmarc.w01`: `p=none; sp=none` | reject | reject |
| w02 | `a.b.w02` | softfail | `_dmarc.w02`: `p=none; sp=none; psd=n` | reject | **none** |
| w03 | `x.w03` | pass | `_dmarc.x.w03`: `p=reject` | DMARC pass | DMARC pass |
| w04 | `x.w04` | pass | `_dmarc.x.w04`: `p=reject; psd=n` | DMARC pass | **DMARC fail** |
| w05 | `w05` | softfail | `_dmarc.w05`: `p=none; psd=n` | none | none |
| w06 | `w06` | softfail | `_dmarc.w06`: `p=none; np=reject` | none | none |

The last two columns give the policy that each way of finding it selects for a failing message or, for w03 and w04, the DMARC result. They don't say what happens to the message: RFC 9989 leaves that to the receiver (section 5.4). A receiver that takes the nearest record above the From domain, which neither RFC describes, would select `none` for w01 as well as for w02, so w01 against w02 is what tells `psd=n` from that shortcut.

[results/w1/README.md](results/w1/README.md) tells how the run and its follow-up were sent and reads the results.

## Files

In [results/w1](results/w1/):

- **`events.csv`**: every Mailgun event for these messages up to 13 December 06:08 UTC, one row per event: `time` (UTC), `run`, `case`, `rcpt_domain`, `event` (`accepted`, `delivered`, `failed`), `severity` (`temporary` or `permanent` for `failed`), `code`, `mx` (the receiving host; empty for a bounce that came back after the `250`), `attempt`, `reply` (the receiver's SMTP reply or bounce), `reason`, `enhanced_code` and `provider`, the last two as Mailgun gives them. Recipients are reduced to their domain and masked inside replies (`…@domain`). Mail.ru's support token, error code and ID and the key in mailo's links are shortened to `…`.
- **`glockapps.csv`**: GlockApps' placement four hours after sending, per case and provider group: `test_id`, `seeds`, `inbox`, `other` (a tab), `spam`, `not_delivered` (refused, deferred, or accepted and not seen; `events.csv` tells which) and `dmarc_in_headers`, the DMARC result in the receiver's headers as GlockApps parsed it. The last one is filled for w03 and w04 only, and empty there means that GlockApps shows no DMARC result, not a fail.
- **`dmarc.csv`**: the receivers' aggregate reports, one row per case and reporter. `messages` and `reports` (files that cover the case; one file can cover several cases), `header_from`, `published_domain`, `published_p`, `published_sp` and `published_np` from `policy_published`, `disposition`, `dmarc`, `spf_result`, `spf_aligned`, `dkim_domains` (any DKIM domain in the rows, aligned or not), `discovery_method` and `testing` (RFC 9990's fields, empty where the receiver leaves them out), `filed_under` (the domain DMARKOFF files the report under, our choice and not the receiver's), `window_begin` and `window_end` of the report, and `received`, when it arrived. `published_domain` comes from the raw XML and is empty for Zoho's w03 to w06, whose four late reports we read in DMARKOFF only. `published_sp` equals `p` where the report has no `sp` (Yahoo's reports, and Seznam's for w03 to w06).
- **`dns.json`**: the case records, the empty `_dmarc` names between them and `mailpath.io`, the parent's record, the MX records of the From names of w00 to w04 and the empty `_dmarc.io`, right before sending, as a caching resolver returned them. `queries` counts the identical answers recorded.
- **`followup.csv`**: thirteen single messages sent on 16 December 2026 to one Mail.ru and one Yandex mailbox, to settle two questions the run left open: `id`, `time` (of the final event, UTC), `recipient_domain`, `mail_from_domain`, `header_from`, `event`, `code`, `reply`.

The files were written by scripts in our private repository from Mailgun's events, GlockApps' results and the reports. GlockApps' provider groups cover 41 of the 47 addresses; the five filter seeds and the monitoring address appear in `events.csv` only.

Seed domains that identify the service are replaced with labels, as in [dmarc-quarantine-mailbox-providers](../dmarc-quarantine-mailbox-providers/), and the same label stands for the same domain in all folders:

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

- One run, one message per address and case, one or two seeds at most providers. The follow-up is single messages to two mailboxes.
- A tree walk that doesn't support `psd` can't be seen here: without a `psd` tag, both methods find the same record in these cases. The data shows who acted on `psd=n`, not who uses a suffix list. Only GMX, WEB.DE, mail.com and Seznam say how they look the policy up (`discovery_method`).
- Six providers treat failing mail the same under `p=none` and `p=reject` as far as placement goes: Mail.ru, Yandex, Rambler, ukr.net, freenet and Interia. Mail.ru is told apart by its replies and reports.
- `psd=n` was tested on names below `mailpath.io`, not on a registered domain, where it matters if the public suffix above publishes a DMARC record.
- Placement shows what happened to a message, not which policy was selected; the reports do, for the providers that send them. An accepted message can still have failed DMARC.
- There is one record between the From domain and `mailpath.io` in w01 and w02. The data can't show which of two such records Mail.ru would take.
- In w01 and w02 the MAIL FROM domain is also the name with the nearest record. Only the follow-up separates the two, for Mail.ru.
- The failing mail is SPF softfails from Mailgun's shared IPs, which carry their own reputation, not a real spoofing source.
- Placement was read once, four hours after sending. "Not delivered" with a `250` in `events.csv` means not in the inbox or the spam folder at that time.
- The article also counts Mail.ru's replies in our earlier tests. Those of 2026-10 and 2026-11 are in [broken-spf-records-mailbox-providers](../broken-spf-records-mailbox-providers/) and [dmarc-quarantine-mailbox-providers](../dmarc-quarantine-mailbox-providers/); five more, three citing DMARC and two citing spam, are in [dmarc-version-tag-mailbox-providers](../dmarc-version-tag-mailbox-providers/).
- Two things the article says about reports can't be checked here: `treewalk` in reports from small mail servers comes from the reports DMARKOFF receives, and `pct` next to `np` in Google's reports is in the raw XML, which isn't in this folder.
- Receivers change their filtering without notice. This describes 11 to 16 December 2026.

## How to cite

This folder:

> Markau, A. (2026). *DMARC tree walk and psd at mailbox providers: data* [Data set]. GitHub. https://github.com/dmarcoff/articles/tree/main/dmarc-tree-walk-mailbox-providers

For licensing, see [License](../README.md#license) in the repository README.
