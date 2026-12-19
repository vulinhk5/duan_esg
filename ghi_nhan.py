# Ghi 60 nhan nhap (10 bao cao dau) vao mot file CSV MOI.
# Truoc day script nay ghi de thang len labels.csv (nay co 168 dong) va ghi de ca labels_cu.csv o lan chay thu hai,
# nen chay nham la mat nhan. Gio:
#   - khong bao gio ghi de file da co (tru khi them --force);
#   - --force luon luu ban sao co dau thoi gian (labels.csv.2025-01-31T12-00-00.bak), khong ghi de ban sao cu.
# Dung:  python ghi_nhan.py nhan_nhap.csv
import argparse, datetime, os, shutil, sys

DATA = """report_id,indicator_id,status,value,unit,page,note
698,E1,DISCLOSED,5372.27,tonnes CO2e,75,Direct emissions (Scope 1) 2022
698,E2,DISCLOSED,176771.38,tonnes CO2e,75,Indirect emissions (Scope 2) 2022
698,E5,DISCLOSED,350925.51,MWh,75,Total energy consumption 2022
698,E6,DISCLOSED,2474068.09,m3,72,Total water consumption 2022
698,S1,DISCLOSED,17680,persons,35,17680 employees as of 31 Dec 2022; other workers 2682 not included
698,S3,DISCLOSED,1,persons,41,Number of work-related fatalities 2022; also stated on page 40
0775,E1,DISCLOSED,30517,tonne CO2e,68,Scope 1 2022 (column on the right)
0775,E2,DISCLOSED,16363,tonne CO2e,68,Scope 2 2022
0775,E5,DISCLOSED,164910,'000 kWh,68,Total energy consumption 2022
0775,E6,DISCLOSED,2074,'000 m3,69,Water consumption 2022
0775,S1,DISCLOSED,1334,persons,70,Number of employees 2022; in-scope entities only
0775,S3,DISCLOSED,0,persons,71,Fatalities of full-time employees 2022
01070,E1,DISCLOSED,7672,tCO2e,48,Scope 1 2022
01070,E2,DISCLOSED,80873,tCO2e,48,Scope 2 2022
01070,E5,DISCLOSED,181248,MWh,48,Total energy consumption 2022
01070,E6,DISCLOSED,801186,m3,49,Total water consumption 2022
01070,S1,DISCLOSED,24694,persons,49,Total number of employees 2022
01070,S3,DISCLOSED,0,persons,49,Work-related fatalities 2022
1518,E1,DISCLOSED,874,tonnes CO2eq,20,Direct emissions (Scope 1) 2022
1518,E2,DISCLOSED,4145,tonnes CO2eq,20,Indirect emissions (Scope 2) 2022
1518,E5,DISCLOSED,7789542,kWh,21,Total energy consumption 2022
1518,E6,DISCLOSED,56525,cubic metres,21,Water consumption 2022
1518,S1,DISCLOSED,1246,persons,27,Total number of employees 2022
1518,S3,DISCLOSED,0,persons,29,Work-related fatalities 2022
2678,E1,DISCLOSED,100833,tCO2e,23,Scope 1 2022
2678,E2,DISCLOSED,1322323,tCO2e,23,Scope 2 2022
2678,E5,DISCLOSED,2578566,MWh,34,Total energy consumption 2022
2678,E6,DISCLOSED,9050271,Tonne,35,Total water consumption 2022
2678,S1,DISCLOSED,23472,persons,59,Male 11489 + Female 11983; subsidiaries within ESG report scope
2678,S3,DISCLOSED,0,persons,68,Zero work-related fatalities 2020 to 2022 (stated in text)
3869,E1,DISCLOSED,2470.49,tCO2e,11,Scope 1 2022
3869,E2,DISCLOSED,15402.70,tCO2e,11,Scope 2 2022
3869,E5,DISCLOSED,24776.03,MWh,15,Total energy consumption 2022
3869,E6,DISCLOSED,419718.00,m3,16,Water consumption 2022
3869,S1,DISCLOSED,3265,persons,20,Total employees as of 31 Dec 2022
3869,S3,DISCLOSED,0,persons,21,Zero work-related fatalities for three years (stated in text)
6823,E1,DISCLOSED,3866,tCO2e,60,Scope 1 2022 (columns run 2020 2021 2022)
6823,E2,DISCLOSED,157632,tCO2e,60,Scope 2 2022
6823,E5,DISCLOSED,1169348,GJ,59,Total energy consumption 2022
6823,E6,DISCLOSED,328670,m3,60,Total water consumption 2022; major operations with individual meters
6823,S1,DISCLOSED,16015,persons,62,Total workforce 2022 headcount
6823,S3,DISCLOSED,0,persons,65,Work-related fatalities 2022
8035,E1,DISCLOSED,888280,kgCO2e,22,Scope 1 FY2022; printed as CO2e (kg)
8035,E2,DISCLOSED,685357,kgCO2e,22,Scope 2 FY2022; printed as CO2e (kg)
8035,E5,DISCLOSED,5415457,kWh,25,Table 3-7; summary page 12 swaps this with GHG
8035,E6,DISCLOSED,6352,m3,25,Water FY2022
8035,S1,DISCLOSED,179,persons,31,Total number of full-time employees FY2022
8035,S3,DISCLOSED,0,persons,28,Work-related fatalities FY2022
08328,E1,DISCLOSED,112.3,tonne of CO2e,13,Direct emissions 2022
08328,E2,DISCLOSED,9241.3,tonne of CO2e,13,Indirect emissions 2022
08328,E5,DISCLOSED,22478.5,MWh,17,Total energy consumption 2022
08328,E6,DISCLOSED,116766.9,tonne,17,Total water consumption 2022
08328,S1,DISCLOSED,518,persons,26,Employees as at 31 Dec 2022
08328,S3,DISCLOSED,0,persons,33,No work-related fatalities (stated in text)
9906,E1,DISCLOSED,2871.31,tonnes,15,Scope 1 2022; Henan Honliv Hospital only
9906,E2,DISCLOSED,8649.40,tonnes,15,Scope 2 2022
9906,E5,DISCLOSED,29308.32,MWh,16,Total combined energy consumption 2022
9906,E6,DISCLOSED,210800,tonnes,16,Water consumption 2022 (not water discharge)
9906,S1,DISCLOSED,1847,persons,21,Total number of employees 2022
9906,S3,DISCLOSED,0,persons,23,Work-related fatalities 2022
"""


def main():
    ap = argparse.ArgumentParser(description="Ghi 60 nhan nhap vao mot file CSV, khong ghi de nhan co san.")
    ap.add_argument("out", help="file CSV dich (khuyen nghi: nhan_nhap.csv, KHONG phai labels.csv)")
    ap.add_argument("--force", action="store_true", help="cho phep ghi de file da co (van luu ban sao co dau thoi gian)")
    a = ap.parse_args()
    if os.path.exists(a.out):
        if not a.force:
            sys.exit(f"{a.out} da ton tai. Khong ghi de. Dung ten khac hoac them --force (se luu ban sao truoc).")
        stamp = datetime.datetime.now().strftime("%Y-%m-%dT%H-%M-%S")
        backup, k = f"{a.out}.{stamp}.bak", 1
        while os.path.exists(backup):  # hai lan --force trong cung mot giay van khong de len ban sao truoc
            k += 1
            backup = f"{a.out}.{stamp}-{k}.bak"
        shutil.copyfile(a.out, backup)
        print("Da luu ban sao:", backup)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(DATA)
    import verify_eval
    print("Da ghi", a.out, "-", len(verify_eval.read_labels(a.out)), "nhan hop le")


if __name__ == "__main__":
    main()
