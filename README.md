# Kiểm chứng đầu ra LLM cho trích xuất chỉ số ESG

Pipeline: PDF báo cáo ESG → văn bản theo trang → BM25 chọn 3 trang → LLM chạy local (Ollama) trích 6 chỉ số
(E1 Scope 1, E2 Scope 2, E5 năng lượng, E6 nước, S1 nhân sự, S3 tử vong lao động) → 4 luật kiểm chứng R1–R4.
Câu hỏi nghiên cứu: lớp kiểm chứng (V) làm tăng độ chính xác so với đầu ra thô (D) bao nhiêu, và đánh đổi bao nhiêu độ phủ.

## Các file
| File | Việc |
|---|---|
| `run_extract.py` | PDF → văn bản theo trang; BM25 chọn 3 trang; gọi LLM; lưu đầu ra thô |
| `verify_eval.py` | Luật R1–R4 (**v2.0**, xem cuối file); D so với V; `summary.json`, `per_pair.csv` |
| `make_report.py` | Bảng 1–6, Hình 1, file phân loại lỗi |
| `colab_run_qwen.ipynb`, `colab_run_gemma.ipynb` | Các ô chạy trên Colab (qwen2.5:14b-instruct, gemma3:12b) |
| `test_project.py` | Tự kiểm thử trên dữ liệu giả (không cần GPU), 28 bài |
| `ghi_nhan.py` | Ghi 60 nhãn nháp ra một CSV **mới**; không bao giờ ghi đè `labels.csv` |
| `labels.csv` | 168 nhãn (28 báo cáo × 6 chỉ số) |
| `reports/`, `pages/`, `pages.zip` | PDF gốc, văn bản theo trang (`pages.zip` là bản nén của `pages/`) |
| `out/raw_outputs_{qwen,gemma}.jsonl` | Đầu ra thô của 28 báo cáo; `out/raw_pilot_*.jsonl`: 2 báo cáo pilot (00241, 00570) |
| `out/result_gemma/` | Kết quả của gemma3:12b (khớp với file thô cùng tên) |
| `out/result_qwen_7b_cu/` | Kết quả **cũ** của qwen2.5:7b-instruct; file thô của lần chạy đó không còn trong repo (xem bên dưới) |
| `ollama_*.log` | Log Ollama của hai lần chạy |
| `mau/` | **File mẫu trống** (`labels.csv`, `notes/reports_list.csv`, `notes/tuning_log.md`); chép ra thư mục dự án nếu chưa có |

## Thứ tự chạy (PowerShell, đã kích hoạt .venv)
```
pip install -r requirements.txt
python test_project.py                      # phải thấy OK (28 bài)
Get-ChildItem reports\*.pdf | ForEach-Object { python run_extract.py pages $_.FullName }
python run_extract.py run --model thu --ids 0003 --out out\dry.jsonl --dry
# Colab: pilot -> khóa cấu hình -> chạy 28 báo cáo (xem colab_run_*.ipynb)
python verify_eval.py out\raw_outputs_gemma.jsonl labels.csv out\result_gemma
python make_report.py out\result_gemma --reports mau\notes\reports_list.csv   # điền out\result_gemma\error_types.csv rồi chạy lại
```
`mau\notes\reports_list.csv` hiện chỉ có dòng tiêu đề, nên Bảng 1 dựng tạm từ `pages/` (chỉ có report_id và số trang).
Trước khi sửa nhãn ở Bước 11.2, chép thư mục kết quả thành `..._nhan_goc` để có số trước và sau.

## Kết quả đã có trong repo (đọc từ `summary.json`, verifier v2.0, R3 chặt)
| Thư mục | Mô hình, mã băm | a | b | c | d | Acc_out D → V | Coverage D → V | EBR | FRR |
|---|---|---|---|---|---|---|---|---|---|
| `out/result_gemma` | gemma3:12b, `b92b218582c5` | 111 | 26 | 9 | 13 | 86,2% → 92,5% | 98,1% → 74,1% | 59,1% | 19,0% |
| `out/result_qwen_7b_cu` | qwen2.5:7b-instruct, `845dbda0ea48` | 102 | 37 | 5 | 18 | 85,8% → 95,3% | 100% → 66,0% | 78,3% | 26,6% |

