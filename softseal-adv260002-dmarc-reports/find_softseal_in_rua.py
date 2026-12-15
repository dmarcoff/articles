#!/usr/bin/env python3
"""A first pass through your own DMARC aggregate reports for SoftSeal-like records (ADV260002).

usage: find_softseal_in_rua.py REPORTS [--since 2026-10-01] [--until 2026-12-06] > review.tsv
REPORTS is a folder, read with its subfolders, or one file: .xml, .xml.gz, .zip, or archives inside a .zip. Hidden files
and folders are ignored, in a .zip too. Python standard library only; nothing leaves your machine. The table goes to stdout, all notes to stderr.

A record is listed when all of this holds:
  1. source_ip is in the ranges of spf.protection.outlook.com
  2. policy_evaluated says spf=pass: the receiver found an aligned SPF pass
  3. policy_evaluated doesn't say dkim=pass: DMARC passed on SPF alone. A missing value is a defect of the
     report: the record is listed as "missing" and counted separately
Reports that end before --since build the baseline: the *.onmicrosoft.com tenants whose signatures verified on your own
Microsoft 365 mail, separately for each From: domain. A report that starts before --since and has no valid end date may
reach past it, so it isn't used as baseline: its records are listed, and a note names it. Reports that start after
--until stay in the list and get "yes" in the "after fix" column, so that you can compare the two periods.

Labels, the most interesting first. Every signature is judged on its own, and the first label that fits is used:
  UNKNOWN TENANT, VERIFIED      a signature of an *.onmicrosoft.com tenant that the baseline doesn't have, and it verified
  UNKNOWN TENANT, NOT VERIFIED  the same, but the signature didn't verify, so the name proves nothing
  NO DKIM REPORTED              the report has no DKIM result for the record, or only "none": not signed
  OTHER DOMAIN                  a verified signature of another domain, or only signatures of other domains
  OWN NAME, NOT VERIFIED        your own DKIM domain or a tenant from the baseline, but no signature verified
  known                         a verified signature of your own DKIM domain or of a tenant from the baseline
A label is a reason to look, not proof. An unknown tenant can be your own second tenant, a contractor that relays
through its Microsoft 365, or a recipient that forwards your mail without rewriting the Return-Path.
"""
import argparse, gzip, hashlib, io, ipaddress, os, pathlib, re, sys, zipfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from xml.parsers import expat

# spf.protection.outlook.com on 2026-12-15. Check today's: dig +short txt spf.protection.outlook.com
NETS = [ipaddress.ip_network(n) for n in """40.92.0.0/15 40.107.0.0/16 52.100.0.0/15 52.102.0.0/16 52.103.0.0/17
104.47.0.0/17 2a01:111:f400::/48 2a01:111:f403::/49 2a01:111:f403:8000::/51 2a01:111:f403:c000::/51
2a01:111:f403:f000::/52""".split()]
TENANT = (".onmicrosoft.com", ".onmicrosoft.us", ".partner.onmschina.cn")
MAX_BYTES = 100 * 2**20         # unpacked size of one report
MAX_ELEMENTS = 3_000_000        # an element takes far more memory than its text
MAX_DEPTH = 3                   # archives inside archives


# Anyone can mail a report to a rua address, so nothing from a report or a file name is printed as it is.
def printable(s):
    return "".join(c if c.isprintable() else "?" for c in s)


def name(s):
    """A domain, an address or a DKIM result: no spaces, commas or = that could pass for another column or signature."""
    return re.sub(r"[^\w.:-]", "?", s.rstrip("."))[:253]


def note(s):
    print(printable(s), file=sys.stderr)


def documents(data, where, stats, depth=0):
    """Yield (where, XML bytes) from a file, unpacking .gz and .zip. One bad member doesn't hide the others."""
    try:
        if depth > MAX_DEPTH:
            raise ValueError("too many archives inside archives")
        if data[:2] == b"PK":
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for m in z.infolist():
                    if m.is_dir() or any(x.startswith(".") and x != ".." for x in pathlib.PurePosixPath(m.filename).parts):
                        continue
                    try:
                        with z.open(m) as f:
                            inner = limited(f)
                    except Exception as e:
                        stats["skipped"] += 1; note(f"skipped {where}/{m.filename}: {e}"); continue
                    yield from documents(inner, f"{where}/{m.filename}", stats, depth + 1)
        elif data[:2] == b"\x1f\x8b":
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as f:
                inner = limited(f)
            yield from documents(inner, where, stats, depth + 1)
        elif len(data) > MAX_BYTES:
            raise ValueError("too large")
        else:
            yield where, data
    except Exception as e:
        stats["skipped"] += 1; note(f"skipped {where}: {e}")


