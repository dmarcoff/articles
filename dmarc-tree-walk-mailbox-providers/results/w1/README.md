# Mailgun run w1 (2026-12-11)

Seven cases, one message each to the same 47 GlockApps addresses: 41 seed mailboxes at 21 mailbox providers, five filter seeds and GlockApps' monitoring address. Sent through Mailgun's shared IPs. The cases and what each way of finding the policy would do with them are in [the folder's README](../../README.md#the-cases).

## The send

1. At 11:20:25Z the records went into Route 53, with Mailgun's SPF everywhere so that Mailgun could verify the domains. At 11:35:29Z the SPF of w00, w01, w02, w05 and w06 was switched to the case record. w03 and w04 keep Mailgun's SPF. The times are from AWS CloudTrail.
2. At 11:36:41Z the sending script saw the case SPF and recorded the answers in `dns.json`, through a caching resolver.
3. The seven cases went out in parallel at 11:36:41-11:37:19Z. Mailgun accepted all 329 messages.

The receivers' reports are the independent evidence that the records were live. SPF softfails in every report row of w00, w01, w02, w05 and w06, as the case SPF makes it. Every reporter gives `p=none` for w05 and w06, where the parent has `reject`. Mail.ru's reports name the records at `w01.mailpath.io` and `w02.mailpath.io`, with `p=none; sp=none`. The reports have no field for the `psd` tag itself.

## Placement and SMTP

Placement was read at 15:34Z. w00, w01 and w02 have the same outcome at every address except Mail.ru's, whose reason differs, and w05 and w06 have the same outcome at every address.

| Receiver (seeds) | w00, w01, w02 | w03, w04 | w05, w06 |
|---|---|---|---|
| Gmail (3), Google Workspace (1) | refused `5.7.26`, names `mailpath.io` | inbox | inbox |
| Outlook.com, Hotmail (6) | refused `5.7.509` | inbox¹ | Junk |
| Microsoft 365 (4) | accepted, then bounced `5.7.509` | inbox¹ | Junk |
| Yahoo, AOL, AT&T (5) | refused `5.7.9` | spam | spam |
| GMX, WEB.DE, mail.com (4) | refused, "sender domain's DMARC policy" | inbox | inbox |
| iCloud (1) | refused `5.7.1`, names `mailpath.io` | inbox | inbox |
| Zoho, La Poste (1 each) | refused `5.7.1`, "DMARC policy" | inbox | spam |
| Vodafone, Onet, mailo (1 each) | refused | inbox | inbox |
| Seznam, Naver, Amazon WorkMail (1 each) | accepted and not seen² | inbox | inbox |
| Libero, Virgilio, Proton (1 each) | spam | inbox | inbox |
| Mail.ru (1) | w00 refused by DMARC; w01, w02 refused as spam | inbox | refused as spam |
| Rambler, ukr.net, freenet (1 each) | spam | inbox | spam |
| Yandex (1) | spam | spam | spam |
| Interia (1) | deferred (SPF) | a tab (Offers) | deferred (SPF) |

¹ Three single spam copies among the 20: one of Hotmail's in w03, one of Outlook.com's and one Microsoft 365 seed's in w04. Microsoft's reports give DMARC pass and `disposition=none` for all 11 messages they cover in each of w03 and w04, so it wasn't DMARC.

² Accepted with `250` and in neither the inbox nor the spam folder four hours later. Seznam's and WorkMail's (Amazon SES) reports give `disposition=reject`. Naver sends no reports.

- **`psd=n` changed nothing for the policy.** At 35 of the 41 seed mailboxes, at 15 of the 21 providers, w00 (`reject`) and w05 (`none`) ended up in different places, and all 35 treated w02 like w00, where RFC 9989 asks for none. Mail.ru, told apart by its replies and reports, selected `none` for w02, but for w01 as well (below).
- **`psd=n` changed nothing for alignment.** w04 was accepted at all 47 addresses. In the headers GlockApps parsed, 16 mailboxes say `dmarc=pass` for w04 and none says fail, and all 11 reporters that covered it give a pass. Together that is 14 of the 21 providers; for the other seven the result isn't known. A pass doesn't prove a suffix list: a receiver that aligns any From below the MAIL FROM domain passes w04 too.
- **Mail.ru took the intermediate record even without `psd=n`,** which fits a lookup that stops at the nearest record above the From domain. It refused w00 citing the domain owner's DMARC policy, but w01 and w02 as spam, with the text it uses for w05 and w06 (`p=none`). Its reports name the records. By both RFCs w01 gets `mailpath.io`'s `reject`. In w04 it passed, so it doesn't take the organizational domain for alignment from the nearest record.
- **Policy not told apart:** Rambler, ukr.net, freenet, Interia and Yandex. freenet greylisted w00, w01 and w02 (`457`) but not w05 and w06, which could mean that it saw `reject` in all three; greylisting can also depend on Mailgun's IP. ukr.net's headers say `dmarc=pass` for w04.
- **Interia deferred every case whose SPF softfails** (`451 ... Deferred due to SPF unsafe`) until Mailgun gave up at 19:42Z (`602 Too old`). That is SPF, not DMARC.

## Follow-up on 2026-12-16

Thirteen single messages to two of the same addresses, on the same DNS records (`followup.csv`), for two questions. Does Mail.ru find `wNN`'s record from the From domain or from MAIL FROM? And does Yandex refuse a message from `a.b.w00`, which it had put in spam?

By then Mailgun had marked w00 and w01 unverified, so MAIL FROM is one of two other domains of ours, neither of which gives an aligned pass: `dmarcjet.com` (`v=spf1 -all`) or `m08.mailpath.io`, a case of [broken-spf-records-mailbox-providers](../../../broken-spf-records-mailbox-providers/) whose record has no valid mechanism for Mailgun and ends in `-all`. Both publish `p=reject`.

- **Mail.ru finds the record from the From domain.** It refused m3 (From `a.b.w01`) as spam and the control m4 (From `a.b.w00`) citing DMARC. Only `_dmarc.w01` says `none`; the MAIL FROM domain's record and `mailpath.io`'s both say `reject`. It is one message and one control.
- **m1 and m2 show nothing about DMARC.** Mail.ru refused them because of the MAIL FROM domain, most likely because `dmarcjet.com` has no MX and no A record.
- **Yandex applies `mailpath.io`'s policy one, two and three labels below it** (y1, y2, y3, y8). Whether it stops at the nearest record isn't settled: it cited DMARC for four of the five messages with no record below `mailpath.io`, and for none of the four with a `p=none` record at `w01` or `w02`, but the fifth (y6) got the spam text as well.

## DMARC aggregate reports

72 reports with 204 messages of this run, read on 13 December (06:19Z and 18:40Z) and a last time on 16 December at 08:07Z. The `reports` column of `dmarc.csv` adds up to more, because one file can cover several cases. The per-case table is in [summary.txt](../summary.txt).

- Ten of the eleven reporters that covered w01 and w02 wrote `p=reject`, which only `mailpath.io` publishes. Nine of them also name `mailpath.io`; Zoho names the From domain and gives the parent's policy. Mail.ru wrote `w01.mailpath.io` and `w02.mailpath.io` with `p=none; sp=none`.
- `discovery_method` (RFC 9990) is `psl` from GMX, WEB.DE, mail.com and Seznam. Nobody here wrote `treewalk`; the others leave the field out.
- `np` comes from Google only: `reject` for w06, from its record, and the value of `sp` or `p` elsewhere. RFC 9990 has no element for `psd`, so the reports can't show whether a receiver read the tag, and none of the 68 XML files we read has one.
- In w00, w01, w02, w05 and w06 the disposition equals the published policy in every row.
- No reports came from Apple, Proton, La Poste, Libero, Virgilio, Naver, Yandex, mailo, Vodafone, Onet, Rambler, ukr.net or freenet. Interia reported w03 but not w04, which it accepted too.
- Zoho's report window is 2026-12-10 08:00Z to 2026-12-11 08:00Z, which ends before the send. It reported the refused w00 to w02 on 12 December and the accepted w03 to w06 only on 14 December.
