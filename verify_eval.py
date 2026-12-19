"""Kiem chung dau ra LLM (V) va tinh thuoc do so voi D.
Dung chung dau ra tho cua LLM cho D va V.

Dau vao:
  raw_outputs.jsonl : moi dong 1 cap (report_id, indicator_id), cac truong:
      report_id, indicator_id, context (chuoi text da dua vao prompt),
      raw_response (chuoi tra ve cua LLM)
  labels.csv : report_id,indicator_id,status,value,unit,page,note
      status in DISCLOSED | NOT_DISCLOSED | AMBIGUOUS | NOT_APPLICABLE
Chay:  python verify_eval.py raw_outputs.jsonl labels.csv out_dir

Dinh nghia (muc 7 va 9 cua ke hoach):
  D  : gia tri LLM dua ra, chua kiem chung (ke ca khi JSON thieu truong hay sai chi so).
  V  : giu gia tri do khi qua ca R1-R4. Khong thay doi cap LLM tra NOT_DISCLOSED.
  R1 : JSON doc duoc, du 6 truong, trang thai hop le, indicator_id dung.
  R2 : value_raw la so va unit_raw thuoc danh sach don vi cua chi so.
  R3 : evidence nam trong MOT trang cua ngu canh (bo khoang trang, dau cau, hoa/thuong;
       can it nhat 6 ky tu chu-so).
         - Mac dinh (R3_SLACK = -1): chi chap nhan doan lien mach, y het ban v1.
         - Tuy chon `--r3-slack N` (vi du 30): chap nhan them evidence ma moi token deu co trong
           trang va cung nam trong mot cua so ngan (N token du ra). Cho phep model bo cot/dong xen
           giua hoac doi thu tu dong cua bang. DOI LAY: tren bo test hien tai nhan lai ~22 gia tri
           dung nhung cung de lot 3 gia tri sai (R3 chat da chan chung "vo tinh" vi model xep lai
           chu), nen day la lua chon cua nguoi nghien cuu, khong dat lam mac dinh.
  R4 : so trong value_raw xuat hien trong evidence (hoac gia tri 0 duoc noi bang chu:
       zero / nil / none / "no work-related fatalities" / 無 ...).

Phien ban: 2.0 (xem VERIFIER_VERSION). Ban v1 dong bang nam o legacy/verify_eval_v1.py;
so lieu da bao cao truoc day dung ban v1. Ban 2.0 sua loi sau khi da xem bo test nen so lieu
cua no phai ghi la "tham do" (post hoc), khong thay the so lieu v1.
"""
import argparse, collections, csv, io, json, math, os, re, sys, unicodedata

VERIFIER_VERSION = "2.0"
RULES = ("R1", "R2", "R3", "R4")
STATUSES = {"DISCLOSED", "NOT_DISCLOSED"}
LABEL_STATUSES = STATUSES | {"AMBIGUOUS", "NOT_APPLICABLE"}
FIELDS = ["indicator_id", "disclosure_status", "value_raw", "unit_raw", "page", "evidence"]
REL_TOL = 5e-3  # sai lech tuong doi toi da 0,5%
R3_SLACK = -1   # so token du toi da trong cua so nho nhat chua het evidence; None hoac < 0 = chi doan lien mach (v1)

