# Kiểm chứng đầu ra LLM cho trích xuất chỉ số ESG

## Các file
| File | Việc |
|---|---|
| `run_extract.py` | PDF → văn bản theo trang; BM25 chọn 3 trang; gọi LLM; lưu đầu ra thô |
| `verify_eval.py` | Luật R1–R4; D so với V; `summary.json`, `per_pair.csv` |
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
