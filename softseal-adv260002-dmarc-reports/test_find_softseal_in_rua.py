#!/usr/bin/env python3
"""Synthetic reports for find_softseal_in_rua.py: python3 test_find_softseal_in_rua.py"""
import calendar, contextlib, datetime, gzip, io, os, pathlib, sys, tempfile, unittest, zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import find_softseal_in_rua as f

MS = "2a01:111:f403::1"          # any address in the Microsoft 365 ranges
# No tenant had these names on 2026-12-15
OWN, OTHER = "exampleowntenant.onmicrosoft.com", "exampleothertenant.onmicrosoft.com"


def rec(frm, dkim=(), spf=None, to="recipient.example", dkim_eval="fail", spf_eval="pass", ip=MS, count="1"):
    el = lambda tag, v: f"<{tag}>{v}</{tag}>" if v else ""
    sig = "".join(f"<dkim><domain>{d}</domain><result>{r}</result></dkim>" for d, r in dkim)
    return (f"<record><row><source_ip>{ip}</source_ip><count>{count}</count><policy_evaluated><disposition>none</disposition>{el('dkim', dkim_eval)}"
            f"{el('spf', spf_eval)}</policy_evaluated></row><identifiers>{el('envelope_to', to)}<header_from>{frm}</header_from></identifiers>"
            f"<auth_results>{sig}{f'<spf><domain>{spf}</domain><result>pass</result></spf>' if spf else ''}</auth_results></record>")


def report(day, *recs, domain="example.org", org="Test", rid="", hour=0, hours=24):
    t = calendar.timegm(datetime.date.fromisoformat(day).timetuple()) + hour * 3600
    return (f"<feedback><report_metadata><org_name>{org}</org_name><report_id>{rid}</report_id><date_range><begin>{t}</begin><end>{t + hours * 3600}</end></date_range></report_metadata>"
            f"<policy_published><domain>{domain}</domain><p>reject</p></policy_published>{''.join(recs)}</feedback>").encode()


def zipped(members):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in members.items(): z.writestr(n, data)
    return b.getvalue()


