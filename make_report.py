import argparse, collections, csv, io, json, math, os, shutil, sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Bo loai loi chinh thuc. 6 loai dau la ke hoach goc; cac loai sau xuat hien khi phan loai thu cong 23 ca loi
# cua D. ERROR_ALIASES gop cac ten dong nghia de Bang 5 khong bi tach doi mot loai.
ERROR_TYPES = ["nham_nam_cot", "nham_chi_so", "sai_don_vi", "bia_gia_tri", "trich_dan_bia", "khac",
               "sai_thang_do", "loi_chuan_hoa_don_vi", "loi_dinh_dang_so", "lay_thanh_phan_thay_tong",
               "chon_nham_nguon", "retrieval_miss"]
ERROR_ALIASES = {"sai_cot_nam": "nham_nam_cot", "nham_chi_tieu": "nham_chi_so"}
GROUPS = {"d": "D_sai_bi_chan", "c": "D_sai_lot_qua", "b": "loai_nham"}
FIELDS = ["report_id", "indicator_id", "group", "label_value", "label_unit", "d_value", "d_unit",
          "failed_rules", "d_page", "evidence", "error_type", "explanation"]
ORANGE, BLUE, GRAY, INK = "#f47230", "#257de0", "#8a8a8a", "#191919"


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        text = f.read()
    header = text.split("\n", 1)[0]
    return list(csv.DictReader(io.StringIO(text),
                               delimiter=";" if header.count(";") > header.count(",") else ","))


def frac(num, den):
    return f"{num}/{den} ({num / den:.1%})" if den else f"{num}/{den} (không xác định)"


def wilson(k, n, z=1.96):
    """Khoang tin cay Wilson 95% cho ty le k/n."""
    p, d = k / n, 1 + z * z / n
    centre = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre - half) / d, (centre + half) / d


def frac_ci(num, den):
    if not den:
        return f"{num}/{den} (không xác định)"
    lo, hi = wilson(num, den)
    return f"{num}/{den} ({num / den:.1%}; KTC 95% {lo:.1%}–{hi:.1%})"


def canon(error_type):
    t = (error_type or "").strip()
    return ERROR_ALIASES.get(t, t)


def derive_reports(pages_dir, only=None):
    """Khi chua co notes/reports_list.csv: dung tam danh sach bao cao va so trang tu pages/*.json.
    `only`: tap report_id cua ket qua dang bao cao (loai bao cao pilot va bao cao khong co nhan)."""
    rows = []
    if os.path.isdir(pages_dir):
        for name in sorted(os.listdir(pages_dir)):
            if name.endswith(".json") and (only is None or name[:-5] in only):
                with open(os.path.join(pages_dir, name), encoding="utf-8") as f:
                    rows.append({"report_id": name[:-5], "pages": len(json.load(f))})
    return rows


