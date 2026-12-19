"""Buoc 1: PDF -> text theo trang.   python run_extract.py pages reports/rep01.pdf
   Buoc 2: BM25 theo trang + goi LLM.  python run_extract.py run --model qwen2.5:7b-instruct \
              --ids rep01 rep02 --out raw_outputs.jsonl
Yeu cau: pip install pymupdf rank_bm25 requests ; Ollama dang chay (ollama serve).

Ban va (chong treo): timeout ngan, gioi han num_predict, khong retry khi timeout,
chay lai cac o bi loi, dung som neu loi lien tiep."""
import argparse, datetime, json, os, re, sys, time

# ---- Cau hinh thuc nghiem (khoa sau pilot; muc 4, 5 cua ke hoach) ----
INDICATORS = {  # id: (ten, tu khoa tim kiem)
    "E1": ("Scope 1 greenhouse gas emissions (direct)", "scope 1 direct greenhouse gas emissions tCO2e"),
    "E2": ("Scope 2 greenhouse gas emissions (energy indirect)", "scope 2 indirect greenhouse gas emissions energy tCO2e"),
    "E5": ("Total energy consumption", "total energy consumption MWh kWh GJ"),
    "E6": ("Total water consumption", "total water consumption m3 cubic metres"),
    "S1": ("Total number of employees", "total number of employees workforce headcount"),
    "S3": ("Number of work-related fatalities", "work-related fatalities deaths number of work-related fatalities"),
}
TOP_PAGES, MAX_CHARS = 3, 6000
OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": 8192}   # giu nguyen de resume duoc file cu
GEN_LIMIT = {"num_predict": 400}   # chan sinh vo han; dap an JSON chi ~100 token (khong dua vao OPTIONS)
TIMEOUT = (10, 180)                # connect 10s, cho phan hoi toi da 3 phut
MAX_CONSEC_FAILS = 3
OLLAMA = "http://localhost:11434"
PROMPT = """You extract one ESG indicator from report pages.
Indicator: {name} (id {iid}).
Rules:
- Use ONLY the text under REPORT PAGES. Do not use outside knowledge and do not calculate.
- Take the value for the main reporting year (2022 or FY2022/23) for the whole company or group.
- Take the TOTAL value, not a breakdown by gender, age, region or site. Do not use targets or intensity ratios.
- A value of 0 is a valid value. If the indicator is not stated, answer NOT_DISCLOSED.
- "evidence" must be copied word for word from the pages and must contain the number.
Answer with JSON only:
{{"indicator_id": "{iid}", "disclosure_status": "DISCLOSED" or "NOT_DISCLOSED", "value_raw": "<number as written or null>", "unit_raw": "<unit as written or null>", "page": <page number or null>, "evidence": "<verbatim text or null>"}}

REPORT PAGES:
{context}
"""


def tok(s):
    return re.findall(r"[a-z0-9]+", s.lower())


def estimate_tokens(text):
    """Uoc luong tho, thien ve cao: moi chu so, moi dau cau la 1 token, moi tu 1.3 token."""
    return int(len(re.findall(r"\d", text)) + 1.3 * len(re.findall(r"[A-Za-z]+", text))
               + len(re.findall(r"[^\w\s]", text)))


def cmd_pages(pdfs):
    import pymupdf
    os.makedirs("pages", exist_ok=True)
    for p in pdfs:
        rid = os.path.splitext(os.path.basename(p))[0]
        with pymupdf.open(p) as doc:
            pages = [pg.get_text("text") for pg in doc]
        with open(f"pages/{rid}.json", "w", encoding="utf-8") as f:
            json.dump(pages, f, ensure_ascii=False)
        empty = sum(1 for t in pages if len(t.strip()) < 50)
        print(rid, len(pages), "trang;", empty, "trang gan nhu khong co chu (kiem tra lop van ban)")
        if empty > len(pages) / 3:
            print(f"  CANH BAO: {rid} co ve la anh chup, can doi bao cao khac.")


def build_index(pages):
    """Chi so BM25 cua mot bao cao; dung chung cho 6 chi so (truoc day dung lai 6 lan moi bao cao).
    Tra ve None neu khong trang nao co chu: BM25Okapi chia cho do dai trung binh nen se bi ZeroDivisionError."""
    from rank_bm25 import BM25Okapi
    docs = [tok(t) for t in pages]
    return BM25Okapi(docs) if any(docs) else None


