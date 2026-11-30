# Mailgun run q2 (2026-11-29)

The repeat of q1's `p=none`, `p=quarantine`, `pct=0` and `t=y` cases (q01, q02, q05 and q06 of
`cases/dmarc-quarantine.yaml`), decided after q1's review: placement is noisier than an SMTP refusal, and
q1's q05 had reached only 32 of the 47 addresses, 28 minutes before the cases it is compared with. Same
case domains, same records as in q1, same 47 GlockApps addresses (46 seeds and the monitor), Mailgun's
shared IPs, DKIM signing off. This time all four cases went to every address within one minute.

| Case | SPF | DMARC | Sent (UTC) | Delivered by Mailgun | GlockApps test |
|---|---|---|---|---|---|
| q01 | `ip4:192.0.2.1 ~all` | `p=none` | 13:00 | 45 of 47 | 2026-11-29-12:53:52:224t |
| q02 | `ip4:192.0.2.1 ~all` | `p=quarantine` | 13:00 | 45 of 47 | 2026-11-29-12:53:54:794t |
| q05 | `ip4:192.0.2.1 ~all` | `p=quarantine; pct=0` | 13:00 | 44 of 47 | 2026-11-29-12:53:56:146t |
| q06 | `ip4:192.0.2.1 ~all` | `p=quarantine; t=y` | 13:00 | 44 of 47 | 2026-11-29-12:53:57:159t |

**Sending right after the switch avoided q1's refusals.** The domains were verified with Mailgun's SPF
(active at 12:55:32), then switched to the case records. A script waited until all four Route 53 name
servers served the case SPF (13:00:26), wrote `dns.json` and sent the four cases in parallel, 13:00:28 to
13:01:07. Mailgun queued 47 of 47 for each case and refused none; the domains were still active after the
send.

## Placement

Read four hours after the send (17:05Z), as in q1. GlockApps groups 41 of the 46 tracked seeds by
provider; the other five are filter seeds without a group. I inbox, S spam, **H** accepted with `250` and
in neither inbox nor spam (held), R refused, D deferred with `451` at every attempt until Mailgun gave up
eight hours later (`602 Too old`, 21:06 UTC).

| Provider (seeds) | q01 none | q02 quarantine | q05 `pct=0` | q06 `t=y` | Against q1 |
|---|---|---|---|---|---|
| Gmail (3) | I | S | I | S | same |
| Google Workspace (1) | I | S | I | S | q05 new (q1: not sent) |
| Microsoft 365 (4) | S (Junk) | **H** | S (Junk) | **H** | same; q05 now 4 of 4 |
| Zoho (1) | I | **H** | **H** | **H** | q05 new: held, as q02 |
| Apple (1) | I | S | S | S | q05 new: spam, as q02 |
| GMX.de, WEB.DE, mail.com (3) | I | S | I | S | same |
| gmx.com (1) | I | S | I | S | q05 new: inbox, as q01 |
| Libero (1) | I | S | I | S | same |
| Virgilio (1) | I | S | I | S | q05 new: inbox, as q01 |
| Naver (1) | I | S | I | S | same |
| Seznam, Amazon WorkMail, Proton, mailo (1 each) | I | S | S | S | same |
| Onet (1) | I | **I** | I | **I** | same |
| Vodafone (1) | I | I | I | I | q05 new |
| La Poste (1) | S | S | R 5.7.20 no DKIM | R 5.7.20 no DKIM | q05, q06 changed (q1: S) |
| Mail.ru (1) | R spam | R spam | R spam | R spam | q02, q06 changed (q1: S); q05 new |
| Rambler, ukr.net, freenet (3) | S | S | S | S | same |
| Outlook.com, Hotmail, .fr, .de (6) | S | S | S | S | same; q05 now 6 of 6 |
| Yahoo, AOL, AT&T (5) | S | S | S | S | same; q05 now 5 of 5 |
| Yandex (1) | S | S | S | S | q05 new |
| Interia (1) | D | D | D | D | same |
| Barracuda (filter seed) | P | **H** | P | **H** | same |

Totals over the 41 grouped seeds:

| Case | Inbox | Spam | Held | Refused | Deferred |
|---|---:|---:|---:|---:|---:|
| q01 none | 19 | 20 | 0 | 1 | 1 |
| q02 quarantine | 2 | 32 | 5 | 1 | 1 |
| q05 `pct=0` | 13 | 24 | 1 | 2 | 1 |
| q06 `t=y` | 2 | 31 | 5 | 2 | 1 |

P and H for Barracuda as in q1: `250 OK (...: 250 OK id=...)` and GlockApps received the message, or a
bare `250 OK (...)` and GlockApps' Barracuda probe stayed unfinished (q02, q06). Of the five ungrouped
seeds, two were not seen for q02 and q06 and none for q01 and q05: Barracuda and, by the Mailgun events
(five `Outlook 365` deliveries per case), most likely the ungrouped seed Microsoft 365 also hosts.

- **Quarantine reproduces.** q02 against q01 moves the same 16 seeds at 11 providers from inbox to spam
  as in q1, and the same five (four Microsoft 365 tenants, Zoho) accept and hold it. Onet and Vodafone
  deliver it to the inbox again. Only Mail.ru changed: it refused q02 as spam (q1: spam folder).
