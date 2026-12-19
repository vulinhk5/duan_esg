"""Kiem thu toan bo pipeline tren du lieu GIA (khong can GPU, khong can Ollama that).

  python test_project.py

Tao PDF gia, mot may chu Ollama gia, chay pages -> run -> verify_eval -> make_report
va so so dem voi ket qua tinh tay. Khong dung den du lieu cua du an.
"""
import contextlib, csv, io, json, os, re, shutil, sys, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import run_extract as R
import verify_eval as V

PAGES = {
    "r1": [["Company Alpha environmental data 2022", "Scope 1 emissions tCO2e 12,345.6",
            "Scope 2 emissions tCO2e 2,000", "Total energy consumption GJ 3,600"],
           ["Company Alpha water and people", "Total water consumption thousand m3 1.5",
            "Total number of employees 5,000"],
           ["Company Alpha safety", "Work-related fatalities 0"]],
    "r2": [["Company Beta environmental data 2022 2021", "Scope 1 emissions tCO2e 800 700"],
           ["Company Beta people", "Total number of employees 100"],
           ["Company Beta safety", "Work-related fatalities 0"]],
}


def ans(value, unit, evidence, status="DISCLOSED", iid=None):
    return {"indicator_id": iid, "disclosure_status": status, "value_raw": value,
            "unit_raw": unit, "page": 1, "evidence": evidence}


ANSWERS = {  # (bao cao, chi so) -> dau ra gia cua LLM
    ("r1", "E1"): ans("12,345.6", "tCO2e", "Scope 1 emissions tCO2e 12,345.6"),      # a
    ("r1", "E2"): ans("1000", "tCO2e", "Scope 2 emissions"),                          # d (R4)
    ("r1", "E5"): ans("3,600", "GJ", "Total energy consumption GJ 3,600"),            # a
    ("r1", "E6"): ans("1.5", "thousand m3", "Total water consumption thousand m3 1.5"),  # a
    ("r1", "S1"): ans("5,000", "employees", "The Group employed 5,000 people"),       # b (R3)
    ("r1", "S3"): ans("0", "persons", "Work-related fatalities 0"),                   # a
    ("r2", "E1"): ans("700", "tCO2e", "Scope 1 emissions tCO2e 800 700"),             # c (nham nam)
    ("r2", "E2"): ans(None, None, None, "NOT_DISCLOSED"),                             # khong dua gia tri
    ("r2", "E5"): ans("900", "MWh", "Energy use was 900 MWh"),                        # d (R3)
    ("r2", "E6"): ans(None, None, None, "NOT_DISCLOSED"),                             # bo sot
    ("r2", "S1"): ans("100", "persons", "Total number of employees 100", iid="S3"),   # b (R1)
    ("r2", "S3"): ans("0", "persons", "Work-related fatalities 0"),                   # AMBIGUOUS
}
LABELS = [("r1", "E1", "DISCLOSED", "12345.6", "tCO2e"), ("r1", "E2", "DISCLOSED", "2000", "tCO2e"),
          ("r1", "E5", "DISCLOSED", "1000", "MWh"), ("r1", "E6", "DISCLOSED", "1500", "m3"),
          ("r1", "S1", "DISCLOSED", "5000", "persons"), ("r1", "S3", "DISCLOSED", "0", "persons"),
          ("r2", "E1", "DISCLOSED", "800", "tCO2e"), ("r2", "E2", "NOT_DISCLOSED", "", ""),
          ("r2", "E5", "NOT_DISCLOSED", "", ""), ("r2", "E6", "DISCLOSED", "300", "m3"),
          ("r2", "S1", "DISCLOSED", "100", "persons"), ("r2", "S3", "AMBIGUOUS", "", "")]