# ---------------- don vi: he so quy doi ve don vi chuan ----------------
_GHG = {"tco2e": 1, "tco2": 1, "tco2eq": 1, "tonneco2e": 1, "tonnesco2e": 1, "tonnesco2": 1,
        "tonnesco2eq": 1, "tonsco2e": 1, "tonneofco2e": 1, "tonnesofco2e": 1, "tonnesofco2": 1,
        "tonnesofco2eq": 1, "tonsofco2e": 1, "metrictonsco2e": 1, "metrictonsofco2e": 1,
        "metrictonnesofco2e": 1, "tonnes": 1, "tonne": 1,
        # v2: cac cach viet bi bao cao that su dung ("Ton of CO2 equivalent", "Ton of carbon dioxide", ...)
        "ton": 1, "tons": 1, "tonofco2e": 1, "tonofco2": 1, "tonofco2eq": 1, "tonco2e": 1,
        "tonsco2": 1, "tonsco2eq": 1, "tonsofco2": 1, "tonsofco2eq": 1, "tonneco2": 1, "tonneco2eq": 1,
        "tonneofco2": 1, "tonneofco2eq": 1, "metrictonco2e": 1, "metrictonsco2": 1, "metrictonsco2eq": 1,
        "metrictonnesco2e": 1, "metrictonnesofco2": 1,
        "kgco2e": 1e-3, "kgco2": 1e-3, "kgco2eq": 1e-3, "kgofco2e": 1e-3, "co2ekg": 1e-3,
        "ktco2e": 1e3, "ktco2eq": 1e3, "ktco2": 1e3, "ktonnesco2e": 1e3, "kilotonnesco2e": 1e3,
        "kilotonnesofco2e": 1e3, "kilotonnesco2": 1e3,
        "megatonnesco2e": 1e6, "megatonnesofco2e": 1e6}
# "Mt" (megatonne) va "MT"/"mt" (metric tonne) chi khac nhau o chu hoa/thuong nen khong the dua vao bang
# da ha chu thuong: xem unit_info(). Truoc v2 "mtco2e" bi hieu la megatonne (x1e6) cho ca "MT CO2e".
_MEGA_GHG = {"mtco2e", "mtco2eq", "mtco2", "mtofco2e"}
_ENERGY = {"mwh": 1, "kwh": 1e-3, "gwh": 1e3, "gj": 1 / 3.6, "tj": 1000 / 3.6, "mj": 1 / 3600,
           "megawatthours": 1, "kilowatthours": 1e-3, "gigajoules": 1 / 3.6}
_WATER = {"m3": 1, "cubicmetre": 1, "cubicmetres": 1, "cubicmeter": 1, "cubicmeters": 1, "cbm": 1,
          "tonne": 1, "tonnes": 1, "tons": 1, "t": 1, "kl": 1, "kilolitres": 1, "litre": 1e-3,
          "litres": 1e-3, "liters": 1e-3, "l": 1e-3, "megalitre": 1e3, "megalitres": 1e3,
          "megaliters": 1e3,
          # v2 ("ton" bi thieu o v1; 1 tan nuoc ~ 1 m3). "ml" da bo: ML (megalit) va mL (millilit)
          # khac nhau 9 bac, phai xu ly theo chu hoa/thuong trong unit_info().
          "ton": 1, "metricton": 1, "metrictons": 1, "metrictonne": 1, "metrictonnes": 1,
          "kilolitre": 1, "kiloliters": 1, "kiloliter": 1, "gigalitre": 1e6, "gigalitres": 1e6}
_S1 = {"": 1, "person": 1, "persons": 1, "people": 1, "employee": 1, "employees": 1, "staff": 1,
       "headcount": 1, "numberofemployees": 1, "numberofpeople": 1, "numberofpersons": 1, "number": 1, "numberofperson": 1}
_S3 = {"": 1, "person": 1, "persons": 1, "people": 1, "case": 1, "cases": 1, "incident": 1,
       "incidents": 1, "fatality": 1, "fatalities": 1, "death": 1, "deaths": 1, "number": 1,
       "no": 1, "employee": 1, "employees": 1,
       # v2: "Number of person" bi R2 loai nham o v1
       "numberofperson": 1, "numberofpersons": 1, "numberofpeople": 1, "numberofcase": 1,
       "numberofcases": 1, "numberoffatalities": 1, "numberofdeaths": 1, "numberofincidents": 1,
       "numberofemployees": 1}
UNITS = {"E1": ("tCO2e", _GHG), "E2": ("tCO2e", _GHG), "E5": ("MWh", _ENERGY),
         "E6": ("m3", _WATER), "S1": ("people", _S1), "S3": ("people", _S3)}