def retrieve(pages, iid, bm=None):
    """3 trang diem cao nhat theo thu tu trang. Ket qua khong doi so voi ban cu (cung BM25, cung cach xep)."""
    bm = build_index(pages) if bm is None else bm
    if bm is None:  # PDF anh chup, khong co lop van ban: lay vai trang dau de ghi nhan, cmd_pages da canh bao
        return list(range(min(TOP_PAGES, len(pages))))
    q = tok(INDICATORS[iid][0] + " " + INDICATORS[iid][1])
    sc = bm.get_scores(q)
    top = sorted(range(len(pages)), key=lambda i: -sc[i])[:TOP_PAGES]
    return sorted(top)  # thu tu trang trong tai lieu


def build_context(pages, idx):
    return "\n\n".join(f"[PAGE {i + 1}]\n{pages[i][:MAX_CHARS]}" for i in idx)


def chars_cut(pages, idx):
    """So ky tu bi MAX_CHARS cat bo. Ban dau viec cat nay im lang: tren bo test, 23/168 prompt co trang bi cat
    va 2 gia tri dung nam o phan bi cat (01681 E6, 3933 E5)."""
    return sum(max(0, len(pages[i]) - MAX_CHARS) for i in idx)


def model_digest(model):
    """Ma bam cua mo hinh (ke hoach muc 4 yeu cau ghi lai)."""
    import requests
    try:
        r = requests.get(OLLAMA + "/api/tags", timeout=30)
        r.raise_for_status()
    except requests.RequestException as e:
        sys.exit(f"Khong ket noi duoc Ollama tai {OLLAMA}: {e}\nHay chay 'ollama serve' truoc.")
    names = {model, model + ":latest"}
    for m in r.json().get("models", []):
        if m.get("name") in names:
            return m.get("digest", "")
    sys.exit(f"Chua co mo hinh '{model}'. Chay 'ollama pull {model}' hoac xem 'ollama list'.")


def call_ollama(model, prompt):
    """Khong bao gio treo qua TIMEOUT va khong thoat chuong trinh: loi duoc tra ve trong truong 'error'.
    Timeout khong retry vi seed/temperature co dinh -> chay lai cung prompt se treo y het."""
    import requests
    err = None
    for attempt in (1, 2):
        try:
            r = requests.post(OLLAMA + "/api/chat", timeout=TIMEOUT, json={
                "model": model, "stream": False, "format": "json",
                "messages": [{"role": "user", "content": prompt}],
                "options": {**OPTIONS, **GEN_LIMIT}})
            if r.status_code != 200:
                print(f"  HTTP {r.status_code}: {r.text[:300]}", flush=True)
            if r.status_code == 500 and "token repeat limit" in r.text:
                print("  Mo hinh lap token -> ghi dau ra rong", flush=True)
                return {"message": {"content": ""}, "error": r.text}
            r.raise_for_status()
            d = r.json()
            if d.get("done_reason") == "length":
                d["error"] = "truncated at num_predict"
            return d
        except requests.Timeout as e:
            err = f"timeout: {e}"
            break
        except requests.RequestException as e:
            err = str(e)
            time.sleep(5 * attempt)
    print("  LOI:", err, flush=True)
    return {"message": {"content": ""}, "error": err}