class Rua(unittest.TestCase):
    def run_files(self, files, *args):
        """files: {name: bytes}. Returns the notes, the rows and the exit code."""
        with tempfile.TemporaryDirectory() as d:
            for n, b in files.items():
                (pathlib.Path(d) / n).write_bytes(b)
            return self.run_path(d, *args)

    def run_path(self, path, *args):
        out, err, argv, code = io.StringIO(), io.StringIO(), sys.argv, 0
        sys.argv = ["x", str(path), *args]
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err): f.main()
        except SystemExit as e:
            code = e.code
        finally: sys.argv = argv
        lines = out.getvalue().split("\n")[:-1]
        return err.getvalue().splitlines(), [dict(zip(lines[0].split("\t"), l.split("\t"))) for l in lines[1:]], code

    def run_on(self, *reports):
        pack = [lambda r: (".xml", r), lambda r: (".xml.gz", gzip.compress(r)), lambda r: (".zip", zipped({"r.xml": r}))]
        files = {}
        for i, r in enumerate(reports):
            ext, data = pack[i % 3](r); files[f"{i}{ext}"] = data
        return self.run_files(files)[:2]

    base = report("2026-08-10", rec("example.org", [(OWN, "pass")], "example.org"))

    def one(self, *a, **k):
        _, rows = self.run_on(self.base, report("2026-11-10", rec(*a, **k)))
        self.assertEqual(len(rows), 1)
        return rows[0]

    def test_sibling_return_path_is_listed(self):       # relaxed alignment through the organizational domain
        self.assertEqual(self.one("news.example.org", [(OTHER, "pass")], "bounce.example.org")["label"], "UNKNOWN TENANT, VERIFIED")

    def test_no_spf_detail(self):                       # auth_results/spf is optional
        self.assertEqual(self.one("example.org", [(OTHER, "pass")])["label"], "UNKNOWN TENANT, VERIFIED")

    def test_own_failure_does_not_hide_a_new_tenant(self):
        r = self.one("example.org", [("example.org", "fail"), (OTHER, "pass")], "example.org")
        self.assertEqual((r["label"], r["dkim signatures"]), ("UNKNOWN TENANT, VERIFIED", f"example.org=fail, {OTHER}=pass"))

    def test_failed_tenant_signature(self):
        self.assertEqual(self.one("example.org", [(OTHER, "fail")], "example.org")["label"], "UNKNOWN TENANT, NOT VERIFIED")

    def test_known(self):
        self.assertEqual(self.one("example.org", [(OWN, "pass")], "example.org")["label"], "known")
        self.assertEqual(self.one("news.example.org", [("mail.example.org", "fail")], "example.org")["label"], "OWN NAME, NOT VERIFIED")
        self.assertEqual(self.one("example.org", [(OWN, "fail")])["label"], "OWN NAME, NOT VERIFIED")
        self.assertEqual(self.one("example.org", [("mail.example.org", "pass")])["label"], "known")     # strict alignment

    def test_other_domain(self):
        self.assertEqual(self.one("example.org", [("example.org", "fail"), ("esp.example", "pass")], "example.org")["label"], "OTHER DOMAIN")
        self.assertEqual(self.one("example.org", [("example.org", "fail"), ("esp.example", "fail")], "example.org")["label"], "OWN NAME, NOT VERIFIED")
        self.assertEqual(self.one("example.org", [("esp.example", "fail")])["label"], "OTHER DOMAIN")

    def test_none_means_not_signed(self):
        self.assertEqual(self.one("example.org", [("example.org", "none")])["label"], "NO DKIM REPORTED")
        self.assertEqual(self.one("example.org", [("example.org", "none"), (OTHER, "pass")])["label"], "UNKNOWN TENANT, VERIFIED")

    def test_no_dkim_and_envelope_to(self):
        r = self.one("example.org", (), "example.org", dkim_eval="", to="")
        self.assertEqual((r["label"], r["dkim evaluated"], r["envelope_to"]), ("NO DKIM REPORTED", "missing", "-"))
        self.assertEqual(self.one("example.org", (), "example.org")["envelope_to"], "recipient.example")

    def test_missing_evaluation_is_counted_apart(self):
        notes, _ = self.run_on(self.base, report("2026-11-10", rec("example.org", dkim_eval=""), rec("example.org"), rec("example.org")))
        self.assertIn("3 to review: 2 passed DMARC on Microsoft SPF alone, 1 have no DKIM evaluation", notes[1])

    def test_missing_baseline_is_named_per_domain(self):
        notes, rows = self.run_on(self.base, report("2026-11-10", rec("example.org", (), "example.org"), rec("second.example", [(OTHER, "pass")], "second.example")))
        self.assertEqual(len(rows), 2)
        self.assertEqual([n.split(":")[0] for n in notes if n.startswith("No baseline")], ["No baseline for second.example"])

    def test_not_listed(self):
        _, rows = self.run_on(self.base, report("2026-11-10", rec("example.org", (), "example.org", ip="192.0.2.1"),
                                               rec("example.org", (), "example.org", dkim_eval="pass"), rec("example.org", (), "example.org", spf_eval="fail")))
        self.assertEqual(rows, [])

    def test_after_fix(self):
        _, rows = self.run_on(self.base, report("2026-12-06", rec("example.org")), report("2026-12-08", rec("example.org")))
        self.assertEqual([r["after fix"] for r in rows], ["no", "yes"])

    def test_same_names_in_other_forms(self):           # trailing dots, upper case, IPv4-mapped address, hybrid routing domain
        self.assertEqual(self.one("Example.ORG.", [(OTHER.upper() + ".", "Pass")])["label"], "UNKNOWN TENANT, VERIFIED")
        self.assertEqual(self.one("example.org.", [(OWN, "pass")])["label"], "known")
        self.assertEqual(self.one("example.org", [(OWN.replace(".on", ".mail.on"), "pass")])["label"], "known")
        self.assertEqual(self.one("example.org", [(OTHER, "pass")], ip="::ffff:40.107.1.1")["label"], "UNKNOWN TENANT, VERIFIED")

    good = report("2026-11-10", rec("example.org", [(OTHER, "pass")]), rid="1")

    def test_bad_count_keeps_the_record(self):
        for c in ("3.0", "1,200", "", "-1"):
            self.assertEqual(self.one("example.org", count=c)["count"], "?")

    def test_archives_in_archives(self):
        for data in (zipped({"a.xml.gz": gzip.compress(self.good)}), zipped({"a.zip": zipped({"b.xml": self.good})}), zipped({"noextension": self.good}),
                     zipped({"bad.xml": b"<feedback>", "good.xml": self.good}), b"\n" + self.good, self.good.decode().encode("utf-16")):
            _, rows, code = self.run_files({"a": data})
            self.assertEqual((len(rows), code), (1, 0))

    def test_bad_member_and_bad_file_are_named(self):
        notes, rows, _ = self.run_files({"a.zip": zipped({"bad.xml": b"<feedback>", "good.xml": self.good}), "b.txt": b"hello", "c.xml": b"<other/>", ".DS_Store": b"x"})
        self.assertEqual(len(rows), 1)
        self.assertEqual([n.split(":")[0].split("/")[-1] for n in notes if n.startswith("skipped")], ["bad.xml", "b.txt", "c.xml"])
        self.assertIn("1 reports read, 0 exact copies left out, 3 files skipped", notes)

    def test_no_reports_is_not_a_clean_result(self):
        for files in ({}, {"a.txt": b"hello"}):
            _, rows, code = self.run_files(files)
            self.assertEqual(rows, []); self.assertIn("No DMARC aggregate report was read", code)
        self.assertEqual(self.run_path("/no/such/folder")[2], 2)

    def test_single_file_and_period(self):
        with tempfile.NamedTemporaryFile(suffix=".xml") as t:
            t.write(self.good); t.flush()
            notes, rows, _ = self.run_path(t.name)
            self.assertEqual(len(rows), 1); self.assertFalse([n for n in notes if n.startswith("None of the reports")])
            notes, rows, _ = self.run_path(t.name, "--since", "2026-12-01")
            self.assertEqual(rows, []); self.assertTrue([n for n in notes if n.startswith("None of the reports")])
            for bad in ("2026-9-1", "06/12/2026"):
                self.assertEqual(self.run_path(t.name, "--until", bad)[2], 2)

    def test_copies_are_left_out(self):
        notes, rows, _ = self.run_files({"a.xml": self.good, "a.xml.gz": gzip.compress(self.good), "b.xml": self.good.replace(b"<report_id>1<", b"<report_id>2<")})
        self.assertEqual(len(rows), 2); self.assertIn("2 reports read, 1 exact copies left out, 0 files skipped", notes)

    def test_report_text_cannot_forge_output(self):
        evil = report("2026-11-10", rec("a.example&#10;known", [("example.org=pass, x.example", "pass")], to="=1+1"), org="x&#9;y&#10;known&#13;&#155;&#8238;")
        _, rows, _ = self.run_files({"a.xml": evil})
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["reporter"], rows[0]["from"], rows[0]["envelope_to"], rows[0]["dkim signatures"]),
                         ("x?y?known???", "a.example?known", "?1?1", "example.org?pass??x.example=pass"))
        self.assertEqual(self.run_files({"a.xml": report("2026-11-10", rec("a.example"), org="=cmd()")})[1][0]["reporter"], "'=cmd()")

    def test_entities_and_size(self):
        dtd = '<?xml version="1.0"?><!DOCTYPE feedback [<!ENTITY a "aaaa">]>'
        bad = dtd + self.good.decode().replace("Test", "&a;")
        for data in (bad.encode(), bad.encode("utf-16"), gzip.compress(b" " * (f.MAX_BYTES + 1))):
            notes, _, code = self.run_files({"a": data})
            self.assertIn("No DMARC aggregate report was read", code); self.assertTrue(notes[0].startswith("skipped"))

    def test_unchecked_records_are_counted(self):
        notes, rows, _ = self.run_files({"a.xml": report("2026-11-10", rec("example.org", ip="n/a"), rec("example.org", spf_eval=""))})
        self.assertEqual(rows, []); self.assertIn("2 records couldn't be checked: no valid source_ip or no SPF evaluation in the report", notes)

    def test_report_across_since_is_not_baseline(self):
        november = report("2026-11-10", rec("example.org", [(OTHER, "pass")]))
        for k in (dict(day="2026-09-28", hours=7 * 24), dict(day="2026-09-30", hour=16)):       # a weekly report, a day in China
            _, rows = self.run_on(self.base, report(k.pop("day"), rec("example.org", [(OTHER, "pass")]), **k), november)
            self.assertEqual([r["label"] for r in rows], ["UNKNOWN TENANT, VERIFIED"] * 2)
        _, rows = self.run_on(self.base, report("2026-09-30", rec("example.org", [(OTHER, "pass")])), november)     # ends at midnight
        self.assertEqual([r["label"] for r in rows], ["known"])

    def test_report_without_a_valid_end_is_not_baseline(self):
        november = report("2026-11-10", rec("example.org", [(OTHER, "pass")]))
        whole = report("2026-09-30", rec("example.org", [(OTHER, "pass")]), hour=16)
        begin, end = (whole.split(b"<%s>" % t)[1].split(b"<")[0] for t in (b"begin", b"end"))
        for bad in (b"", b"<end/>", b"<end>x</end>", b"<end>1</end>", b"<end>" + begin + b"</end>", b"<end>" + b"9" * 30 + b"</end>"):
            notes, rows = self.run_on(self.base, whole.replace(b"<end>" + end + b"</end>", bad), november)
            self.assertEqual([(r["day"], r["label"]) for r in rows], [("2026-09-30", "UNKNOWN TENANT, VERIFIED"), ("2026-11-10", "UNKNOWN TENANT, VERIFIED")], bad)
            self.assertEqual(len([n for n in notes if n.startswith("no valid date_range/end in")]), 1, bad)
        notes, rows = self.run_on(self.base, november.replace(b"<end>", b"<end>x"))      # starts after --since: the end changes nothing
        self.assertEqual(len(rows), 1); self.assertFalse([n for n in notes if "date_range/end" in n])
        for r, covered in ((november, True), (whole, False)):       # on its own, it counts for the day it starts on
            notes, rows = self.run_on(r.replace(b"<end>", b"<end>x"))
            self.assertEqual(len(rows), 1); self.assertEqual(not [n for n in notes if n.startswith("None of the reports")], covered)

    def test_hidden_names_in_a_zip(self):
        members = (".a.xml", ".hidden/a.xml", "sub/.hidden/a.xml", "__MACOSX/._a.xml", "sub/b.xml", "./c.xml", "../d.xml")
        _, rows, _ = self.run_files({"a.zip": zipped({m: self.good.replace(b"Test", pathlib.PurePosixPath(m).name.encode()) for m in members})})
        self.assertEqual(sorted(r["reporter"] for r in rows), ["b.xml", "c.xml", "d.xml"])

    def test_dates(self):
        for begin in (b"0", b"", b"x", b"9" * 30):
            data = self.good.replace(self.good.split(b"<begin>")[1].split(b"<")[0], begin, 1)
            self.assertTrue(any("no valid date_range/begin" in n for n in self.run_files({"a.xml": data})[0]))
        data = self.good.replace(self.good.split(b"<end>")[1].split(b"<")[0], b"9" * 30)
        self.assertEqual(len(self.run_files({"a.xml": data})[1]), 1)

    def test_two_auth_results(self):
        data = self.good.replace(b"<auth_results>", b"<auth_results></auth_results><auth_results>")
        self.assertEqual(self.run_files({"a.xml": data})[1][0]["label"], "UNKNOWN TENANT, VERIFIED")

    def test_too_many_elements(self):
        limit, f.MAX_ELEMENTS = f.MAX_ELEMENTS, 1000
        try: notes, _, _ = self.run_files({"a.xml": b"<feedback>" + b"<a/>" * 1000 + b"</feedback>"})
        finally: f.MAX_ELEMENTS = limit
        self.assertIn("more than 1000 XML elements", notes[0])

    def test_folders(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as other:
            d = pathlib.Path(d)
            for n in ("sub", ".hidden", "closed"): (d / n).mkdir(); (d / n / "a.xml").write_bytes(self.good.replace(b"Test", n.encode()))
            (d / "link").symlink_to(other); (d / "broken").symlink_to("/no/such/file"); os.mkfifo(d / "pipe")
            for mode in (0o000, 0o400):         # root reads them anyway
                (d / "closed").chmod(mode)
                notes, rows, code = self.run_path(d)
                (d / "closed").chmod(0o700)
                self.assertEqual([r["reporter"] for r in rows if r["reporter"] != "closed"], ["sub"]); self.assertEqual(code, 0)
                names = {n.split(":")[0].split("/")[-1] for n in notes if n.startswith("skipped")}
                self.assertLessEqual({"link", "broken", "pipe"}, names)
                self.assertTrue(len(rows) == 2 or names & {"closed", "a.xml"})


if __name__ == "__main__":
    unittest.main()