def limited(f):
    data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"more than {MAX_BYTES >> 20} MB unpacked")
    return data


def parse(doc):
    """The root element. Entity declarations are refused before anything is expanded, in any encoding."""
    elements = 0
    def refuse(*_):
        raise ValueError("has entity declarations")
    def count(*_):
        nonlocal elements
        elements += 1
        if elements > MAX_ELEMENTS:
            raise ValueError(f"more than {MAX_ELEMENTS} XML elements")
    doc = doc.lstrip()
    p = expat.ParserCreate(); p.EntityDeclHandler = refuse; p.StartElementHandler = count
    p.Parse(doc, True)
    root = ET.fromstring(doc)
    if root.tag.split("}")[-1] != "feedback":
        raise ValueError("not a DMARC aggregate report")
    return root


def text(node, path):
    """Find a path ignoring XML namespaces, which some reporters add."""
    for part in path.split("/"):
        node = next((c for c in node if c.tag.split("}")[-1] == part), None) if node is not None else None
    return (node.text or "").strip().lower() if node is not None else ""


def children(node, tag):
    return [c for c in node if c.tag.split("}")[-1] == tag] if node is not None else []


def within(d, parent):
    return bool(d and parent) and (d == parent or d.endswith("." + parent))


def files(path, stats):
    if not path.is_dir():
        yield path; return
    def skipped(e):
        stats["skipped"] += 1; note(f"skipped {e.filename}: {e.strerror}")
    for folder, subfolders, names in os.walk(path, onerror=skipped):
        subfolders[:] = sorted(d for d in subfolders if not d.startswith("."))
        for d in subfolders:
            if os.path.islink(os.path.join(folder, d)):
                stats["skipped"] += 1; note(f"skipped {os.path.join(folder, d)}: a link to a folder")
        yield from (pathlib.Path(folder, n) for n in sorted(names) if not n.startswith("."))


def utc_day(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).date().isoformat()


def period(root):
    """The first and the last day a report covers. A report that ends at midnight doesn't cover the next day.
    The last day is None if the report has no valid end."""
    begin, end = (text(root, f"report_metadata/date_range/{t}") for t in ("begin", "end"))
    try:
        day = utc_day(int(begin))
    except (ValueError, OverflowError, OSError):
        day = ""
    if day < "2012":            # the year DMARC was published
        raise ValueError("no valid date_range/begin")
    try:
        return day, utc_day(int(end) - 1) if int(end) > int(begin) else None
    except (ValueError, OverflowError, OSError):
        return day, None


def records(path, stats):
    seen = set()
    for p in files(path, stats):
        try:
            if not p.is_file():     # a pipe would block, a broken link has nothing to read
                raise OSError("not a regular file")
            data = p.read_bytes()
        except OSError as e:
            stats["skipped"] += 1; note(f"skipped {p}: {e}"); continue
        for where, doc in documents(data, str(p), stats):
            try:
                root = parse(doc)
                day, last = period(root)
            except Exception as e:
                stats["skipped"] += 1; note(f"skipped {where}: {e}"); continue
            digest = hashlib.sha256(doc).digest()
            if digest in seen and text(root, "report_metadata/report_id"):
                stats["copies"] += 1; continue
            seen.add(digest)
            stats["reports"] += 1
            stats["in period"] += stats["since"] <= (last or day) and day <= stats["until"]
            if last is None and day < stats["since"]:
                note(f"no valid date_range/end in {where}: it starts before {stats['since']} and may reach past it, so it isn't used as baseline")
            reporter = printable(text(root, "report_metadata/org_name"))[:100]
            if reporter[:1] in ("=", "+", "-", "@"):        # a formula in a spreadsheet
                reporter = "'" + reporter
            published = name(text(root, "policy_published/domain"))
            recs = children(root, "record")
            if not recs:
                note(f"no records in {where}")
            for rec in recs:
                sigs = {(name(text(d, "domain")), name(text(d, "result"))) for auth in children(rec, "auth_results") for d in children(auth, "dkim")}
                count = text(rec, "row/count")
                yield {
                    "day": day, "last": last, "reporter": reporter, "ip": name(text(rec, "row/source_ip")), "published": published,
                    "count": count[:20] if count.isascii() and count.isdigit() else "?",
                    "from": name(text(rec, "identifiers/header_from")), "to": name(text(rec, "identifiers/envelope_to")),
                    "spf_eval": text(rec, "row/policy_evaluated/spf"), "dkim_eval": name(text(rec, "row/policy_evaluated/dkim")),
                    "dkim": sorted((d or "?", res or "missing") for d, res in sigs if d or res not in ("", "none")),
                }