def load_done(path):
    """Doc ket qua da co. Dong cuoi bi cat (Colab ngat giua chung) duoc bo va chay lai."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        lines = [l for l in f.read().split("\n") if l.strip()]
    records = []
    for n, line in enumerate(lines):
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            if n != len(lines) - 1:
                sys.exit(f"{path}: dong {n + 1} bi hong.")
            print(f"Bo dong cuoi bi cat trong {path}, se chay lai cap do.")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write("".join(l + "\n" for l in lines[:n]))
            return records
    with open(path, "rb+") as f:  # dong cuoi du JSON nhung thieu xuong dong
        if f.seek(0, os.SEEK_END) and (f.seek(-1, os.SEEK_END), f.read(1))[1] != b"\n":
            f.write(b"\n")
    return records


def check_resume(records, a):
    """Khong cho tron ket qua thu, mo hinh khac hay prompt khac trong cung mot file."""
    for d in records:
        if bool(d.get("dry")) != a.dry or (not a.dry and d.get("raw_response") == "{}" and "dry" not in d):
            sys.exit(f"{a.out} tron ket qua --dry voi ket qua that. Dung ten --out khac.")
        iid = d["indicator_id"]
        same_prompt = d.get("prompt") == PROMPT.format(name=INDICATORS[iid][0], iid=iid, context=d["context"])
        if d["model"] != a.model or not same_prompt or d.get("options", OPTIONS) != OPTIONS:
            sys.exit(f"{a.out} duoc tao voi mo hinh/prompt/cau hinh khac. Ghi vao tuning_log.md, "
                     "dung --out moi va chay lai toan bo.")


def cmd_run(a):
    all_pages = {}
    for rid in a.ids:  # kiem tra du file truoc khi goi LLM
        path = f"pages/{rid}.json"
        if not os.path.exists(path):
            sys.exit(f"Khong thay {path}. Chay lenh 'pages' truoc.")
        with open(path, encoding="utf-8") as f:
            all_pages[rid] = json.load(f)
    records = load_done(a.out)
    check_resume(records, a)
    # chi tinh la xong khi khong co loi; cac o loi se duoc chay lai (dong moi ghi noi tiep)
    done = {(d["report_id"], d["indicator_id"]) for d in records if not d.get("error")}
    digest = None if a.dry else model_digest(a.model)
    if any(d.get("model_digest") not in (None, digest) for d in records):
        sys.exit(f"Ma bam mo hinh '{a.model}' da doi so voi {a.out}. Chay lai toan bo voi --out moi.")
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    total, n, fails = len(a.ids) * len(INDICATORS), 0, 0
    with open(a.out, "a", encoding="utf-8", newline="\n") as f:
        for rid in a.ids:
            pages = all_pages[rid]
            bm = build_index(pages)
            for iid in INDICATORS:
                n += 1
                if (rid, iid) in done:
                    continue
                idx = retrieve(pages, iid, bm)
                ctx = build_context(pages, idx)
                cut = chars_cut(pages, idx)
                prompt = PROMPT.format(name=INDICATORS[iid][0], iid=iid, context=ctx)
                est = estimate_tokens(prompt)
                data, start = {}, time.time()
                resp = "{}"
                if not a.dry:
                    data = call_ollama(a.model, prompt)
                    resp = data["message"]["content"]
                f.write(json.dumps({"report_id": rid, "indicator_id": iid, "model": a.model,
                                    "model_digest": digest, "options": OPTIONS,
                                    "retrieved_pages": [i + 1 for i in idx], "context": ctx,
                                    "prompt": prompt, "raw_response": resp,
                                    "estimated_tokens": est, "chars_cut": cut,
                                    "prompt_eval_count": data.get("prompt_eval_count"),
                                    "time": datetime.datetime.now().isoformat(timespec="seconds"),
                                    "error": data.get("error"), "dry": a.dry}, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())
                print(f"[{n}/{total}]", rid, iid, "pages", [i + 1 for i in idx], f"~{est} token",
                      "" if a.dry else f"{time.time() - start:.0f}s", flush=True)
                if est > OPTIONS["num_ctx"] - 500:
                    print("  CANH BAO: prompt co the vuot num_ctx va bi Ollama cat am tham; "
                          "xem log Ollama (tim chu 'truncat').")
                if cut:
                    print(f"  CANH BAO: {cut} ky tu cua trang bi cat boi MAX_CHARS={MAX_CHARS}; "
                          "gia tri o cuoi trang bang co the khong vao prompt.", flush=True)
                if data.get("error"):
                    fails += 1
                    if fails >= MAX_CONSEC_FAILS:
                        sys.exit(f"{MAX_CONSEC_FAILS} loi lien tiep: kiem tra 'ollama ps' va ollama.log, "
                                 "roi chay lai cung lenh de tiep tuc.")
                else:
                    fails = 0
    print("Xong:", a.out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p1 = sp.add_parser("pages"); p1.add_argument("pdfs", nargs="+")
    p2 = sp.add_parser("run"); p2.add_argument("--model", required=True); p2.add_argument("--ids", nargs="+", required=True)
    p2.add_argument("--out", default="raw_outputs.jsonl"); p2.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    cmd_pages(a.pdfs) if a.cmd == "pages" else cmd_run(a)