N = 162 cặp (161 `DISCLOSED` + 1 `NOT_DISCLOSED`; 5 `AMBIGUOUS` và 1 `NOT_APPLICABLE` bị loại).

**Cảnh báo về qwen.** `out/raw_outputs_qwen.jsonl` và `colab_run_qwen.ipynb` dùng **qwen2.5:14b-instruct** (`7cdf5a0187d5`),
còn kết quả qwen cũ trong repo là của **qwen2.5:7b-instruct**. Hai thứ này không phải cùng một lần chạy, nên kết quả qwen cũ
không thể sinh lại từ file thô đang có. Bản README trước đây còn gán bộ số 102/37/5/18 cho gemma; coi `summary.json` là nguồn đúng.
Để có kết quả qwen khớp với file thô:
```
python verify_eval.py out\raw_outputs_qwen.jsonl labels.csv out\result_qwen
python make_report.py out\result_qwen --reports mau\notes\reports_list.csv
```
(Chưa chạy trong đợt sửa này; xem mục "Việc còn lại".) Các số 90/49/5/18 (v1) và 124/15/8/15 (R3 cửa sổ 30) từng nằm trong
README cũ nhưng không có file nào kèm theo trong repo, nên đã bỏ khỏi bảng; không dùng làm kết quả.

## Quy ước tính số (mục 9 của kế hoạch)
- N = số cặp có nhãn DISCLOSED hoặc NOT_DISCLOSED.
- D "đưa ra giá trị" khi `value_raw` có nội dung và trạng thái khác NOT_DISCLOSED.
- **a+b+c+d = số giá trị D đưa ra**, không phải N. (Câu "bảng 2×2 cộng đúng N" ở Phần IV của kế hoạch mâu thuẫn với công thức ở mục 9; mã theo mục 9.)
- Đúng: nhãn DISCLOSED và sai lệch sau quy đổi đơn vị không quá 0,5%.
- Bỏ sót (`D_missed`) không nằm trong 2×2, được đếm riêng.
- Đơn vị lạ của D: so theo con số, R2 loại. Cần xem cột `d_unit_known` trong `per_pair.csv`.
- Số thứ tự bảng theo mục 10 của kế hoạch (khác đôi chút so với Bước 11.4 của hướng dẫn).

## Luật R1–R4 và những gì chúng đo
R1: JSON đọc được, đủ 6 trường, đúng chỉ số. R2: giá trị là số, đơn vị thuộc danh sách của chỉ số. R3: trích dẫn nằm trong
một trang của ngữ cảnh. R4: số có mặt trong trích dẫn. Cả bốn luật kiểm tra **giá trị có bám vào văn bản được đưa cho mô hình
hay không**, không kiểm tra giá trị có đúng chỉ số, đúng năm, đúng phạm vi hay không. Vì vậy chúng chặn tốt giá trị bịa và
trích dẫn bịa, nhưng để lọt lỗi lấy sai thành phần thay vì tổng, sai cột năm, trượt retrieval (các lỗi này nằm trong c).
Trong 13 ca lỗi của gemma đã phân loại thủ công, không ca nào là giá trị bịa hay trích dẫn bịa (`error_types.csv`); 9 ca còn lại chưa phân loại.

Hiệu quả lọc của gemma: 39 giá trị bị loại (b+d), chỉ 13 thật sự sai (33%), trong khi tỷ lệ sai nền của D là 22/159 (13,8%).
Riêng R3 loại nhầm 23/137 giá trị đúng (Bảng 4), chủ yếu vì PDF xuất bảng vỡ dòng nên trích dẫn "liền mạch" khó thỏa.

## Thay đổi của `verify_eval.py` so với bản mã đầu tiên (v1 → v2.0)
Bản v1 (`legacy/verify_eval_v1.py` mà README cũ nhắc tới) không có trong repo; số v1 nếu cần phải lấy từ báo cáo cũ.