def md_table(head, rows):
    cell = lambda x: str(x).replace("|", "\\|").replace("\n", " ")
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(cell(x) for x in r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def sync_error_file(path, pairs):
    """Cap nhat danh sach ca can phan loai, giu lai phan nguoi dung da dien."""
    old = {}
    if os.path.exists(path):
        old = {(r["report_id"], r["indicator_id"]): r for r in read_csv(path)}
        shutil.copyfile(path, path + ".bak")
    rows = []
    for p in pairs:
        if p["excluded"]:
            continue
        group = GROUPS.get(p["cell"]) or ("bo_sot" if p["d_missed"] == "1" else None)
        if not group:
            continue
        row = {k: p.get(k, "") for k in FIELDS}
        row["group"] = group
        prev = old.pop((p["report_id"], p["indicator_id"]), {})
        row["error_type"] = (prev.get("error_type") or "").strip()
        row["explanation"] = prev.get("explanation") or ""
        rows.append(row)
    lost = [k for k, r in old.items() if (r.get("error_type") or r.get("explanation") or "").strip()]
    if lost:
        print(f"LUU Y: {len(lost)} ca da phan loai khong con trong ket qua moi: {lost} (ban cu: {path}.bak)")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    return rows


def build_tables(summary, pairs, errors, reports):
    v = summary["V_full"]
    ver = summary.get("verifier")
    out = ["# Bảng kết quả\n",
           (f"_Verifier v{ver['version']}, R3_SLACK = {ver['r3_slack']} "
            f"({'chỉ đoạn liền mạch, như v1' if ver['r3_slack'] < 0 else 'cửa sổ token'})._\n")
           if ver else "_Verifier: v1 (summary.json không ghi phiên bản)._\n"]

    out.append("## Bảng 1. Dữ liệu\n")
    head = ["report_id", "stock_code", "company", "sector", "size", "role", "pages"]
    if reports:
        out.append(md_table(head, [[r.get(h, "") for h in head] for r in reports]))
        if not any(r.get("company") for r in reports):
            out.append("_Chỉ có report_id và số trang (dựng tự động từ pages/). "
                       "Điền notes/reports_list.csv để có công ty, ngành, quy mô._\n")
    else:
        out.append("_Chưa có dòng nào trong notes/reports_list.csv và không thấy thư mục pages/._\n")
    counts = summary["label_counts"]
    out.append(md_table(["Nhãn", "Số cặp"], [[k, n] for k, n in counts.items()]
                        + [["Không có nhãn", summary["excluded"]["NO_LABEL"]]]))

    out.append("## Bảng 2. So sánh D và V\n")
    out.append(md_table(["Cấu hình", "Giá trị đưa ra", "Giá trị đúng", "Acc_out", "Coverage"], [
        [name, v[name]["emitted"], v[name]["correct"],
         frac_ci(v[name]["correct"], v[name]["emitted"]), frac_ci(v[name]["emitted"], v["N"])]
        for name in ("D", "V")]))
    out.append("_KTC Wilson coi các cặp độc lập. Thực tế 6 chỉ số của cùng một báo cáo tương quan "
               "(cùng bố cục, cùng đơn vị), nên khoảng thật rộng hơn; D và V cũng cùng một tập cặp "
               "nên không so sánh hai khoảng bằng mắt._\n")

    out.append("## Bảng 3. Bảng 2×2, EBR và FRR\n")
    out.append(md_table(["", "V giữ lại", "V loại"], [
        ["D đúng", f"a = {v['a']}", f"b = {v['b']} (loại nhầm)"],
        ["D sai", f"c = {v['c']} (lọt qua)", f"d = {v['d']} (chặn được)"]]))
    out.append(f"EBR = d/(c+d) = {frac_ci(v['d'], v['c'] + v['d'])}; "
               f"FRR = b/(a+b) = {frac_ci(v['b'], v['a'] + v['b'])}; "
               f"N = {v['N']}; D bỏ sót {summary['D_missed']} cặp.\n")

    out.append("## Bảng 4. Theo từng luật (chỉ mô tả)\n")
    rows = []
    for key in ["V_full"] + [f"{p}_R{i}" for p in ("only", "without") for i in range(1, 5)]:
        m = summary[key]
        rows.append([key, frac(m["d"], m["c"] + m["d"]), frac(m["b"], m["a"] + m["b"]),
                     frac(m["a"], m["a"] + m["c"]), frac(m["a"] + m["c"], m["N"])])
    out.append(md_table(["Cấu hình", "Chặn giá trị sai", "Loại nhầm giá trị đúng",
                         "Acc_out", "Coverage"], rows))

    out.append("## Bảng 5. Phân loại lỗi của D\n")
    wrong = [e for e in errors if e["group"] in ("D_sai_bi_chan", "D_sai_lot_qua")]
    by = collections.Counter((canon(e["error_type"]) or "(chưa phân loại)", e["group"]) for e in wrong)
    names = ERROR_TYPES + sorted({t for t, _ in by} - set(ERROR_TYPES))
    rows = [[t, by[t, "D_sai_bi_chan"], by[t, "D_sai_lot_qua"],
             by[t, "D_sai_bi_chan"] + by[t, "D_sai_lot_qua"]] for t in names]
    rows.append(["**Tổng**", v["d"], v["c"], v["c"] + v["d"]])
    out.append(md_table(["Loại lỗi", "Bị chặn (d)", "Lọt qua (c)", "Tổng"], rows))
    missed = collections.Counter(canon(e["error_type"]) or "(chưa phân loại)" for e in errors if e["group"] == "bo_sot")
    out.append(f"Bỏ sót (nhãn DISCLOSED, D không đưa ra giá trị; không nằm trong 2×2): "
               f"{sum(missed.values())}" + (f" {dict(missed)}" if missed else "") + ".\n")

    out.append("## Bảng 6. Các ca loại nhầm\n")
    rejected = [e for e in errors if e["group"] == "loai_nham"]
    out.append(md_table(["report_id", "Chỉ số", "Giá trị", "Đơn vị", "Luật loại", "Vì sao", "Trích dẫn"], [
        [e["report_id"], e["indicator_id"], e["d_value"], e["d_unit"], e["failed_rules"],
         e["explanation"] or "(chưa ghi)", e["evidence"][:120]] for e in rejected])
        if rejected else "Không có ca nào (b = 0).\n")
    return "\n".join(out)


def figure_scatter(summary, path):
    points = [("D", summary["V_full"]["Coverage_D"], summary["V_full"]["Acc_out_D"], ORANGE, "s"),
              ("V", summary["V_full"]["Coverage_V"], summary["V_full"]["Acc_out_V"], BLUE, "o")]
    for i in range(1, 5):
        m = summary[f"only_R{i}"]
        points.append((f"chỉ R{i}", m["Coverage_V"], m["Acc_out_V"], GRAY, "^"))
    groups = collections.OrderedDict()  # cac diem trung nhau dung chung mot nhan
    for name, x, y, color, marker in points:
        if x is not None and y is not None:
            groups.setdefault((round(x, 6), round(y, 6)), []).append((name, color, marker))
    if not groups:
        print("Khong ve Hinh 1: khong co diem nao xac dinh.")
        return
    xs, ys = [k[0] for k in groups], [k[1] for k in groups]
    fig, ax = plt.subplots(figsize=(7.5, 4.8), dpi=200)
    xlo, xhi = max(0, min(xs) - 0.08), min(1.0, max(xs)) + 0.04
    ylo, yhi = max(0, min(ys) - 0.1), min(1.0, max(ys)) + 0.08
    ax.set_xlim(xlo, xhi)
    ax.set_ylim(ylo, yhi)
    step = (yhi - ylo) * 0.075
    last = ylo - step
    for (x, y), items in sorted(groups.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        name, color, marker = items[0]
        ax.scatter([x], [y], s=80, color=color, marker=marker, zorder=3, edgecolors="white", linewidths=1.5)
        ly = max(y, last + step)
        last = ly
        ax.annotate(", ".join(n for n, _, _ in items), xy=(x, y), xytext=(1.03, (ly - ylo) / (yhi - ylo)),
                    textcoords="axes fraction", va="center", color=INK, fontsize=9,
                    arrowprops={"arrowstyle": "-", "color": "#c9c9c9", "lw": 0.8})
    ax.set_xlabel("Coverage (tỷ lệ cặp có giá trị được đưa ra)")
    ax.set_ylabel("Acc_out (tỷ lệ đúng trong các giá trị đưa ra)")
    ax.set_title("Độ phủ và Acc_out của D, V và các biến thể một luật", fontsize=11)
    ax.grid(color="#e8e8e8", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def figure_bars(summary, path):
    v = summary["V_full"]
    fig, ax = plt.subplots(figsize=(6, 4), dpi=200)
    for offset, name, color in ((-0.19, "D", ORANGE), (0.19, "V", BLUE)):
        values = [v[f"Acc_out_{name}"], v[f"Coverage_{name}"]]
        bars = ax.bar([offset, 1 + offset], [x or 0 for x in values], width=0.36, color=color, label=name)
        ax.bar_label(bars, labels=["—" if x is None else f"{x:.1%}" for x in values], fontsize=9, padding=2)
    ax.set_xticks([0, 1], ["Acc_out", "Coverage"])
    ax.set_ylim(0, 1.12)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.09))
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("result_dir")
    ap.add_argument("--reports", default="notes/reports_list.csv")
    ap.add_argument("--pages", default="pages", help="thu muc pages/*.json, dung de dung Bang 1 khi chua co --reports")
    a = ap.parse_args()
    summary_path = os.path.join(a.result_dir, "summary.json")
    if not os.path.exists(summary_path):
        sys.exit(f"Khong thay {summary_path}. Chay verify_eval.py truoc.")
    with open(summary_path, encoding="utf-8") as f:
        summary = json.load(f)
    pairs = read_csv(os.path.join(a.result_dir, "per_pair.csv"))
    errors = sync_error_file(os.path.join(a.result_dir, "error_types.csv"), pairs)
    reports = read_csv(a.reports) if os.path.exists(a.reports) else []
    if not reports:
        reports = derive_reports(a.pages, {p["report_id"] for p in pairs})
        print(f"Khong co du lieu trong {a.reports}: Bang 1 dung tam tu {a.pages}/ ({len(reports)} bao cao).")
    with open(os.path.join(a.result_dir, "tables.md"), "w", encoding="utf-8") as f:
        f.write(build_tables(summary, pairs, errors, reports))
    figure_scatter(summary, os.path.join(a.result_dir, "hinh1.png"))
    figure_bars(summary, os.path.join(a.result_dir, "hinh1b_cot.png"))
    todo = sum(1 for e in errors if not e["error_type"] and e["group"] != "loai_nham")
    todo_b = sum(1 for e in errors if e["group"] == "loai_nham" and not e["explanation"])
    print(f"Da tao tables.md, hinh1.png, hinh1b_cot.png trong {a.result_dir}")
    if todo or todo_b:
        print(f"Con {todo} ca chua co error_type va {todo_b} ca loai nham chua co explanation "
              "trong error_types.csv.")


if __name__ == "__main__":
    main()
