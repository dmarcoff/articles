# Mailgun run q1 (2026-11-25)

What does a receiver do with a message that fails DMARC when the domain publishes `p=quarantine`? RFC 9989
lets it deliver to spam, hold the message where the recipient doesn't look, or apply local policy, and says
nothing about which. g5 answered the question for `p=reject`; this run asks it for `p=quarantine`, with
`p=none` and `p=reject` on the same day for comparison, plus the legacy `pct=0` and RFC 9989's `t=y`.

The cases of `cases/dmarc-quarantine.yaml` fail SPF on `ip4:192.0.2.1`, an address reserved for
documentation that matches no sender, and none signs DKIM for its own domain. Mailgun adds its own
`d=mailgun.org` signature for Gmail, the Yahoo family and United Internet; it doesn't align. Each
subdomain is the From and the MAIL FROM domain and publishes its own DMARC record with `rua=` to
DMARKOFF. The messages went once each through Mailgun's shared IPs to 47 GlockApps addresses: 46 seeds
(g5's list without three removed seeds, plus three Microsoft 365 mailboxes, Proton and Rambler) and
GlockApps' monitor.

| Case | SPF | DMARC | Sent (UTC) | Delivered by Mailgun | GlockApps test |
|---|---|---|---|---|---|
| q00 | `include:_spf.mailgun.org -all` (pass) | `p=quarantine` | 13:29 | 47 of 47 | 2026-11-25-13:28:11:443t |
| q01 | `ip4:192.0.2.1 ~all` | `p=none` | 13:59 | 45 of 47 | 2026-11-25-13:28:16:113t |
| q02 | `ip4:192.0.2.1 ~all` | `p=quarantine` | 13:59 | 46 of 47 | 2026-11-25-13:28:18:194t |
| q03 | `ip4:192.0.2.1 -all` | `p=quarantine` | 13:59 | 42 of 47 | 2026-11-25-13:28:20:344t |
| q04 | `ip4:192.0.2.1 ~all` | `p=reject` | 13:59 | 18 of 47 | 2026-11-25-13:28:22:090t |
| q05 | `ip4:192.0.2.1 ~all` | `p=quarantine; pct=0` | 13:31 | 31 of 32 sent | 2026-11-25-13:28:23:534t |
| q06 | `ip4:192.0.2.1 ~all` | `p=quarantine; t=y` | 13:59 | 46 of 47 | 2026-11-25-13:28:24:897t |

**Mailgun now refuses domains it marks unverified.** The case records leave Mailgun's SPF out, so the
domains were verified with `include:_spf.mailgun.org` and switched right before sending, as in g5. About
five minutes after the switch Mailgun re-checked and its API answered "Domain ... is not allowed to send:
The domain is unverified" (280 `rejected` events, left out of `events.csv`). In g5 the domains stayed
active. The control and 32 of q05's messages had gone out by then. The other five cases went out after a
second verification, in parallel, the moment the switch was visible (13:59:03 to 13:59:37). q05's
remaining 15 addresses stayed refused and go out with run q2. The records went live at 13:28:08 (first
switch) and 13:59:03 (second); `dns.json` is the snapshot of 14:00:50.

## Placement

GlockApps groups 41 of the 46 tracked seeds by provider; the other five are filter seeds without a group,
as in g5. No T-Online seed is in this list. I inbox, S spam, T tab, **H** accepted with `250` and in
neither inbox nor spam four hours later (held), R refused, D deferred with `451` at every attempt until
Mailgun gave up eight hours later (`602 Too old`), `-` not sent.

| Provider (seeds) | q00 pass | q01 none | q02 quarantine | q03 `-all` | q04 reject | q05 `pct=0` | q06 `t=y` |
|---|---|---|---|---|---|---|---|
| Gmail (3) | I | I | S | S | R 5.7.26 | I | S |
| Google Workspace (1) | I | I | S | S | R 5.7.26 | - | S |
| Microsoft 365 (4) | I | S (Junk) | **H** | **H** | R 5.7.509 after 250 | S (3), - (1) | **H** |
| Zoho (1) | I | I | **H** | **H** | R 5.7.1 DMARC | - | **H** |
| Apple (1) | I | I | S | S | R 5.7.1 DMARC | - | S |
| GMX.de, WEB.DE, mail.com (3) | I | I | S | S | R 554 DMARC | I | S |
| gmx.com (1) | I | I | S | S | R 554 DMARC | - | S |
| Libero (1) | I | I | S | S | S | I | S |
| Virgilio (1) | I | I | S | S | S | - | S |
| Naver (1) | I | I | S | R SPF | H | I | S |
| Seznam (1) | I | I | S | S | H | S | S |
| Amazon WorkMail (1) | I | I | S | S | H | S | S |
| Proton (1) | I | I | S | S | S | S | S |
| mailo (1) | I | I | S | S | R | S | S |
| Onet (1) | I | I | **I** | R 5.7.23 | R 5.7.1 | I | **I** |
| Vodafone (1) | I | I | I | I | I | - | I |
| La Poste (1) | I | S | S | R 5.7.20 no DKIM | R 5.7.1 DMARC | S | S |
| Mail.ru (1) | I | R spam | S | R spam | R 5.7.1 DMARC | - | S |
| Rambler, ukr.net, freenet (3) | I | S | S | S | S | S | S |
| Outlook.com, Hotmail, .fr, .de (6) | S | S | S | S | R 5.7.509 | S (2), - (4) | S |
| Yahoo, AOL, AT&T (5) | S | S | S | S | R 5.7.9 | S (3), - (2) | S |
| Yandex (1) | S | S | S | S | R 5.7.1 DMARC | - | S |
| Interia (1) | T Offers | D | D | R 5.7.1 | D | D | D |
| Barracuda (filter seed) | P | P | **H** | **H** | R 550 blocked | P | **H** |

Barracuda's filter seed has no placement in GlockApps, only a score. P means its server answered
`250 OK (...: 250 OK id=...)`, the downstream server's acceptance included, and GlockApps received the
message; H means a bare `250 OK (...)` without the downstream part, and GlockApps never received it (its
Barracuda probe stayed unfinished for q02, q03, q04 and q06). Proofpoint's filter seed accepted all seven
messages, q04 included; what it did after that isn't visible.

- **Quarantine itself (q02 against q01) moves 16 seeds at 11 providers from inbox to spam:** Gmail,
  Google Workspace, Apple, United Internet (GMX, WEB.DE, mail.com, gmx.com), Libero, Virgilio, Naver,
  Seznam, Proton, mailo and Amazon WorkMail. No receiver refused `~all` under quarantine.
- **All four Microsoft 365 tenants and Zoho accept the message and hold it** (q02, q03, q06): `250`, no
  bounce, nothing in the inbox or the spam folder. Under `p=none` the same tenants file it in Junk. That
  matches Microsoft's default `DmarcQuarantineAction=Quarantine` (admin quarantine); the tenants'
  settings are GlockApps'.
- **Barracuda holds quarantined mail as well:** it accepted q02, q03 and q06 without passing them on,
  passed on q00, q01 and q05, and refused q04 (`550 ... blocked`, as in g5).
- **No effect at Onet and Vodafone,** which deliver quarantined mail to the inbox. Outlook.com, the Yahoo
  family, Yandex, La Poste, Rambler, ukr.net and freenet put the message in spam under `p=none` already
  (some of them even the control), so quarantine adds nothing visible there.
- **`-all` under quarantine** was refused by Interia, Onet and Naver citing SPF, as in g5, by La Poste
  (`5.7.20`, "DKIM n'est pas configure") and by Mail.ru (spam). Everywhere else `-all` went where `~all` went.
- **`pct=0` is read as `p=none`** by Gmail, United Internet, Libero, Naver, Onet (by its header),
  Microsoft 365 (Junk instead of held) and Barracuda (passed on). Seznam, Proton, mailo and WorkMail
  treat it as quarantine.
- **No receiver reads `t=y`:** q06 equals q02 at every grouped seed and at Barracuda.
- **q04 repeats g5 m22.** Naver, Seznam and WorkMail accept the rejected message and hold it, as in g5.
- **Interia defers `~all` whatever the policy,** `p=none` included: `451 4.4.0 ... Deferred due to SPF
  unsafe` seven times, then Mailgun gave up with `602 Too old` (22:04 UTC), as in g5. It refuses `-all`.
- **No Microsoft 365 tenant bounced a held message later:** by 09:30 UTC the next day Mailgun had no
  failure for q02, q03 or q06 at those tenants, while q04's came back seconds after the `250`.

## Receiver headers

GlockApps' Header view, one seed per provider, read 2026-11-25 18:00Z to 18:15Z (`headers.csv`).

| Provider | q01 none | q02 quarantine | q05 `pct=0` | q06 `t=y` |
|---|---|---|---|---|
| Gmail | `dis=NONE` | `dis=QUARANTINE` | `dis=NONE` | `dis=QUARANTINE` |
| Outlook.com | `action=none`, SCL 5 | `action=quarantine`, SCL 7 | `action=none`, SCL 5 | `action=quarantine`, SCL 7 |
| Microsoft 365 | `action=none`, SCL 5 | held, no headers | `action=none`, SCL 5 | held, no headers |
| Naver | | `dis=QUARANTINE` | `dis=NONE` | `dis=QUARANTINE` |
| Onet | | `policy.applied-disposition=quarantine`, `X-Disposition-Quarantine` | `applied-disposition=none` | `applied-disposition=quarantine`, `X-Disposition-Quarantine` |
| Libero | | `X-Iol-Dmarc: fail_quarantine` | `fail_monitor` | `fail_quarantine` |
| Proton | `(p=none dis=none)` | `(p=quarantine dis=none)`, `X-Spam: Yes` | `(p=quarantine dis=none)` | |

- **The receivers that write a disposition agree with the placement table:** none for `pct=0`,
  quarantine for `t=y`.
- **Onet says it applied quarantine and still files the message in the inbox** (q02, q06), and adds
  `X-Disposition-Quarantine: Quarantined due to DMARC policy` to both (seen on 2026-12-02, when every Onet
  message of both runs was checked for it; q01 and q05 have none).
- **Proton writes `dis=none` under every policy** and still files q02 and q05 in spam.
- **GMX, Yahoo, Apple and ukr.net write only the published policy:** GMX's `policy.dmarc=quarantine`
  is the same for q02 (spam) and q05 (inbox). La Poste, Mail.ru and WorkMail write `dmarc=fail` without a
  policy. Yandex, Rambler, freenet, Seznam and mailo write no DMARC result; Vodafone checks no DMARC at all.
- **Microsoft raises SCL from 5 to 7 under quarantine** and changes the compauth reason from `001` to `000`.
  Outlook.com still files the message in Junk.

## Files

- `events.csv`: every Mailgun event for these messages up to 2026-11-26 09:30 UTC, recipients reduced
  to their domain. Mailgun's own `rejected` events of the first attempt are left out: they carry no recipient.
- `dns.json`: the case records as resolved at 14:00:50, after the second switch.
- `glockapps.csv`: GlockApps' per-group placement, with `not_delivered` (refused, deferred or held; see
  `events.csv`) apart from `not_sent` (q05's remainder). `headers.csv`: the DMARC part of the receivers'
  headers, without seed addresses. `dmarc.csv`: the aggregate reports, one row per case, reporter and
  authentication result. All three written to CSV by a script in our private repository.

## DMARC aggregate reports

DMARKOFF project 1012, the reports whose window covers 2026-11-25, read 2026-11-27 up to 23:00Z
(`dmarc.csv`). Seznam's window runs from 23:00Z the day before. Microsoft 365's reports came in between
04:25Z and 19:27Z on 2026-11-27, 28 to 43.5 hours after the window closed; for q01 none had arrived by
23:00Z, 47 hours after, and DMARKOFF dropped no report of the project on arrival. Zoho's reports arrived
at 19:21Z the same day; they state a window of 2026-11-24 08:00Z to 2026-11-25 08:00Z, which ends before
the send, as in g4 and g7, and are filed under 2026-11-24. La Poste sent none: by 2026-12-02 13:30Z,
seven days after the send, nothing had arrived for this run (it reported for g1 after about 143 hours, and
for none of g4, g5 and g7). In parentheses: the messages a report counts, where it differs from the case's
other reports.

| Reporter (messages) | q00 pass | q01 none | q02 quarantine | q03 `-all` | q04 reject | q05 `pct=0` | q06 `t=y` |
|---|---|---|---|---|---|---|---|
| Google (5) | none | none | quarantine | quarantine | reject | none, `sampled_out` (4) | quarantine |
| Yahoo (5) | none | none | quarantine | quarantine | reject | none (3) | quarantine |
| Outlook.com (6) | none (5) | none | quarantine | quarantine | reject | none (2) | quarantine |
| Microsoft 365 (5) | none | not in | quarantine | quarantine | reject | none (4) | quarantine |
| Zoho (1) | none | none | quarantine | quarantine | reject | - | quarantine |
| GMX Mail (2), WEB.DE Mail (1), mail.com (1) | none | none | quarantine | quarantine | reject | **quarantine** (GMX 1) | quarantine |
| Seznam (1) | none | none | quarantine | quarantine | reject | **quarantine** | quarantine |
| Mail.ru (1) | none | none | quarantine | quarantine | reject | - | quarantine |
| Interia (1), Amazon SES (WorkMail, 1) | none | | | | | | |

Every row but q00's fails DMARC: SPF softfails (`fail` for q03) and the only DKIM signature, Mailgun's
`d=mailgun.org` (three of Google's five copies, all of Yahoo's), doesn't align. Microsoft 365's five are the
four tenants plus one ungrouped seed that Microsoft 365 also hosts; Google's fifth is an ungrouped seed on
Google Workspace. Outlook.com counted five of its six copies of the control.

- **The disposition is the published policy at every reporter,** refused messages included: `reject` for
  q04 everywhere, and q06 (`t=y`) reported exactly as q02. The only override in any report is Google's
  `sampled_out` for q05.
- **`pct=0` is reported three ways.** Google writes `none` with `sampled_out`, the one report that says
  why the policy wasn't applied. Yahoo, Outlook.com and Microsoft 365 write `none` without an override.
  United Internet and Seznam write `quarantine`.
- **United Internet's report contradicts its placement:** `quarantine` for q05, which GMX, WEB.DE and
  mail.com delivered to the inbox. Its header writes `policy.dmarc=quarantine` too, so neither says that
  `pct=0` was applied. Seznam's `quarantine` matches its placement (spam).
- **A report says what DMARC decided, not what happened to the message.** Mail.ru refused q01 and q03 at
  SMTP as spam and reported `none` and `quarantine`. Seznam accepted q04 with `250`, held it and reported
  `reject`. Outlook.com reports `quarantine` for messages it files in Junk, as under `p=none`. Microsoft
  365's `quarantine` is the admin quarantine: the message held, not delivered to Junk. Zoho, which holds
  it too, reports `quarantine` as well.
- **Interia and WorkMail reported only the control.** Interia deferred the other cases and refused q03 on
  SPF. WorkMail accepted all seven, but Amazon SES's report came for q00 alone (2026-11-26 11:03Z, lag 11
  hours); for the other six there was none by 2026-11-27 23:00Z, 35 hours past its longest wait (11.5
  hours).
- **No reports at all** from Apple, Proton, Libero, Virgilio, Naver, Onet, Yandex, Rambler, ukr.net,
  freenet, mailo, Vodafone, La Poste or the Barracuda and Proofpoint filter seeds. Onet's header (applied
  quarantine, inbox) and Proton's (`dis=none`, spam) can't be checked against a report.