v1 → v2 (làm thay đổi kết quả):
1. Giá trị của D được tính kể cả khi trượt R1 (sai chỉ số, thiếu trường). Trước đây bị bỏ qua nên R1 không bao giờ chặn được lỗi nào.
2. Giá trị không phải số (ví dụ "about 500") tính là D sai. Trước đây bị bỏ qua.
3. R4 không còn nhân 1.000 / 1.000.000 (giá trị bịa "1000" từng lọt nhờ chữ số trong "Scope 1"); bỏ chữ số dính chữ (CO2e, m3).
4. "1,234 1,100" không còn bị ghép thành một số.
5. Danh sách đơn vị của R2 đầy đủ hơn (nước tính bằng tonnes, '000, million...). Đơn vị lạ trong nhãn làm chương trình dừng thay vì chấm sai âm thầm.
6. R3 không cho ghép trích dẫn qua hai trang; chuẩn hóa ký tự PDF (CO₂, m³).
7. Đọc được CSV của Excel (BOM, dấu `;`); thêm a, b, c, d vào `summary.json`.

Sửa sau khi đã xem bộ test (v2.0):
1. Bí danh đơn vị gặp thật: "Ton of CO2 equivalent", "Ton of carbon dioxide", "ton", "Number of person"; đơn vị tiếng Trung
   (立方米, 噸, 千瓦時, 萬 = ×10⁴ ...).
2. Chữ hoa/thường: chỉ `Mt` là megatấn; `MT`/`mt` coi là đơn vị lạ; `ML` = megalit, `mL`/`ml` = millilit.
3. R4: số 0 nói bằng chữ ("zero", "did not have any … fatalities", 無 …) được chấp nhận; "No." (viết tắt Number) và dòng tiêu đề chỉ mục thì không.
   Nhận "592. 34" và số in dính nhau "CO2e9,241.310,424.4".
4. R3 cửa sổ (tùy chọn `--r3-slack N`): chấp nhận evidence mà mọi token đều có trong cùng một trang và nằm trong một cửa sổ ngắn.
   **Không bật mặc định** vì có đánh đổi: trên bộ test cũ nhận lại thêm giá trị đúng nhưng để lọt thêm giá trị sai
   (01880 E5, 3933 E6, 6855 S1 theo ghi chép cũ; chưa tái lập được vì không còn file thô tương ứng).
5. `summary.json` ghi `verifier.version` và `r3_slack`; `tables.md` ghi lại phiên bản và có khoảng tin cậy Wilson 95%.

**Lưu ý phương pháp.** Các sửa của v2.0 được tìm ra khi đọc các ca "loại nhầm" của chính bộ test, nên số v2 là **thăm dò (post hoc)**,
không thay thế số v1. Muốn dùng v2 làm kết quả chính cần một bộ test mới chưa xem. Khoảng tin cậy Wilson coi các cặp độc lập,
nhưng 6 chỉ số của cùng một báo cáo tương quan nên khoảng thật rộng hơn.

Chạy tùy chọn R3 cửa sổ:
```
python verify_eval.py out\raw_outputs_gemma.jsonl labels.csv out\result_gemma_r3w30 --r3-slack 30
```

## Thay đổi của `run_extract.py`
Prompt, từ khóa BM25, `TOP_PAGES`, `MAX_CHARS`, tham số mô hình: **giữ nguyên**. Chạy tiếp an toàn sau khi bị ngắt, không trộn kết quả
thử / mô hình / prompt khác, ghi mã băm mô hình, ngày chạy, số token, số ký tự bị cắt (`chars_cut`).

## Cần nêu trong báo cáo
- R3 yêu cầu trích dẫn dài ít nhất 6 ký tự chữ-số.
- R4 đòi đúng con số: báo cáo ghi "nil"/"zero" mà LLM trả 0 sẽ bị loại (v2.0 nhận một số cách nói 0 bằng chữ).
- `num_ctx=8192` **đủ** cho cả hai lần chạy: log Ollama cho `n_tokens` lớn nhất là 5.157 (qwen) và 5.318 (gemma), không dòng nào `truncated = 1`.
  Tuy vậy `MAX_CHARS=6000` vẫn cắt trang ở 23/168 prompt của mỗi lần chạy (cột `chars_cut`).

## Đợt sửa ngày 19/12
- **Mã:** `verify_eval.py` không còn gán biến toàn cục `R3_SLACK` trong `__main__` (tham số `r3_slack` đi thẳng xuống `main`/`evaluate`/`checks`/`summarize`);
  `run_extract.py` dựng chỉ số BM25 một lần cho mỗi báo cáo (kết quả chọn trang không đổi) và không còn `ZeroDivisionError` với PDF không có lớp văn bản;
  bỏ dòng in `DEBUG`; `ghi_nhan.py` không còn ghi đè `labels.csv`. Thêm 5 bài kiểm thử hồi quy (tổng 28 bài, đều qua).
- **Dữ liệu và tài liệu:** `mau/labels.csv` trả về mẫu trống (trước đó là bản sao của `labels.csv`); `out/result_qwen` đổi tên thành `out/result_qwen_7b_cu`
  để khỏi nhầm với file thô qwen2.5:14b; `tuning_log.md` bỏ họ tên và đường dẫn cá nhân; README viết lại cho khớp với file thật.
- **Repo:** `.venv` đã bỏ khỏi chỉ mục git (`git rm -r --cached .venv`); file vẫn còn trên đĩa và được `.gitignore` chặn.
  Lịch sử git cũ vẫn chứa `.venv` (~600 MB) cho đến khi viết lại lịch sử (ví dụ `git filter-repo --path .venv --invert-paths`)
  hoặc tạo repo mới.

## Việc còn lại (cần dữ liệu, LLM hoặc người dán nhãn; mã không tự sửa được)
- Sinh lại `out/result_qwen` từ `raw_outputs_qwen.jsonl` (lệnh ở trên) và phân loại lỗi cho kết quả đó.
- 9 ca lỗi của gemma chưa có `error_type` trong `out/result_gemma/error_types.csv`; nhiều ca loại nhầm chưa có `explanation`.
- `mau/notes/reports_list.csv` rỗng: điền mã cổ phiếu, công ty, ngành, quy mô để Bảng 1 đầy đủ.
- **Mô hình hầu như không trả `NOT_DISCLOSED`** (qwen 2/168, gemma 0/168) và chỉ 1/162 nhãn là `NOT_DISCLOSED` (01530 E5), nên khả năng
  "bịa khi báo cáo không công bố" gần như chưa được đo. Ba ca `AMBIGUOUS` "không có tổng" (0003 E5, E6, S1) nên xem lại
  theo quy tắc của prompt; cần thêm báo cáo thực sự không công bố chỉ số.
- Cột `page` của nhãn là số trang in, còn pipeline dùng chỉ số trang PDF (chỉ 122/161 nhãn có trang nằm trong 3 trang được lấy, theo ghi chép cũ).
  Thêm cột `pdf_page` nếu muốn đo retrieval theo trang.
- Một số nhãn suy ra từ lớp văn bản trích (ví dụ 3933 E2) nên cùng nguồn với dữ liệu mô hình nhìn thấy; cần đối chiếu với PDF.
- BM25 dùng `[a-z0-9]+` và truy vấn tiếng Anh nên không tìm được đoạn tiếng Trung. Sửa cần đổi truy vấn → chạy lại LLM và khóa lại cấu hình.
- Ký tự "t" thừa do model chép dấu tab (1177, 3869): thay tab bằng khoảng trắng khi dựng ngữ cảnh sẽ sửa, nhưng đổi prompt nên phải chạy lại toàn bộ.
- `mau/notes/tuning_log.md` chưa được điền (giờ khóa cấu hình, SHA256 lúc khóa, nhãn đã sửa sau khi xem đầu ra). Các ô này do người nghiên cứu điền.
- Một mô hình mỗi lần chạy, một prompt, nhãn do một người; 6 chỉ số trong cùng báo cáo không độc lập.

Báo cáo song ngữ: id có số 0 đứng đầu (`0775`, `01070`) sẽ bị Excel xóa số 0 khi lưu CSV; `verify_eval.py` sẽ báo
"label_without_output" nếu điều đó xảy ra, nên mở CSV bằng cách nhập cột `report_id` dạng văn bản.