SCALE_WORDS = {"thousand": 1e3, "million": 1e6, "billion": 1e9}
_MULTIPLIERS = [
    (r"ten[\s-]*thousands?(?:\s+of)?|(?<![\d,.])10,?000(?!\d)", 1e4),
    (r"['’‘]\s*000s?|thousands?(?:\s+of)?|(?<![\d,.])1,?000(?!\d)|(?<![\d,.])000s?(?!\d)", 1e3),
    (r"millions?(?:\s+of)?", 1e6),
    (r"billions?(?:\s+of)?", 1e9),
    (r"萬|万", 1e4),  # v2: 萬立方米 = 10,000 m3
]
# v2: don vi tieng Trung (bao cao song ngu). v1 xoa het ky tu CJK nen "立方米" thanh chuoi rong va bi R2 loai.
_CJK_UNITS = [("二氧化碳當量", "co2e"), ("二氧化碳当量", "co2e"), ("二氧化碳", "co2"),
              ("立方公尺", "m3"), ("立方米", "m3"), ("公噸", "tonne"), ("吨", "tonne"), ("噸", "tonne"),
              ("千瓦時", "kwh"), ("千瓦时", "kwh"), ("兆瓦時", "mwh"), ("兆瓦时", "mwh"), ("吉焦", "gj"),
              ("公斤", "kg"), ("千克", "kg")]


def norm_unit(u):
    """'000 tonnes of CO2 equivalent' -> ('tonnesofco2e', 1000.0)."""
    u = unicodedata.normalize("NFKC", str(u or "")).lower().strip()
    for zh, en in _CJK_UNITS:
        u = u.replace(zh, " " + en + " ")
    multiplier = 1.0
    for pattern, factor in _MULTIPLIERS:
        u, n = re.subn(pattern, " ", u)
        if n:
            multiplier *= factor
    u = u.replace("carbon dioxide", "co2").replace("equivalents", "e").replace("equivalent", "e")
    return re.sub(r"[^0-9a-z]+", "", u), multiplier


def unit_info(unit, iid):
    """Tra ve (he_so, co_trong_danh_sach). Cuong do (/, per, %) khong bao gio hop le."""
    text = str(unit or "").lower()
    base, multiplier = norm_unit(unit)
    if "/" in text or "%" in text or re.search(r"\bper\b|intensity", text):
        return multiplier, False
    raw = unicodedata.normalize("NFKC", str(unit or ""))
    # v2: hai don vi chi khac nhau o chu hoa/thuong -> khong dung bang da ha chu thuong
    if iid in ("E1", "E2") and base in _MEGA_GHG:
        # "Mt" = megatonne; "MT"/"mt" = metric tonne (thuong gap hon) -> khong doan, coi la don vi la
        return (multiplier * 1e6, True) if re.search(r"(?<![A-Za-z])Mt(?![a-z])", raw) else (multiplier, False)
    if iid == "E6" and base == "ml":
        if re.search(r"(?<![A-Za-z])ML(?![A-Za-z])", raw):      # megalitre
            return multiplier * 1e3, True
        if re.search(r"(?<![A-Za-z])m[Ll](?![A-Za-z])", raw):   # millilitre ("ml", "mL")
            return multiplier * 1e-6, True
        return multiplier, False
    factor = UNITS[iid][1].get(base)
    return (multiplier, False) if factor is None else (factor * multiplier, True)


# ---------------- so ----------------
def split_number(s):
    """'1,234.5' -> (1234.5, 1) ; '12.3 thousand' -> (12.3, 1000). None neu khong phai mot so."""
    if s is None or isinstance(s, bool):
        return None
    t = str(s).strip().lower()
    m = re.fullmatch(r"([-+]?(?:\d{1,3}(?:[, ]\d{3})+|\d+)(?:\.\d+)?|[-+]?\.\d+)"
                     r"\s*(thousand|million|billion)?", t)
    if not m:
        return None
    return float(re.sub(r"[, ]", "", m.group(1))), SCALE_WORDS.get(m.group(2), 1)


def parse_number(s):
    p = split_number(s)
    return None if p is None else p[0] * p[1]