- **No visible effect of `t=y`, second run.** q06 equals q02 everywhere except La Poste, which refused
  q06 and q05 (`550 5.7.20 ... DKIM n'est pas configure`) while it put q01 and q02 in spam. That refusal
  doesn't follow `t=y`.
- **`pct=0` on the full list.** Placed as `p=none`: Gmail (3), Google Workspace, GMX.de, WEB.DE, mail.com,
  gmx.com, Libero, Virgilio, Naver, Microsoft 365 (Junk, 4 of 4) and Barracuda (passed on). Placed as
  `p=quarantine`: Zoho (held), Apple, Seznam, WorkMail, Proton, mailo (spam). q1's split holds in full;
  Google Workspace, gmx.com and Virgilio join the first group, Zoho and Apple the second.
- **Receivers that vary between runs:** Mail.ru now refuses every DMARC-failing case at SMTP (q1 refused
  q01 and q03 and filed q02 and q06 in spam); La Poste refused q05 and q06 (q1 refused only q03, also
  `5.7.20`).
- **No bounce after a `250`** anywhere by 05:32 UTC on 2026-11-30, Microsoft 365 and Zoho included.
  Interia deferred all four with `451 ... Deferred due to SPF unsafe` until Mailgun gave up.
- **Microsoft SCL**, from GlockApps' header-derived flags (diagnose, 2026-11-29 ~17:30Z): q01 and q05
  carry "Exchange SCL 5-6" on 11 Microsoft mailboxes, q02 and q06 "Exchange SCL 7-9" on the six
  Outlook.com and Hotmail ones (the tenants held them). Same split as q1's headers.

## Receiver headers

GlockApps' Header view, one seed per provider, read 2026-11-29 by 20:06Z; Apple's seed in all four cases
on 2026-11-30 at about 05:45Z (`headers.csv`). Empty cells: not read in q2.

| Provider | q01 none | q02 quarantine | q05 `pct=0` | q06 `t=y` |
|---|---|---|---|---|
| Gmail | | `dis=QUARANTINE` | | |
| Google Workspace | | | `dis=NONE`, inbox | |
| Hotmail | | | `action=none`, SCL 5, Junk | |
| Naver | | | `dis=NONE`, inbox | |
| Onet | | | `applied-disposition=none`, inbox | `applied-disposition=quarantine`, `X-Disposition-Quarantine`, inbox |
| Libero, Virgilio | | | `X-Iol-Dmarc: fail_monitor`, inbox | |
| gmx.com | | | `policy.dmarc=quarantine`, inbox | |
| Apple | `dmarc-policy=none`, `MOVE_TO_FOLDER/INBOX`, score 2.422 | `dmarc-policy=quarantine`, `DMARCINFO/Junk`, 4.424 | the same as q02, record quoted with `pct=0` | the same as q02, record quoted with `t=y` |
| Proton | spam score 101, inbox, no DMARC action | `Action set by DMARC`, `X-Spam: Yes` | `dis=none`, no DMARC action, score 101, spam | `dis=none`, `Action set by DMARC`, `X-Spam: Yes` |

- **Apple applies quarantine whatever `pct` or `t` says.** `X-Dmarc-Policy` quotes the record it found,
  `pct=0` and `t=y` included; `X-Dmarc-Info` and `X-Apple-Action` are the same for q02, q05 and q06, and
  `X-Icl-Score` is exactly 2.002 higher than for q01 in all three. First header read in either run that
  shows `t=y` at all, as a quoted tag.
- **Proton's DMARC filter skips `pct=0`.** Authentication-Results says `dis=none` for every case, but
  rspamd's `X-Rspamd-Pre-Result: ... module=dmarc; Action set by DMARC` is on q02 and q06, not on q01 or
  q05. q05 still went to spam with the same spam score (101) as q01 in the inbox; the headers don't show
  why.
- **Onet applies quarantine to `t=y` in full** (applied and evaluated disposition, `X-Disposition-Quarantine:
  Quarantined due to DMARC policy`, rspamd's DMARC action) and still delivers it to the inbox.
- **Google Workspace, Naver, Onet, Italiaonline and Outlook.com write `none` for `pct=0`,** as in q1 for
  those read then; Google Workspace and Virgilio are new. United Internet writes `policy.dmarc=quarantine`
  for q05 and delivers it to the inbox (gmx.com now, GMX.de in q1).

## Files

- `events.csv`: every Mailgun event for these messages up to 2026-11-30 05:32 UTC (last event 2026-11-29
  21:05:59), recipients reduced to their domain.
- `dns.json`: the case records right before sending (13:00:26), asked of each of the zone's four Route 53
  name servers with dig; `servers` lists those that gave the answer (all four for every TXT record).
- `glockapps.csv`: GlockApps' per-group placement, `not_delivered` meaning refused, deferred or held (see
  `events.csv`). `headers.csv`: the DMARC part of the receivers' headers, some values shortened, without
  seed addresses. Both written to CSV by a script in our private repository,
  which checks the grouped counts against GlockApps' totals for every test.

## DMARC aggregate reports

Still due: the reports whose window covers 2026-11-29. The case domains are q1's, so a report's window
tells the two runs apart; q1's reports all cover 2026-11-25 (Seznam and Zoho 2026-11-24).
