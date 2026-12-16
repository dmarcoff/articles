# Mailgun run v1 (2026-12-11)

Five cases, one message each to the same 47 GlockApps addresses: 41 seed mailboxes at 21 mailbox providers, five filter seeds and GlockApps' monitoring address. Sent through Mailgun's shared IPs. The cases are in [the folder's README](../../README.md#the-cases).

## The send

1. At 07:51:58Z the DMARC records went into Route 53, with Mailgun's SPF so that Mailgun could verify the domains. At 07:55:13Z the SPF was switched to the case record. The times are from AWS CloudTrail.
2. At 07:58:38Z the sending script recorded the answers in `dns.json`, through a caching resolver.
3. The five cases went out in parallel at 07:58:40-07:59:14Z. Mailgun accepted all 235 messages.

The receivers' reports are the independent evidence that the records were live. SPF softfails in every report row, as the case SPF makes it. Every reporter gives `p=none` for v01, and at least three give it for each of v02, v03 and v04, where the parent has `reject`.

## Placement and SMTP

Placement was read at 08:24Z and at 12:29Z; nothing changed folder in between. A message that ended like v00 counts as "ignored", one that ended like v01 as "read".

| Receiver (seeds) | v02 `v=dmarc1` | v03 `V=DMARC1` | v04 `v` second | How it shows |
|---|---|---|---|---|
| Gmail (3), Google Workspace (1) | read | read | read | v00 refused `5.7.26`; v01 to v04 inbox |
| Outlook.com, Hotmail (6), Microsoft 365 (4) | read | read | ignored | v00 and v04 refused or bounced, `5.7.509`; v01 to v03 Junk |
| mailo (1) | read | read | ignored | v00 and v04 refused; v01 to v03 inbox |
| Libero, Virgilio (1 each) | read | read | ignored | v00 and v04 spam; v01 to v03 inbox |
| Seznam (1) | read | read | ignored | v00 and v04 accepted and not seen¹; v01 to v03 inbox |
| La Poste (1) | read | ignored | ignored | v00, v03, v04 refused `5.7.1`, "DMARC policy"; v01, v02 spam |
| Yahoo, AOL, AT&T (5), Zoho (1) | ignored | ignored | read | v00, v02, v03 refused (`5.7.9`, `5.7.1`); v01, v04 spam |
| Naver (1) | ignored | ignored | read | v00, v02, v03 accepted and not seen¹; v01, v04 inbox |
| Mail.ru (1) | ignored | read | ignored | v00, v02, v04 refused citing DMARC; v01, v03 refused as spam |
| Yandex (1) | ignored | unclear² | unclear² | v00, v02 refused; v01, v03, v04 spam |
| GMX, WEB.DE, mail.com (4) | ignored | ignored | ignored | v00, v02 to v04 refused; v01 inbox |
| iCloud, Vodafone, Onet (1 each) | ignored | ignored | ignored | v00, v02 to v04 refused; v01 inbox |
| Proton (1) | ignored | ignored | ignored | v00, v02 to v04 spam; v01 inbox |
| Amazon WorkMail (1) | ignored | ignored | ignored | v00, v02 to v04 accepted and not seen¹; v01 inbox |
| Rambler, ukr.net, freenet, Interia (1 each) | ? | ? | ? | both controls ended alike |

¹ Accepted with `250` and in neither the inbox nor the spam folder four and a half hours later. Seznam's and WorkMail's (Amazon SES) reports give `disposition=reject`. Naver sends no reports.

² Spam, as for v01. Less than four hours later, in [run w1](../../../dmarc-tree-walk-mailbox-providers/results/w1/), the same mailbox also put mail under `mailpath.io`'s `p=reject` in spam (w00), so spam there doesn't show which record was read. Its refusal of v02 names `mailpath.io`. All other GlockApps groups treated the two policies the same way in both runs.

- **Google alone read all three.** Six providers ignored all three: GMX with WEB.DE and mail.com, Apple, Proton, Amazon WorkMail, Vodafone and Onet. The Barracuda filter seed did too.
- **Microsoft and Yahoo are opposites.** Microsoft read both changes in case and ignored `v` in second place; Yahoo, Zoho and Naver did the reverse.
- **The refusal doesn't always name the record that was used.** iCloud and Yandex name `mailpath.io`, where the applied policy is. Microsoft (v04), Mail.ru (v02, v04), Zoho (v02, v03) and La Poste (v03, v04) name the case's own domain, which publishes `none`, and refuse by the parent's `reject`.
- **Not told apart:** Rambler, ukr.net and freenet (spam for all five) and Interia. freenet greylisted v00, v02, v03 and v04 (`457`) but not v01, which could mean that it ignored all three; greylisting can also depend on Mailgun's IP.
- **Interia deferred every case** (`451 ... Deferred due to SPF unsafe`) until Mailgun gave up at 16:04Z (`602 Too old`). That is SPF, not DMARC.

## DMARC aggregate reports

44 reports with 140 messages of this run, read on 13 December (06:06Z, 18:35Z and 19:35Z) and a last time on 15 December at 07:01Z. The `reports` column of `dmarc.csv` adds up to more, because one file can cover several cases. The per-case table is in [summary.txt](../summary.txt).

- **No report contradicts the placement.** In all 32 rows for v02 to v04, the policy reported is the one the table above infers.
- **Mail.ru reports `none` for v01 and v03,** though it refused both as spam. The report tells which policy was found, not what happened to the message.
- In all 54 rows the disposition equals the published policy, DMARC fails and SPF softfails.
- **Microsoft 365 sent no report for v03.** The last check came more than three days after the send.
- No reports came from Naver, Yandex, Apple, Proton, La Poste, Libero, Virgilio, mailo, Vodafone, Onet, Rambler, ukr.net, freenet or Interia.
- We compared the policy in the raw XML with what DMARKOFF stored for 20 of the 44 files, and it matched. `published_domain` comes from these 20.
- Zoho names the From domain for v02 and v03 and gives `mailpath.io`'s policy. Everyone else whose file we read names the domain of the record used.
- `discovery_method` is `psl` from GMX, WEB.DE, mail.com and Seznam; the others leave it out.
- Some windows don't cover the send: Google's are labeled 2026-12-10 and Zoho's end at 08:00Z on 10 December, yet both count these messages.
- `filed_under` is where DMARKOFF files a report after checking the domain's record with its own checker. That checker took v02's and v03's records as the domain's own at the time and v04's as missing, so the v04 reports with `none` are filed under `mailpath.io`.