def numbers_in(text):
    """Cac so dung rieng trong trich dan; bo chu so trong CO2e, m3, FY2022, 'Scope 1'."""
    t = unicodedata.normalize("NFKC", text or "").lower()
    t = re.sub(r"\bscopes?\s*[123](?:\s*(?:and|&|\+)\s*[123])?\b", " ", t)
    found = [float(x.replace(",", "")) for x in
             re.findall(r"(?<![a-z\d.,])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?", t)]
    # v2: PDF doi khi in "592. 34" (co khoang trang sau dau cham thap phan). Dang gop chi la UNG VIEN them,
    # so goc van duoc giu nguyen nen khong lam mat so nao.
    for m in re.finditer(r"(?<![a-z\d.,])(\d{1,3}(?:,\d{3})+|\d+)\.\s+(\d{1,3})(?![\d,])", t):
        found.append(float(m.group(1).replace(",", "") + "." + m.group(2)))
    return found


_GLUED_NEXT = r"[1-9]\d{0,2},\d{3}(?!\d)"  # dau cua mot so khac co dau phay nghin


def glued_in(value_raw, text):
    """v2: '9,241.3' trong 'CO2e9,241.310,424.4' (o bang in lien nhau, khong co khoang trang).
    Chi chap nhan khi sau gia tri la dau cua mot so khac co dau phay nghin va gia tri co dau , hoac .
    (khong bao gio khop mot so nguyen tran, tranh '1' trong '1234,567')."""
    s = re.sub(r"\s+", "", str(value_raw or ""))
    if not re.fullmatch(r"[-+]?\d[\d,]*(?:\.\d+)?", s) or not re.search(r"[.,]", s):
        return False
    t = unicodedata.normalize("NFKC", text or "")
    return re.search(r"(?<![\d.,])" + re.escape(s) + r"(?=" + _GLUED_NEXT + ")", t) is not None


ZERO_WORDS = re.compile(
    r"\b(?:zero|nil|none)\b|\bnot\s+any\b|\bno\s+(?:work|fatal|death|case|incident|accident|employee|injur)"
    r"|\b(?:did|does|do|has|have|had)\s+not\s+(?:have|record|report|experience|occur|suffer)"
    r"|無|无|零|没有|沒有|未發生|未发生")
# Khong dung \bno\b tran: "No. of fatalities" (viet tat cua Number) se khop nham.


def norm_text(s):  # de so khop trich dan voi ngu canh (bo khoang trang, dau cham, hoa/thuong)
    return re.sub(r"[^0-9a-z]+", "", unicodedata.normalize("NFKC", s or "").lower())


def _tokens(s):
    return re.findall(r"[0-9a-z]+", unicodedata.normalize("NFKC", s or "").lower())


def _min_window(tokens, need):
    """Do dai cua doan token ngan nhat chua du moi token trong `need` (Counter); None neu khong co."""
    missing, have, best, left = sum(need.values()), collections.Counter(), None, 0
    for right, tok in enumerate(tokens):
        if tok in need:
            have[tok] += 1
            if have[tok] <= need[tok]:
                missing -= 1
        while missing == 0:
            size = right - left + 1
            best = size if best is None else min(best, size)
            lt = tokens[left]
            if lt in need:
                if have[lt] <= need[lt]:
                    missing += 1
                have[lt] -= 1
            left += 1
    return best


def r3_ok(evidence, segments, slack=None):
    """R3. slack=None -> dung R3_SLACK. slack < 0 -> chi doan lien mach (hanh vi v1)."""
    slack = R3_SLACK if slack is None else slack
    ev = norm_text(evidence)
    if len(ev) < 6:
        return False
    if any(ev in norm_text(s) for s in segments):
        return True
    if slack is None or slack < 0:
        return False
    toks = _tokens(evidence)
    need = collections.Counter(toks)
    for s in segments:
        w = _min_window(_tokens(s), need)
        if w is not None and w <= len(toks) + slack:
            return True
    return False


def r4_ok(value_raw, number, evidence):
    """R4. `number` = split_number(value_raw) = (so, he_so_chu: thousand/million/billion)."""
    n, scale = number
    found = numbers_in(evidence)
    if any(math.isclose(x, c, rel_tol=1e-9, abs_tol=1e-12) for x in {n, n * scale} for c in found):
        return True
    if glued_in(value_raw, evidence):
        return True
    return n * scale == 0 and ZERO_WORDS.search(unicodedata.normalize("NFKC", evidence or "").lower()) is not None


