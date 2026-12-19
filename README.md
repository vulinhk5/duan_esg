# Kiểm chứng đầu ra LLM cho trích xuất chỉ số ESG

## Các file
| File | Việc |
|---|---|
| `run_extract.py` | PDF → văn bản theo trang; BM25 chọn 3 trang; gọi LLM; lưu đầu ra thô |
| `verify_eval.py` | Luật R1–R4 (**v2**, xem cuối file); D so với V; `summary.json`, `per_pair.csv` |
| `legacy/verify_eval_v1.py` | Bản v1 **đóng băng**, đúng bản đã tạo `out/result/`. Số liệu báo cáo chính dùng bản này |
| `make_report.py` | Bảng 1–6, Hình 1, file phân loại lỗi |
| `colab_run.ipynb` | Các ô chạy trên Colab (Bước 7–8) |
| `test_project.py` | Tự kiểm thử trên dữ liệu giả (không cần GPU) |
| `mau/` | File trống: chép `labels.csv` và `notes/` ra thư mục dự án **nếu bạn chưa có** |

## Thứ tự chạy (PowerShell, đã kích hoạt .venv)
```
pip install -r requirements.txt
python test_project.py                      # phải thấy OK
Get-ChildItem reports\*.pdf | ForEach-Object { python run_extract.py pages $_.FullName }
python run_extract.py run --model thu --ids rep01 --out out\dry.jsonl --dry
# Colab: pilot -> khóa cấu hình -> 10 báo cáo test (xem colab_run.ipynb)
python verify_eval.py out\raw_outputs.jsonl labels.csv out\result
python make_report.py out\result            # điền out\result\error_types.csv rồi chạy lại
```
Trước khi sửa nhãn ở Bước 11.2, chép `out\result` thành `out\result_nhan_goc` để có số trước và sau.

## Quy ước tính số (mục 9 của kế hoạch)
- N = số cặp có nhãn DISCLOSED hoặc NOT_DISCLOSED.
- D "đưa ra giá trị" khi `value_raw` có nội dung và trạng thái khác NOT_DISCLOSED.
- **a+b+c+d = số giá trị D đưa ra**, không phải N. (Câu "bảng 2×2 cộng đúng N" ở Phần IV của kế hoạch mâu thuẫn với công thức ở mục 9; mã theo mục 9.)
- Đúng: nhãn DISCLOSED và sai lệch sau quy đổi đơn vị không quá 0,5%.
- Bỏ sót (`D_missed`) không nằm trong 2×2, được đếm riêng.
- Đơn vị lạ của D: so theo con số, R2 loại. Cần xem cột `d_unit_known` trong `per_pair.csv`.
- Số thứ tự bảng theo mục 10 của kế hoạch (khác đôi chút so với Bước 11.4 của hướng dẫn).

## Thay đổi so với bản mã đầu tiên
Prompt, từ khóa BM25, `TOP_PAGES`, `MAX_CHARS`, tham số mô hình: **giữ nguyên**.

