# Nhật ký chỉnh prompt / luật (chỉ sửa dựa trên 2 báo cáo pilot, tối đa 3 phiên bản prompt)

| Ngày giờ | Lý do | Thay đổi |
|---|---|---|
|  |  |  |

## Khóa cấu hình (trước khi chạy test)
- Đã khóa prompt và luật R1–R4 lúc:
- SHA256 run_extract.py:
- SHA256 verify_eval.py:
- Tên mô hình và mã băm (ollama list):
- Ngày chạy test:

## Khóa kết quả
- SHA256 raw_outputs.jsonl:
- SHA256 labels.csv (nhãn gốc):
- SHA256 summary.json:

## Nhãn đã sửa sau khi xem đầu ra
| report_id | indicator_id | nhãn cũ | nhãn mới | lý do |
|---|---|---|---|---|


17/12: Sửa xử lý lỗi trong run_extract.py. Khi Ollama báo "token repeat limit reached", ghi đầu ra rỗng và chạy tiếp. Prompt, mô hình và tham số không đổi. Mã băm mới: …


Hash                                                             Path                                
----                                                             ----                                
163C47714B25365D00C558BE902DC816FC0636D67ECCBB60ED51ABADBD1240BD D:\Users\VU THUY LINH\duan_esg\ou...
E5404027E7ACA6B3A1477FAE0CCBC751156028C722C16BF09ABE1204D8162D55 D:\Users\VU THUY LINH\duan_esg\ru...
EC3D55130C673B3B6C3D029C2AB364E3C7112DD9CAB59E78F4578FBC676BEC5F D:\Users\VU THUY LINH\duan_esg\ve...


1