def from_microsoft(ip):
    """None if it isn't an address."""
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return None
    a = getattr(a, "ipv4_mapped", None) or a
    return any(a.version == n.version and a in n for n in NETS)


def tenant(d):
    """x.onmicrosoft.com, also for the hybrid routing domain x.mail.onmicrosoft.com. Empty for other domains."""
    for s in TENANT:
        if d.endswith(s):
            stem = d[:-len(s)]
            return (stem[:-5] if stem.endswith(".mail") else stem) + s
    return ""


def label(r, baseline):
    """baseline: the tenants already known for this From: domain."""
    sigs = [(d, res == "pass") for d, res in r["dkim"] if res != "none"]
    if not sigs:
        return "NO DKIM REPORTED"
    own = lambda d: tenant(d) in baseline or within(d, r["published"]) or within(d, r["from"]) or within(r["from"], d)
    foreign = [(d, ok) for d, ok in sigs if not own(d)]
    unknown = [ok for d, ok in foreign if tenant(d)]
    if unknown:
        return "UNKNOWN TENANT, VERIFIED" if any(unknown) else "UNKNOWN TENANT, NOT VERIFIED"
    if any(ok for _, ok in foreign) or len(foreign) == len(sigs):
        return "OTHER DOMAIN"
    return "known" if any(ok for _, ok in sigs) else "OWN NAME, NOT VERIFIED"


def iso_date(s):
    return date.fromisoformat(s).isoformat()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reports", type=pathlib.Path)
    ap.add_argument("--since", type=iso_date, default="2026-10-01", metavar="YYYY-MM-DD")
    ap.add_argument("--until", type=iso_date, default="2026-12-06", metavar="YYYY-MM-DD")
    a = ap.parse_args()
    if not a.reports.exists():
        ap.error(printable(f"no such file or folder: {a.reports}"))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    stats = Counter(); stats["since"], stats["until"] = a.since, a.until
    baseline, found, total, unchecked = defaultdict(set), [], 0, 0
    for r in records(a.reports, stats):
        total += 1
        microsoft = from_microsoft(r["ip"])
        if microsoft is None or not r["spf_eval"]:
            unchecked += 1
        elif not microsoft or r["spf_eval"] != "pass":
            continue
        elif r["last"] and r["last"] < a.since:
            baseline[r["from"]] |= {tenant(d) for d, res in r["dkim"] if res == "pass" and tenant(d)}
        elif r["dkim_eval"] != "pass":
            found.append(r)
    note(f"{stats['reports']} reports read, {stats['copies']} exact copies left out, {stats['skipped']} files skipped")
    if not stats["reports"]:
        sys.exit("No DMARC aggregate report was read, so there is no result.")
    if not stats["in period"]:
        note(f"None of the reports is known to cover a day between {a.since} and {a.until}, so this says nothing about that period.")
    missing = sum(not r["dkim_eval"] for r in found)
    note(f"{total} records read, {len(found)} to review: {len(found) - missing} passed DMARC on Microsoft SPF alone, "
         f"{missing} have no DKIM evaluation in the report")
    if unchecked:
        note(f"{unchecked} records couldn't be checked: no valid source_ip or no SPF evaluation in the report")
    for d in sorted({r["from"] for r in found if not baseline[r["from"]]}):
        note(f"No baseline for {d or '-'}: no verified tenant signature on its Microsoft 365 mail in reports that end before {a.since}, "
             "so its own tenant is listed as unknown.")
    print("label", "day", "after fix", "reporter", "count", "from", "envelope_to", "source_ip", "dkim evaluated", "dkim signatures", sep="\t")
    for r in sorted(found, key=lambda r: r["day"]):
        print(label(r, baseline[r["from"]]), r["day"], "yes" if r["day"] > a.until else "no", r["reporter"] or "-", r["count"], r["from"] or "-",
              r["to"] or "-", r["ip"], r["dkim_eval"] or "missing", ", ".join(f"{d}={res}" for d, res in r["dkim"]) or "-", sep="\t")


if __name__ == "__main__":
    try:
        main()
        sys.stdout.flush()
    except BrokenPipeError:         # the reader, such as head, has closed the pipe
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