`verify_eval.py` (làm thay đổi kết quả):
1. Giá trị của D được tính kể cả khi trượt R1 (sai chỉ số, thiếu trường). Trước đây bị bỏ qua nên R1 không bao giờ chặn được lỗi nào.
2. Giá trị không phải số (ví dụ "about 500") tính là D sai. Trước đây bị bỏ qua.
3. R4 không còn nhân 1.000 / 1.000.000 (giá trị bịa "1000" từng lọt nhờ chữ số trong "Scope 1"); bỏ chữ số dính chữ (CO2e, m3).
4. "1,234 1,100" không còn bị ghép thành một số.
5. Danh sách đơn vị của R2 đầy đủ hơn (nước tính bằng tonnes, '000, million...). Đơn vị lạ trong nhãn làm chương trình dừng thay vì chấm sai âm thầm.
6. R3 không cho ghép trích dẫn qua hai trang; chuẩn hóa ký tự PDF (CO₂, m³).
7. Đọc được CSV của Excel (BOM, dấu `;`); thêm a, b, c, d vào `summary.json`.

`run_extract.py`: chạy tiếp an toàn sau khi bị ngắt, không trộn kết quả thử / mô hình / prompt khác, ghi mã băm mô hình, ngày chạy, số token.

## Cần nêu trong báo cáo
- R3 yêu cầu trích dẫn dài ít nhất 6 ký tự chữ-số.
- R4 đòi đúng con số: báo cáo ghi "nil"/"zero" mà LLM trả 0 sẽ bị loại.
- `num_ctx=8192` có thể không đủ cho 3 trang nhiều số. Chạy `--dry` để xem ước lượng token; nếu có cảnh báo, quyết định **trước khi khóa** và ghi vào `tuning_log.md`.

## Bản v2 của `verify_eval.py` (sửa sau khi đã xem bộ test)

**Lưu ý phương pháp.** Các lỗi dưới đây được tìm ra khi đọc 49 ca "loại nhầm" của bộ test, nên số v2 là
**thăm dò (post hoc)**, không thay thế số v1. Muốn dùng v2 làm kết quả chính cần một bộ test mới chưa xem.

Nội dung sửa:
1. **Bí danh đơn vị gặp thật**: "Ton of CO2 equivalent", "Ton of carbon dioxide", "ton", "Number of person". Đơn vị tiếng Trung
   (立方米, 噸, 千瓦時, 萬 = ×10⁴ ...): v1 xóa hết ký tự CJK nên đơn vị thành chuỗi rỗng và bị R2 loại.
2. **Chữ hoa/thường**: v1 hạ chữ thường nên `MT CO2e` (tấn) bị hiểu là megatấn (×10⁶) và `ml` (millilit) là megalit (×10³).
   v2: chỉ `Mt` là megatấn; `MT`/`mt` coi là đơn vị lạ (R2 loại; nếu nằm trong nhãn thì chương trình dừng);
   `ML` = megalit, `mL`/`ml` = millilit. Không ca nào của bộ test hiện tại bị ảnh hưởng.
3. **R4**: số 0 nói bằng chữ ("zero", "did not have any … fatalities", 無 …) được chấp nhận; "No." (viết tắt Number)
   và dòng tiêu đề chỉ mục thì không. Nhận được "592. 34" (khoảng trắng sau dấu chấm) và số in dính nhau
   "CO2e9,241.310,424.4".
4. **R3 cửa sổ (tùy chọn `--r3-slack N`)**: chấp nhận evidence mà mọi token đều có trong cùng một trang và nằm trong
   một cửa sổ ngắn. **Không bật mặc định** vì có đánh đổi (bảng dưới).
5. `summary.json` ghi `verifier.version` và `r3_slack`; `tables.md` ghi lại phiên bản và có khoảng tin cậy Wilson 95%.

| Bản | a | b | c | d | Acc_out V | Coverage V | EBR | FRR |
|---|---|---|---|---|---|---|---|---|
| v1 (đóng băng, `out/result/`) | 90 | 49 | 5 | 18 | 94,7% | 58,6% | 78,3% | 35,3% |
| v2, R3 chặt (mặc định, `out/result_v2/`) | 102 | 37 | 5 | 18 | 95,3% | 66,0% | 78,3% | 26,6% |
| v2, R3 cửa sổ 30 (`out/result_v2_r3w30/`) | 124 | 15 | 8 | 15 | 93,9% | 81,5% | 65,2% | 10,8% |

D (không kiểm chứng): Acc_out 85,8%, Coverage 100%. Các mục 1–3 chỉ nhận lại giá trị đúng (c giữ nguyên 5). Mục 4 nhận
lại thêm giá trị đúng nhưng để lọt thêm 3 giá trị sai: 01880 E5 (evidence chỉ là dòng "Electricity", không phải tổng năng
lượng), 3933 E6 (evidence là dãy số trần, không có tên chỉ tiêu) và 6855 S1 (613 thay vì 580). R3 chặt chặn chúng vì
evidence không liền mạch, chứ không phải vì phát hiện được lỗi ngữ nghĩa. Từ slack 10 đến 50 kết quả gần như phẳng,
nên con số 30 không nhạy.

Chạy lại:
```
python legacy\verify_eval_v1.py out\raw_outputs.jsonl labels.csv out\result_v1_kiemtra   # phải trùng out\result\summary.json
python verify_eval.py out\raw_outputs.jsonl labels.csv out\result_v2
python verify_eval.py out\raw_outputs.jsonl labels.csv out\result_v2_r3w30 --r3-slack 30
copy out\result\error_types.csv out\result_v2\error_types.csv   # giữ phân loại thủ công
python make_report.py out\result_v2
```
`make_report.py` không còn để trống Bảng 1: nếu chưa có `notes/reports_list.csv` thì dựng tạm từ `pages/`
(chỉ report_id và số trang). Bảng 5 gộp tên đồng nghĩa (`sai_cot_nam`→`nham_nam_cot`, `nham_chi_tieu`→`nham_chi_so`).

### Chưa sửa (cần dán nhãn lại hoặc chạy lại LLM)
- **Mô hình không bao giờ trả `NOT_DISCLOSED`** (168/168 lần `DISCLOSED`) và chỉ 1/162 nhãn là `NOT_DISCLOSED`, nên
  khả năng "bịa khi báo cáo không công bố" gần như chưa được đo. Ba ca `AMBIGUOUS` "không có tổng" (0003 E5, E6, S1) nên
  gán `NOT_DISCLOSED` theo đúng quy tắc của prompt; cần thêm báo cáo thực sự không công bố chỉ số.
- Cột `page` của nhãn là số trang in, còn pipeline dùng chỉ số trang PDF (chỉ 122/161 nhãn có trang nằm trong 3 trang
  được lấy). Thêm cột `pdf_page` nếu muốn đo retrieval theo trang.
- BM25 dùng `[a-z0-9]+` và truy vấn tiếng Anh nên không tìm được đoạn tiếng Trung. Sửa cần đổi truy vấn → chạy lại.
- `MAX_CHARS=6000` cắt im lặng: 23/168 prompt có trang bị cắt, 2 giá trị đúng nằm trong phần bị cắt
  (01681 E6, 3933 E5). `run_extract.py` giờ ghi `chars_cut` và cảnh báo, **không** đổi prompt hay tham số.
- Ký tự "t" thừa do model chép dấu tab (1177, 3869): thay tab bằng khoảng trắng khi dựng ngữ cảnh sẽ sửa, nhưng đổi
  prompt nên phải chạy lại toàn bộ và khóa lại cấu hình.
- Một mô hình, một prompt; nhãn do một người; 6 chỉ số trong cùng báo cáo không độc lập (khoảng tin cậy thật rộng hơn).

### Dọn repo
`.gitignore` đã thêm, nhưng các file đã được theo dõi vẫn còn trong lịch sử git cho đến khi bỏ theo dõi:
```
git rm -r --cached .venv
git commit -m "Ngung theo doi .venv"
```
Báo cáo song ngữ: id có số 0 đứng đầu (`0775`, `01070`) sẽ bị Excel xóa số 0 khi lưu CSV; `verify_eval.py` sẽ báo
"label_without_output" nếu điều đó xảy ra, nhưng nên mở CSV bằng cách nhập cột `report_id` dạng văn bản.
