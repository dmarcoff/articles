# Screenshots

Images used in the article, taken on 2026-12-13 from Mailgun's logs of run v1. The local part of each seed address is replaced with dots, and the rest of the page is hidden. Times are UTC+3. In the v02 row of the first image, part of our own Message-ID is missing (`v1.v@v02.mailpath.io`); the masking cut it by mistake.

| File | What it shows | How it was made |
|---|---|---|
| `01-mailgun-outlook-v00-v04.png` | One Outlook.com seed (outlook.de), all five cases: v00 and v04 refused with `5.7.509 ... has a DMARC policy of reject`, v01, v02 and v03 delivered | Mailgun logs, delivered and failed events at outlook.de |
| `02-mailgun-icloud-v00-v04.png` | The iCloud seed, all five cases: v00, v02, v03 and v04 refused with `5.7.1 Your message was rejected due to mailpath.io's DMARC policy`, v01 delivered | Mailgun logs, delivered and failed events at icloud.com |
