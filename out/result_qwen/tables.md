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
| D | 160 | 149 | 149/160 (93.1%; KTC 95% 88.1%–96.1%) | 160/162 (98.8%; KTC 95% 95.6%–99.7%) |
| V | 119 | 116 | 116/119 (97.5%; KTC 95% 92.8%–99.1%) | 119/162 (73.5%; KTC 95% 66.2%–79.7%) |

_KTC Wilson coi các cặp độc lập. Thực tế 6 chỉ số của cùng một báo cáo tương quan (cùng bố cục, cùng đơn vị), nên khoảng thật rộng hơn; D và V cũng cùng một tập cặp nên không so sánh hai khoảng bằng mắt._

## Bảng 3. Bảng 2×2, EBR và FRR

|  | V giữ lại | V loại |
|---|---|---|
| D đúng | a = 116 | b = 33 (loại nhầm) |
| D sai | c = 3 (lọt qua) | d = 8 (chặn được) |

EBR = d/(c+d) = 8/11 (72.7%; KTC 95% 43.4%–90.3%); FRR = b/(a+b) = 33/149 (22.1%; KTC 95% 16.2%–29.5%); N = 162; D bỏ sót 2 cặp.

## Bảng 4. Theo từng luật (chỉ mô tả)

| Cấu hình | Chặn giá trị sai | Loại nhầm giá trị đúng | Acc_out | Coverage |
|---|---|---|---|---|
| V_full | 8/11 (72.7%) | 33/149 (22.1%) | 116/119 (97.5%) | 119/162 (73.5%) |
| only_R1 | 0/11 (0.0%) | 0/149 (0.0%) | 149/160 (93.1%) | 160/162 (98.8%) |
| only_R2 | 4/11 (36.4%) | 2/149 (1.3%) | 147/154 (95.5%) | 154/162 (95.1%) |
| only_R3 | 3/11 (27.3%) | 30/149 (20.1%) | 119/127 (93.7%) | 127/162 (78.4%) |
| only_R4 | 2/11 (18.2%) | 4/149 (2.7%) | 145/154 (94.2%) | 154/162 (95.1%) |
| without_R1 | 8/11 (72.7%) | 33/149 (22.1%) | 116/119 (97.5%) | 119/162 (73.5%) |
| without_R2 | 5/11 (45.5%) | 33/149 (22.1%) | 116/122 (95.1%) | 122/162 (75.3%) |
| without_R3 | 6/11 (54.5%) | 6/149 (4.0%) | 143/148 (96.6%) | 148/162 (91.4%) |
| without_R4 | 6/11 (54.5%) | 30/149 (20.1%) | 119/124 (96.0%) | 124/162 (76.5%) |

## Bảng 5. Phân loại lỗi của D

| Loại lỗi | Bị chặn (d) | Lọt qua (c) | Tổng |
|---|---|---|---|
| nham_nam_cot | 0 | 0 | 0 |
| nham_chi_so | 0 | 0 | 0 |
| sai_don_vi | 0 | 0 | 0 |
| bia_gia_tri | 0 | 0 | 0 |
| trich_dan_bia | 0 | 0 | 0 |
| khac | 0 | 0 | 0 |
| sai_thang_do | 0 | 0 | 0 |
| loi_chuan_hoa_don_vi | 0 | 0 | 0 |
| loi_dinh_dang_so | 0 | 0 | 0 |
| lay_thanh_phan_thay_tong | 0 | 0 | 0 |
| chon_nham_nguon | 0 | 0 | 0 |
| retrieval_miss | 0 | 0 | 0 |
| (chưa phân loại) | 8 | 3 | 11 |
| **Tổng** | 8 | 3 | 11 |

Bỏ sót (nhãn DISCLOSED, D không đưa ra giá trị; không nằm trong 2×2): 2 {'(chưa phân loại)': 2}.

## Bảng 6. Các ca loại nhầm

