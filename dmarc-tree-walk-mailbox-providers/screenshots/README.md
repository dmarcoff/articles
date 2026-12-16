# Screenshots

Images used in the article, taken on 2026-12-13 from Mailgun's logs of run w1. The local part of each seed address is replaced with dots, and the rest of the page is hidden. Times are UTC+3.

| File | What it shows | How it was made |
|---|---|---|
| `01-mailgun-gmail-w00-w06.png` | One Gmail seed, all seven cases: w00, w01 and w02 refused with the same `5.7.26 Unauthenticated email from mailpath.io is not accepted due to domain's DMARC policy`, w03 to w06 delivered | Mailgun logs, delivered and failed events at one of the three Gmail seeds; the rows of the other two hidden |
| `02-mailgun-mailru-w00-w06.png` | The Mail.ru seed, all seven cases: w00 refused citing the domain owner's DMARC policy, w01 and w02 refused as spam like w05 and w06, w03 and w04 delivered | Mailgun logs, delivered and failed events at mail.ru; Mail.ru's support token, error code and ID shortened with an ellipsis |