# ---------------- doc dau ra ----------------
def parse_response(raw):
    """Lay JSON dau tien trong phan hoi. Tra ve dict hoac None."""
    if not raw:
        return None
    m = re.search(r"\{.*\}", raw, flags=re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    return d if isinstance(d, dict) else None


def d_emits(parsed):
    """D dua ra gia tri khi co value_raw va khong noi NOT_DISCLOSED."""
    if parsed is None:
        return False
    if str(parsed.get("disclosure_status", "")).strip().upper() == "NOT_DISCLOSED":
        return False
    return str(parsed.get("value_raw")).strip().lower() not in ("none", "null", "")


def canonical_value(value_raw, unit_raw, iid):
    p = split_number(value_raw)
    if p is None:
        return None
    number, scale = p
    factor, _ = unit_info(unit_raw, iid)
    if scale != 1 and norm_unit(unit_raw)[1] == scale:  # "1.2 million" + "million kWh": chi nhan 1 lan
        scale = 1
    return number * scale * factor


def checks(rec, parsed, r3_slack=None):
    """Tra ve {R1..R4: True/False/None}. None = khong ap dung (D khong dua ra gia tri).
    r3_slack=None -> dung hang so R3_SLACK (mac dinh, chat nhu v1)."""
    iid = rec["indicator_id"]
    res = {"R1": (parsed is not None and all(k in parsed for k in FIELDS)
                  and parsed["disclosure_status"] in STATUSES and parsed["indicator_id"] == iid)}
    if not d_emits(parsed):
        res.update(R2=None, R3=None, R4=None)
        return res
    number = split_number(parsed.get("value_raw"))
    res["R2"] = number is not None and unit_info(parsed.get("unit_raw"), iid)[1]
    ev = str(parsed.get("evidence") or "")
    segments = re.split(r"(?m)^\[PAGE \d+\]$", rec.get("context", ""))  # khong ghep qua hai trang
    res["R3"] = r3_ok(ev, segments, r3_slack)
    res["R4"] = number is not None and r4_ok(parsed.get("value_raw"), number, ev)
    return res


# ---------------- nhan ----------------
def read_labels(path):
    with open(path, encoding="utf-8-sig", newline="") as f:  # utf-8-sig: bo BOM cua Excel
        content = f.read()
    header = content.split("\n", 1)[0]
    reader = csv.DictReader(io.StringIO(content),
                            delimiter=";" if header.count(";") > header.count(",") else ",")
    missing = {"report_id", "indicator_id", "status", "value", "unit"} - set(reader.fieldnames or [])
    if missing:
        sys.exit(f"{path}: thieu cot {sorted(missing)}. Kiem tra dong tieu de.")
    labels, errors = {}, []
    for no, row in enumerate(reader, start=2):
        if None in row:
            errors.append(f"dong {no}: thua cot (dau phay trong value hoac note?)")
            continue
        row = {k: (v or "").strip() for k, v in row.items()}
        if not any(row.values()):
            continue
        rid, iid, status = row["report_id"], row["indicator_id"].upper(), row["status"].upper()
        where = f"dong {no} ({rid} {iid})"
        row.update(indicator_id=iid, status=status)
        if iid not in UNITS:
            errors.append(f"{where}: indicator_id khong hop le")
            continue
        if status not in LABEL_STATUSES:
            errors.append(f"{where}: status '{status}' khong hop le")
        if (rid, iid) in labels:
            errors.append(f"{where}: bi trung")
        if status == "DISCLOSED":
            if parse_number(row["value"]) is None:
                errors.append(f"{where}: value '{row['value']}' khong phai so")
            if not unit_info(row["unit"], iid)[1]:
                errors.append(f"{where}: don vi '{row['unit']}' khong co trong danh sach cua {iid}")
        labels[(rid, iid)] = row
    if errors:
        sys.exit("Loi trong " + path + ":\n  " + "\n  ".join(errors))
    return labels


def read_raw(path):
    records, seen = [], set()
    with open(path, encoding="utf-8") as f:
        for no, line in enumerate(f, start=1):
            if not line.strip():
                continue
            rec = json.loads(line)
            key = (rec["report_id"], rec["indicator_id"])
            if rec.get("dry"):
                sys.exit(f"{path} chua ket qua --dry, khong duoc danh gia.")
            if key in seen:
                sys.exit(f"{path}: dong {no} trung cap {key}.")
            seen.add(key)
            records.append(rec)
    if not records:
        sys.exit(f"{path} rong.")
    if len({(r.get("model"), r.get("model_digest")) for r in records}) > 1:
        sys.exit(f"{path} tron nhieu mo hinh.")
    return records


# ---------------- danh gia ----------------
def evaluate(records, labels, r3_slack=None):
    """Moi cap mot dong: nhan, dau ra cua D, ket qua tung luat, D dung/sai."""
    rows = []
    for rec in records:
        rid, iid = rec["report_id"], rec["indicator_id"]
        lab = labels.get((rid, iid))
        parsed = parse_response(rec.get("raw_response"))
        p = parsed or {}
        emits = d_emits(parsed)
        excluded = "NO_LABEL" if lab is None else ("" if lab["status"] in STATUSES else lab["status"])
        correct = False
        if emits and not excluded and lab["status"] == "DISCLOSED":
            value = canonical_value(p.get("value_raw"), p.get("unit_raw"), iid)
            gold = canonical_value(lab["value"], lab["unit"], iid)
            correct = value is not None and math.isclose(value, gold, rel_tol=REL_TOL, abs_tol=1e-9)
        rows.append({
            "report_id": rid, "indicator_id": iid, "excluded": excluded,
            "label": lab["status"] if lab else "", "label_value": lab["value"] if lab else "",
            "label_unit": lab["unit"] if lab else "",
            "parse_ok": parsed is not None, "d_status": p.get("disclosure_status", ""),
            "d_value": "" if p.get("value_raw") is None else p.get("value_raw"),
            "d_unit": p.get("unit_raw") or "",
            "d_unit_known": emits and unit_info(p.get("unit_raw"), iid)[1],
            "evidence": p.get("evidence") or "", "d_page": p.get("page") or "",
            "retrieved_pages": " ".join(map(str, rec.get("retrieved_pages", []))),
            "d_emits": emits, "d_correct": correct,
            "d_missed": bool(not excluded and lab["status"] == "DISCLOSED" and not emits),
            "checks": checks(rec, parsed, r3_slack),
        })
    return rows


def passes(row, rules):
    return row["d_emits"] and all(row["checks"][r] is not False for r in rules)


def metrics(rows, rules=RULES):
    use = [r for r in rows if not r["excluded"]]
    a = b = c = d = 0
    for r in use:
        if not r["d_emits"]:
            continue
        keep = passes(r, rules)
        if r["d_correct"]:
            a, b = a + keep, b + (not keep)
        else:
            c, d = c + keep, d + (not keep)
    n, emitted = len(use), a + b + c + d
    div = lambda x, y: x / y if y else None
    return {
        "N": n, "a": a, "b": b, "c": c, "d": d,
        "D": {"emitted": emitted, "correct": a + b},
        "V": {"emitted": a + c, "correct": a},
        "Acc_out_D": div(a + b, emitted), "Acc_out_V": div(a, a + c),
        "Coverage_D": div(emitted, n), "Coverage_V": div(a + c, n),
        "EBR": div(d, c + d), "FRR": div(b, a + b),
    }


def summarize(rows, labels, records, r3_slack=None):
    r3_slack = R3_SLACK if r3_slack is None else r3_slack
    summary = {"V_full": metrics(rows)}
    for r in RULES:  # chi dung 1 luat
        summary["only_" + r] = metrics(rows, (r,))
    for r in RULES:  # bo 1 luat
        summary["without_" + r] = metrics(rows, tuple(x for x in RULES if x != r))
    have = {(r["report_id"], r["indicator_id"]) for r in records}
    missing = sorted(k for k in labels if k not in have)
    count = lambda name: sum(1 for r in rows if r["excluded"] == name)
    summary["excluded"] = {
        "AMBIGUOUS": count("AMBIGUOUS"), "NOT_APPLICABLE": count("NOT_APPLICABLE"),
        "NO_LABEL": count("NO_LABEL"), "label_without_output": [f"{a} {b}" for a, b in missing],
    }
    summary["label_counts"] = {s: sum(1 for r in rows if r["label"] == s) for s in sorted(LABEL_STATUSES)}
    summary["D_unparseable"] = sum(1 for r in rows if not r["parse_ok"])
    summary["D_missed"] = sum(1 for r in rows if r["d_missed"])
    summary["model"] = records[0].get("model")
    summary["model_digest"] = records[0].get("model_digest")
    summary["verifier"] = {"version": VERIFIER_VERSION, "r3_slack": r3_slack}
    return summary


def write_per_pair(path, rows):
    out = []
    for r in rows:
        row = {k: v for k, v in r.items() if k != "checks"}
        for k in ("parse_ok", "d_unit_known", "d_emits", "d_correct", "d_missed"):
            row[k] = int(row[k])
        for k in RULES:
            row[k] = {True: "PASS", False: "FAIL", None: ""}[r["checks"][k]]
        keep = passes(r, RULES)
        row["V_emits"] = int(keep)
        row["failed_rules"] = "|".join(k for k in RULES if r["checks"][k] is False)
        row["cell"] = ""
        if r["d_emits"] and not r["excluded"]:
            row["cell"] = ("a" if keep else "b") if r["d_correct"] else ("c" if keep else "d")
        out.append(row)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


def main(raw_path, label_path, out_dir, r3_slack=None):
    r3_slack = R3_SLACK if r3_slack is None else r3_slack  # khong con sua bien toan cuc: tham so di thang xuong cac ham
    records, labels = read_raw(raw_path), read_labels(label_path)
    rows = evaluate(records, labels, r3_slack)
    summary = summarize(rows, labels, records, r3_slack)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    write_per_pair(os.path.join(out_dir, "per_pair.csv"), rows)

    v, ex = summary["V_full"], summary["excluded"]
    print(f"Verifier v{VERIFIER_VERSION}, R3_SLACK={r3_slack}")
    print(f"N={v['N']}  loai: AMBIGUOUS={ex['AMBIGUOUS']}, NOT_APPLICABLE={ex['NOT_APPLICABLE']}, "
          f"khong co nhan={ex['NO_LABEL']}")
    print(f"a={v['a']} b={v['b']} c={v['c']} d={v['d']}  (a+b+c+d = so gia tri D dua ra)")
    for name, num, den in (("Acc_out_D", v["a"] + v["b"], v["D"]["emitted"]),
                           ("Acc_out_V", v["a"], v["V"]["emitted"]),
                           ("Coverage_D", v["D"]["emitted"], v["N"]), ("Coverage_V", v["V"]["emitted"], v["N"]),
                           ("EBR", v["d"], v["c"] + v["d"]), ("FRR", v["b"], v["a"] + v["b"])):
        print(f"  {name:11s} {num}/{den} = " + (f"{num / den:.3f}" if den else "khong xac dinh"))
    if ex["NO_LABEL"] or ex["label_without_output"]:
        print("CANH BAO: nhan va dau ra khong khop het; xem 'excluded' trong summary.json.")
    print("Da ghi", os.path.join(out_dir, "summary.json"), "va per_pair.csv")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Cham D va V. Ban v1 dong bang: legacy/verify_eval_v1.py")
    ap.add_argument("raw_outputs")
    ap.add_argument("labels")
    ap.add_argument("out_dir")
    ap.add_argument("--r3-slack", type=int, default=R3_SLACK,
                    help="R3 cua so: so token du toi da (vi du 30). Mac dinh %(default)s = chi doan lien mach nhu v1")
    a = ap.parse_args()
    main(a.raw_outputs, a.labels, a.out_dir, a.r3_slack)