| report_id | Chỉ số | Giá trị | Đơn vị | Luật loại | Vì sao | Trích dẫn |
|---|---|---|---|---|---|---|
| 01530 | S1 | 5,213 | Person | R4 | (chưa ghi) | Employee Employment1  Total number of employeesPerson5,5845,2925,213 |
| 01681 | E2 | 18,842.52 | Tonnes CO2e | R3 | (chưa ghi) | Greenhouse Gas  Emissions (Scope 2) 18,842.52 Tonnes CO2e |
| 01681 | E5 | 89,585.29 | mWh | R3 | (chưa ghi) | Total Energy Consumption 89,585.29 mWh |
| 0775 | E1 | 30,517 | tonne CO2e | R3 | (chưa ghi) | Scope 1 GHG emissions 30,5174 |
| 0775 | E2 | 16,363 | tonne CO2e | R3 | (chưa ghi) | Scope 2 GHG emissions 16,363 |
| 0775 | E5 | 164,910 | '000 kWh | R4 | (chưa ghi) | For energy consumption, the total energy consumed by the group was 164,910,000 kWh, |
| 0775 | E6 | 2,074 | '000 m3 | R3 | (chưa ghi) | The water consumption decreased by 30% compared to 2021. This is mainly due to the implementation of some water-efficien |
| 08328 | E2 | 9,241.3 | tonne of CO2e | R3\|R4 | (chưa ghi) | – Indirect greenhouse gas emissions(Note 2)\ntonne of CO2e\n9,241.3\n10,424.4 |
| 0857 | E1 | 119.68 | million tCO2e | R3 | (chưa ghi) | Direct GHG emissions (Scope 1) (million tCO2e) 127.57 121.39 119.68 |
| 0857 | E6 | 746.88 | million cubic meters | R3 | (chưa ghi) | Fresh water consumption (10,000 m^3) in 2022 was 74,688, which is 746.88 million cubic meters. |
| 1177 | S3 | 1 | Person | R3 | (chưa ghi) | Number of work-related fatalities Unit 2022 2021 2020 Number of work-related fatalities Person 1 1 1 |
| 1446 | E2 | 7,543 | tonnes of CO2-e | R3 | (chưa ghi) | Scope 2: Energy indirect emissions tonnes of CO2-e 2022 7,543 |
| 1446 | S1 | 864 |  | R3 | (chưa ghi) | Total Workforce Employee 2022 2021 2020 By Gender Male 222 228 248 Female 642 637 643 By Age Group Under 30 109 123 158  |
| 1952 | S3 | 0 |  | R3 | (chưa ghi) | Number of work-related fatalities 2022 2021 2020 0 0 0 |
| 2219 | E1 | 603.84 | tons CO2e | R4 | (chưa ghi) | Scope I GHG emissions3tons CO2e603.84 |
| 2219 | E2 | 3,517.70 | tons CO2e | R3 | (chưa ghi) | Scope II GHG emissions tons CO2e 3,517.70 |
| 2219 | E5 | 5,579.72 | MWh | R3 | (chưa ghi) | Total energy consumption Unit 2021 2022 Total energy consumption MWh 1,874.35 5,579.72 |
| 2393 | S1 | 506 |  | R3 | (chưa ghi) | Total number of employees 2022 506 |
| 2678 | E6 | 9,050,271 | Tonne | R3 | (chưa ghi) | Total water consumption 9,050,271 Tonne 總用水量 噸 |
| 2678 | S1 | 23,472 |  | R3 | (chưa ghi) | As of 31 December 2022, the total number of employees of the subsidiaries within the scope of the ESG Report was: Full-t |
| 2678 | S3 | 0 |  | R3 | (chưa ghi) | 二零二零年至二零二二年，本集團無因工亡故人數。 |
| 3759 | E6 | 1,710,203.52 | tonnes | R3 | (chưa ghi) | Total water consumption  tonnes  2022  1,710,203.52  2021  1,155,027.40 |
| 3933 | E1 | 965,987 | tones of CO2e | R2\|R3 | (chưa ghi) | Scope 1 – direct emissions Total emission 5 1,216,069 965,987 247,666 2,416 33.19 |
| 3933 | E2 | 247,666 | tones of CO2e | R2\|R3 | (chưa ghi) | Scope 2 – energy indirect emission: 247,666 tones of CO2e |
| 3933 | S3 | 0 |  | R3 | (chưa ghi) | Number of work-related deaths N/A 0 |
| 6078 | E2 | 23,263.3 | tCO2e | R3 | (chưa ghi) | Scope 2 (Indirect Emissions from Energy Consumption) tCO2e 23,263.3 5.5×10-2 |
| 6823 | E5 | 1,169,348 | GJ | R3 | (chưa ghi) | Total energy consumption GJ 2020 2021 2022 Change  (2022 vs  2021) Energy Consumption Total energy consumption GJ 1,311, |
| 6823 | E6 | 328,670 | m3 | R3 | (chưa ghi) | Total water consumption m3 337,600 363,045 328,670 -9.47% |
| 6823 | S1 | 16,015 | number | R3 | (chưa ghi) | Total workforce31 number ... 2020 2021 2022 ... 17,117 16,761 16,015 |
| 6855 | E6 | 94,968.00 | ton | R3 | (chưa ghi) | Total water consumption7 4,322.10 94,968.00  ton  7 The significant increase of the amount in 2022 over that in 2021 was |
| 6855 | S3 | 0 | person | R3 | (chưa ghi) | Number of work-related fatalities 0 person |
| 698 | E6 | 2,474,068.09 | m3 | R3 | (chưa ghi) | During the Year, water consumption of the Group is as follows: Total water consumption m3 2,474,068.09 3,882,192.80 -36% |
| 8426 | E6 | 3,261.71 | m3 | R3 | (chưa ghi) | Total water consumption Quantity Unit 3,261.71 m3 |
