# Bảng kết quả

_Verifier v2.0, R3_SLACK = -1 (chỉ đoạn liền mạch, như v1)._

## Bảng 1. Dữ liệu

| report_id | stock_code | company | sector | size | role | pages |
|---|---|---|---|---|---|---|
| 0003 |  |  |  |  |  | 47 |
| 01070 |  |  |  |  |  | 54 |
| 01530 |  |  |  |  |  | 77 |
| 01681 |  |  |  |  |  | 45 |
| 01880 |  |  |  |  |  | 54 |
| 0775 |  |  |  |  |  | 84 |
| 08328 |  |  |  |  |  | 50 |
| 0857 |  |  |  |  |  | 124 |
| 1177 |  |  |  |  |  | 55 |
| 1446 |  |  |  |  |  | 59 |
| 1515 |  |  |  |  |  | 84 |
| 1518 |  |  |  |  |  | 45 |
| 1925 |  |  |  |  |  | 24 |
| 1952 |  |  |  |  |  | 34 |
| 2219 |  |  |  |  |  | 36 |
| 2393 |  |  |  |  |  | 179 |
| 2678 |  |  |  |  |  | 86 |
| 3686 |  |  |  |  |  | 71 |
| 3759 |  |  |  |  |  | 113 |
| 3869 |  |  |  |  |  | 36 |
| 3933 |  |  |  |  |  | 101 |
| 6078 |  |  |  |  |  | 76 |
| 6823 |  |  |  |  |  | 79 |
| 6855 |  |  |  |  |  | 78 |
| 698 |  |  |  |  |  | 84 |
| 8035 |  |  |  |  |  | 49 |
| 8426 |  |  |  |  |  | 106 |
| 9906 |  |  |  |  |  | 37 |

_Chỉ có report_id và số trang (dựng tự động từ pages/). Điền notes/reports_list.csv để có công ty, ngành, quy mô._

| Nhãn | Số cặp |
|---|---|
| AMBIGUOUS | 5 |
| DISCLOSED | 161 |
| NOT_APPLICABLE | 1 |
| NOT_DISCLOSED | 1 |
| Không có nhãn | 0 |

## Bảng 2. So sánh D và V

| Cấu hình | Giá trị đưa ra | Giá trị đúng | Acc_out | Coverage |
|---|---|---|---|---|
| D | 159 | 137 | 137/159 (86.2%; KTC 95% 79.9%–90.7%) | 159/162 (98.1%; KTC 95% 94.7%–99.4%) |
| V | 120 | 111 | 111/120 (92.5%; KTC 95% 86.4%–96.0%) | 120/162 (74.1%; KTC 95% 66.8%–80.2%) |

_KTC Wilson coi các cặp độc lập. Thực tế 6 chỉ số của cùng một báo cáo tương quan (cùng bố cục, cùng đơn vị), nên khoảng thật rộng hơn; D và V cũng cùng một tập cặp nên không so sánh hai khoảng bằng mắt._

## Bảng 3. Bảng 2×2, EBR và FRR

|  | V giữ lại | V loại |
|---|---|---|
| D đúng | a = 111 | b = 26 (loại nhầm) |
| D sai | c = 9 (lọt qua) | d = 13 (chặn được) |

EBR = d/(c+d) = 13/22 (59.1%; KTC 95% 38.7%–76.7%); FRR = b/(a+b) = 26/137 (19.0%; KTC 95% 13.3%–26.4%); N = 162; D bỏ sót 3 cặp.

## Bảng 4. Theo từng luật (chỉ mô tả)

| Cấu hình | Chặn giá trị sai | Loại nhầm giá trị đúng | Acc_out | Coverage |
|---|---|---|---|---|
| V_full | 13/22 (59.1%) | 26/137 (19.0%) | 111/120 (92.5%) | 120/162 (74.1%) |
| only_R1 | 0/22 (0.0%) | 0/137 (0.0%) | 137/159 (86.2%) | 159/162 (98.1%) |
| only_R2 | 6/22 (27.3%) | 4/137 (2.9%) | 133/149 (89.3%) | 149/162 (92.0%) |
| only_R3 | 5/22 (22.7%) | 23/137 (16.8%) | 114/131 (87.0%) | 131/162 (80.9%) |
| only_R4 | 5/22 (22.7%) | 0/137 (0.0%) | 137/154 (89.0%) | 154/162 (95.1%) |
| without_R1 | 13/22 (59.1%) | 26/137 (19.0%) | 111/120 (92.5%) | 120/162 (74.1%) |
| without_R2 | 9/22 (40.9%) | 23/137 (16.8%) | 114/127 (89.8%) | 127/162 (78.4%) |
| without_R3 | 9/22 (40.9%) | 4/137 (2.9%) | 133/146 (91.1%) | 146/162 (90.1%) |
| without_R4 | 11/22 (50.0%) | 26/137 (19.0%) | 111/122 (91.0%) | 122/162 (75.3%) |