class FakeOllama(BaseHTTPRequestHandler):
    calls = 0

    def log_message(self, *args):
        pass

    def reply(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply({"models": [{"name": "fake:latest", "digest": "abc123"}]})

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        prompt = req["messages"][0]["content"]
        iid = re.search(r"\(id (\w\d)\)", prompt).group(1)
        rid = "r1" if "Company Alpha" in prompt else "r2"
        answer = dict(ANSWERS[rid, iid])
        answer["indicator_id"] = answer["indicator_id"] or iid
        FakeOllama.calls += 1
        self.reply({"message": {"content": json.dumps(answer)}, "prompt_eval_count": 100})


def quiet(func, *args):
    with contextlib.redirect_stdout(io.StringIO()):
        return func(*args)


class Args:
    def __init__(self, out, dry=False):
        self.model, self.ids, self.out, self.dry = "fake", ["r1", "r2"], out, dry


class Rules(unittest.TestCase):
    def check(self, iid, value, unit, evidence, gold, gold_unit, **extra):
        answer = ans(value, unit, evidence, iid=iid)
        answer.update(extra)
        rec = {"report_id": "r", "indicator_id": iid, "context": "[PAGE 1]\n" + evidence,
               "raw_response": json.dumps(answer)}
        lab = {("r", iid): {"status": "DISCLOSED", "value": gold, "unit": gold_unit}}
        row = V.evaluate([rec], lab)[0]
        return row["d_emits"], row["d_correct"], V.passes(row, V.RULES)

    def test_wrong_indicator_still_counts_against_d(self):
        self.assertEqual(self.check("E1", "500", "tCO2e", "Scope 2 500", "100", "tCO2e", indicator_id="E2"),
                         (True, False, False))

    def test_non_number_still_counts_against_d(self):
        self.assertEqual(self.check("E1", "about 500", "tCO2e", "about 500", "100", "tCO2e"),
                         (True, False, False))

    def test_digit_from_scope_1_is_not_support_for_1000(self):
        self.assertFalse(self.check("E1", "1000", "tCO2e", "Scope 1 emissions", "100", "tCO2e")[2])

    def test_two_columns_are_not_one_number(self):
        self.assertIsNone(V.parse_number("1,234 1,100"))

    def test_water_in_tonnes(self):
        self.assertEqual(self.check("E6", "800", "tonnes", "Water consumption 800", "800", "tonnes"),
                         (True, True, True))

    def test_multiplier_in_label_unit(self):
        self.assertEqual(self.check("E1", "12300", "tCO2e", "Scope 1 12300", "12.3",
                                    "thousand tonnes CO2e"), (True, True, True))

    def test_units(self):
        for unit, iid, factor in (("'000 kWh", "E5", 1), ("MWh'000", "E5", 1000), ("million kWh", "E5", 1000),
                                  ("m³", "E6", 1), ("'000 m3", "E6", 1000), ("tCO₂e", "E1", 1),
                                  ("10,000 tonnes", "E6", 10000), ("tonnes of CO2 equivalent", "E2", 1)):
            got, known = V.unit_info(unit, iid)
            self.assertTrue(known, unit)
            self.assertAlmostEqual(got, factor, msg=unit)
        self.assertFalse(V.unit_info("tCO2e/employee", "E1")[1])
        self.assertFalse(V.unit_info("MWh per m2", "E5")[1])

    def test_excel_labels_with_bom_and_semicolon(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "l.csv")
            with open(path, "w", encoding="utf-8-sig") as f:
                f.write("report_id;indicator_id;status;value;unit;page;note\nrep03;e1;disclosed;5;tCO2e;1;a, b\n")
            self.assertEqual(list(V.read_labels(path)), [("rep03", "E1")])

    def test_bad_label_stops(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "l.csv")
            with open(path, "w", encoding="utf-8") as f:
                f.write("report_id,indicator_id,status,value,unit,page,note\nr,E1,DISCLOSED,12,345,tCO2e,1,\n")
            self.assertRaises(SystemExit, V.read_labels, path)


class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import pymupdf
        cls.old_cwd, cls.old_url = os.getcwd(), R.OLLAMA
        cls.tmp = tempfile.mkdtemp()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        R.OLLAMA = f"http://127.0.0.1:{cls.server.server_port}"
        os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"
        os.chdir(cls.tmp)
        os.mkdir("reports")
        for rid, pages in PAGES.items():
            doc = pymupdf.open()
            for lines in pages:
                page = doc.new_page()
                for i, line in enumerate(lines):
                    page.insert_text((50, 60 + 20 * i), line)
            doc.save(f"reports/{rid}.pdf")
        quiet(R.cmd_pages, ["reports/r1.pdf", "reports/r2.pdf"])
        quiet(R.cmd_run, Args("raw.jsonl"))
        with open("labels.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow("report_id,indicator_id,status,value,unit,page,note".split(","))
            w.writerows([*row, 1, ""] for row in LABELS)
        quiet(V.main, "raw.jsonl", "labels.csv", "result")
        with open("result/summary.json", encoding="utf-8") as f:
            cls.summary = json.load(f)

    @classmethod
    def tearDownClass(cls):
        os.chdir(cls.old_cwd)
        R.OLLAMA = cls.old_url
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_counts_match_hand_calculation(self):
        v = self.summary["V_full"]
        self.assertEqual((v["a"], v["b"], v["c"], v["d"], v["N"]), (4, 2, 1, 2, 11))
        self.assertEqual((v["D"]["emitted"], v["V"]["emitted"]), (9, 5))
        for key, num, den in (("Acc_out_D", 6, 9), ("Acc_out_V", 4, 5), ("Coverage_D", 9, 11),
                              ("Coverage_V", 5, 11), ("EBR", 2, 3), ("FRR", 2, 6)):
            self.assertAlmostEqual(v[key], num / den, msg=key)
        self.assertEqual(self.summary["D_missed"], 1)
        self.assertEqual(self.summary["excluded"]["AMBIGUOUS"], 1)

    def test_single_rules(self):
        got = {k: (self.summary[k]["b"], self.summary[k]["d"]) for k in
               ("only_R1", "only_R2", "only_R3", "only_R4")}
        self.assertEqual(got, {"only_R1": (1, 0), "only_R2": (0, 0), "only_R3": (1, 1), "only_R4": (0, 1)})

    def test_resume_after_truncated_line(self):
        with open("raw.jsonl", encoding="utf-8") as f:
            lines = f.read().splitlines()
        with open("part.jsonl", "w", encoding="utf-8") as f:
            f.write("\n".join(lines[:5]) + "\n" + lines[5][:40])
        before = FakeOllama.calls
        quiet(R.cmd_run, Args("part.jsonl"))
        self.assertEqual(FakeOllama.calls - before, 7)
        self.assertEqual(len(V.read_raw("part.jsonl")), 12)

    def test_dry_run_cannot_be_mixed_with_real_run(self):
        quiet(R.cmd_run, Args("dry.jsonl", dry=True))
        self.assertRaises(SystemExit, quiet, R.cmd_run, Args("dry.jsonl"))
        self.assertRaises(SystemExit, V.read_raw, "dry.jsonl")

    def test_report_keeps_manual_error_types(self):
        import make_report as M
        argv, sys.argv = sys.argv, ["make_report.py", "result"]
        try:
            quiet(M.main)
            path = "result/error_types.csv"
            rows = M.read_csv(path)
            self.assertEqual(sorted(r["group"] for r in rows),
                             ["D_sai_bi_chan"] * 2 + ["D_sai_lot_qua", "bo_sot"] + ["loai_nham"] * 2)
            for r in rows:
                if r["group"] == "D_sai_lot_qua":
                    r["error_type"] = "nham_nam_cot"
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=M.FIELDS)
                w.writeheader()
                w.writerows(rows)
            quiet(M.main)
            with open("result/tables.md", encoding="utf-8") as f:
                self.assertIn("| nham_nam_cot | 0 | 1 | 1 |", f.read())
            for name in ("hinh1.png", "hinh1b_cot.png"):
                self.assertGreater(os.path.getsize("result/" + name), 5000)
            if os.environ.get("KEEP_DEMO"):  # giu lai bang va hinh demo de xem
                shutil.copytree("result", os.environ["KEEP_DEMO"], dirs_exist_ok=True)
        finally:
            sys.argv = argv


if __name__ == "__main__":
    unittest.main(verbosity=2)
