# Nhật ký chỉnh prompt / luật (chỉ sửa dựa trên 2 báo cáo pilot, tối đa 3 phiên bản prompt)

| Ngày giờ | Lý do | Thay đổi |
|---|---|---|
|  |  |  |

## Khóa cấu hình (trước khi chạy test)
Các ô dưới đây là mẫu của kế hoạch nghiên cứu và **chưa được điền**; người nghiên cứu phải tự điền, không thể suy ra từ repo.
- Đã khóa prompt và luật R1–R4 lúc:
- SHA256 run_extract.py:
- SHA256 verify_eval.py:
- Tên mô hình và mã băm (ollama list): xem trường `model`, `model_digest` trong `out/raw_outputs_*.jsonl`
- Ngày chạy test:

## Khóa kết quả
- SHA256 raw_outputs.jsonl:
- SHA256 labels.csv (nhãn gốc):
- SHA256 summary.json:

## Nhãn đã sửa sau khi xem đầu ra
| report_id | indicator_id | nhãn cũ | nhãn mới | lý do |
|---|---|---|---|---|

## Ghi chú thay đổi mã
17/12: Sửa xử lý lỗi trong run_extract.py. Khi Ollama báo "token repeat limit reached", ghi đầu ra rỗng và chạy tiếp. Prompt, mô hình và tham số không đổi.

Ba mã SHA256 sau được dán vào nhật ký ngày 17/12. Phần đầu tên file bị cắt (`ou...`, `ru...`, `ve...`) nên chỉ đoán được là một file trong `out/`, `run_extract.py` và `verify_eval.py`; đường dẫn đầy đủ (có tên người dùng Windows) đã bị xóa khỏi repo công khai.
**Không mã nào trùng với bản đã commit** (đã kiểm tra ngày 19/12), tức là chúng thuộc các bản mã cũ hơn và không dùng để đối chiếu bản hiện tại được.
```
163C47714B25365D00C558BE902DC816FC0636D67ECCBB60ED51ABADBD1240BD  (ou...)
E5404027E7ACA6B3A1477FAE0CCBC751156028C722C16BF09ABE1204D8162D55  (ru...)
EC3D55130C673B3B6C3D029C2AB364E3C7112DD9CAB59E78F4578FBC676BEC5F  (ve...)
```

## Trạng thái bản mã sau đợt sửa 19/12 (chưa phải khóa kết quả chính thức)
Chỉ để biết chính xác bản nào đã được kiểm thử (`python test_project.py`: 28 bài đều qua). Thay đổi trong đợt này không đụng prompt, từ khóa BM25, `TOP_PAGES`, `MAX_CHARS` hay tham số mô hình; luật R1–R4 giữ nguyên ngữ nghĩa v2.0, chỉ đổi cách truyền `r3_slack`.
```
7f2374f024ccacd84425f4f36054b2e907b9f1a17b549e5917704088a6fc6b01  run_extract.py
764f143e2b445b18067375f38f18eac0f14a838acb502a3840b78b2dd535c083  verify_eval.py
937bee483f7812ede963a1adcd2e4515db7b1f0622a19fe7cfd20ab63efd0577  labels.csv
dae3126d5e6b954621cae3f9c8b549ca65da29f41a15feb9870c4ce08e51f75f  out/raw_outputs_qwen.jsonl   (qwen2.5:14b-instruct)
498dfaa48066e9e1a427b2c0e73a2bf7e1042eb1c52ea0f28361f0ca0e713523  out/raw_outputs_gemma.jsonl  (gemma3:12b)
```