## Bảng 5. Phân loại lỗi của D

| Loại lỗi | Bị chặn (d) | Lọt qua (c) | Tổng |
|---|---|---|---|
| nham_nam_cot | 0 | 1 | 1 |
| nham_chi_so | 0 | 0 | 0 |
| sai_don_vi | 2 | 0 | 2 |
| bia_gia_tri | 0 | 0 | 0 |
| trich_dan_bia | 0 | 0 | 0 |
| khac | 0 | 0 | 0 |
| sai_thang_do | 0 | 0 | 0 |
| loi_chuan_hoa_don_vi | 2 | 0 | 2 |
| loi_dinh_dang_so | 0 | 1 | 1 |
| lay_thanh_phan_thay_tong | 1 | 1 | 2 |
| chon_nham_nguon | 1 | 0 | 1 |
| retrieval_miss | 2 | 2 | 4 |
| (chưa phân loại) | 5 | 4 | 9 |
| **Tổng** | 13 | 9 | 22 |

Bỏ sót (nhãn DISCLOSED, D không đưa ra giá trị; không nằm trong 2×2): 3 {'(chưa phân loại)': 2, 'nham_chi_so': 1}.

## Bảng 6. Các ca loại nhầm

| report_id | Chỉ số | Giá trị | Đơn vị | Luật loại | Vì sao | Trích dẫn |
|---|---|---|---|---|---|---|
| 01070 | S3 | 0 | Number of person | R3 | Giá trị model trả đúng nhãn. Đơn vị model chép nguyên văn là "Number of person" (nhãn: persons) nhưng verify_eval.py chưa có alias nên R2 loại nhầm. Cách sửa: thêm alias vào bảng đơn vị. | Number of work-related fatalities occurred in each of the past three years including the reporting year Number of work-r |
| 01530 | E2 | 51660.09 | Ton of CO2 equivalent | R3 | Giá trị model trả đúng nhãn. Đơn vị model chép nguyên văn là "Ton of CO2 equivalent" (nhãn: tonnes CO2e) nhưng verify_eval.py chưa có alias nên R2 loại nhầm. Cách sửa: thêm alias vào bảng đơn vị. | Scope 2 GHG emissions Ton of CO2 equivalent 51660.09 |
| 1446 | E1 | 4401 | tonnes of CO2-e | R3 | Giá trị model trả đúng nhãn. Evidence bỏ qua chú thích và các cột ở giữa nên không liền mạch nguyên văn; R3 loại nhầm. Trang model dẫn (43) khác trang nhãn (49) nên có thể nhãn dùng số trang in còn pipeline dùng chỉ số trang PDF; cần kiểm tra. | Scope 1: Direct GHG emissions14  (tonnes of CO2-e) 2022 4,401 |
| 1446 | E2 | 7543 | tonnes of CO2-e | R3 | (chưa ghi) | Scope 2: Energy indirect GHG emissions15 (tonnes of CO2-e) 2022 7,543 |
| 1446 | E5 | 31,242 | MWh | R3 | (chưa ghi) | Total Energy Consumption 31,242 |
| 1446 | S3 | 0 | null | R2 | Giá trị model trả đúng nhãn. Evidence "Number of work-related fatalities\n2022\n0" ghép các dòng không liền kề; R3 loại nhầm. Trang model dẫn (53) khác trang nhãn (51), có thể do lệch số trang. | Number of work-related fatalities 0 |
| 1925 | E2 | 2,053 | t CO2e | R3 | (chưa ghi) | Scope 2 – Energy Indirect Emissions 					2,053 				1,947 |
| 1925 | E5 | 13220 | GJ | R3 | (chưa ghi) | Total Energy Consumption GJ 2022 13,220 |
| 2219 | E5 | 5,579.72 | MWh | R3 | (chưa ghi) | Total energy consumption MWh 2021 2022 Total energy consumption 5,579.72 |
| 2219 | E6 | 101,868.40 | m3 | R3 | Giá trị model trả đúng nhãn. Evidence "Water consumption / Total water consumption / m3 / 2022 / 101,868.40" ghép các dòng không liền kề trong text; R3 loại nhầm. | Total water consumption m3 2021  2022 Total water consumption  m3 50,497.50 101,868.40 |
| 2678 | E1 | 100,833 | tCO2e | R3 | (chưa ghi) | 2022 100,833 59,682 15,557 tCO2e 範疇一：直接排放 |
| 2678 | S1 | 23472 |  | R3 | Giá trị model trả đúng nhãn. Evidence là câu "As of 31 December 2022, ... was: 23,472" nhưng trong text con số 23,472 không đứng liền ngay sau câu đó (có đoạn khác xen giữa); model nối lại nên R3 loại nhầm. | As of 31 December 2022, the total number of employees of the subsidiaries within the scope of the ESG Report was: Full-t |
| 2678 | S3 | 0 | people | R3 | Giá trị model trả đúng nhãn. Evidence tiếng Trung "二零二零年至二零二二年，本集團無因工亡故人數" có trên trang 68 nhưng model dẫn trang 82, nên R3 fail; câu diễn đạt 0 bằng chữ "無" nên R4 cũng fail. | 二零二零年至二零二二年，本集團無因工亡故人數。 |
| 3759 | E6 | 1,710,203.52 | tonnes | R3 | (chưa ghi) | Total water consumption t tonnes 2022 1,710,203.52 |
| 3869 | S1 | 3,265 | all full-time | R2 | (chưa ghi) | As of 31 December 2022, the total number of employees in the reporting scope was 3,265, all full-time. |
| 3933 | E2 | 247,666 | tones of CO2e | R2\|R3 | Model lấy 280,070 kWh (điện mua ngoài, đại lượng tiêu thụ) thay vì phát thải Scope 2 (247,666 tCO2e) ở trang 94. R2 chặn vì kWh không phải đơn vị phát thải. Nhãn suy ra từ txt, cần đối chiếu PDF. | Scope 2 – energy indirect emission 247,666 |
| 6078 | E2 | 23,263.3 | tCO2e | R3 | (chưa ghi) | Table 1 — Total Emissions of the Group by Category in FY20226 Scope 24  (Indirect Emissions from  Energy Consumption) tC |
| 6078 | E5 | 49,288.0 | Thousand kWh | R3 | Giá trị model trả đúng nhãn. Evidence dài 435 ký tự, dựng lại cả bảng Table 2 nhưng bỏ/đổi thứ tự một số ô nên không nguyên văn; R3 loại nhầm. Nên yêu cầu evidence ngắn (dòng "Total ... 49,288.0"). | Table 2 — Total Consumption of Major Resources by the Group in FY20223 Total Thousand kWh 49,288.0 |
| 6078 | E6 | 882,510 | m3 | R3 | (chưa ghi) | Table 2 — Total Consumption of Major Resources by the Group in FY20223 Water Water m3 882,510 |
| 6823 | E1 | 3,866 | tCO2e | R3 | (chưa ghi) | 3,866 tCO2e |
| 6823 | E5 | 1169348 | GJ | R3 | (chưa ghi) | Total energy consumption GJ 2020 2021 2022 Change  (2022 vs  2021) 1,311,591 1,284,223 1,169,348  -8.95% |
| 6855 | E5 | 12,652,192.95 | kWh | R3 | Model lấy "Total electricity consumption" 7,152,347.39 kWh thay vì "Total integrated energy consumption" 12,652,192.95 kWh (cùng trang 44). Evidence nguyên văn, đơn vị khớp nên lọt qua verifier. | Table: Energy Consumption and Greenhouse Gas Emissions of  Ascentage Pharma in 2021 and 2022 Total integrated energy con |
| 6855 | S3 | 0 | person | R3 | (chưa ghi) | Number of work-related fatalities 0 person |
| 8035 | E2 | 685,357 | CO2e (kg) | R3 | Giá trị 685,357 đúng, báo cáo in đơn vị "CO2e (kg)" nhưng model chỉ trả "kg", làm mất CO2e nên không khớp kgCO2e; R2 chặn. | Table 3-3: Emissions Unit FY2022 FY2022  Intensity FY2021 FY2021  Intensity GHG Emissions CO2e (kg) 1,573,637 9,654 1,62 |
| 8035 | E6 | 6,352 | m3 | R3 | (chưa ghi) | Total Water Consumed: 6,352 m3 |
| 9906 | E6 | 210800.00 | tonnes/person | R2 | (chưa ghi) | Water consumption (tonnes) 210,800.00 |
