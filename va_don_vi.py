from pathlib import Path
p = Path("verify_eval.py")
t = p.read_text(encoding="utf-8")
a = '"kgofco2e": 1e-3,'
b = '"numberofpersons": 1}'
if '"co2ekg"' in t:
    print("Da va roi.")
else:
    assert t.count(a) == 1 and t.count(b) == 1, "Khong tim thay cho can va"
    t = t.replace(a, a + ' "co2ekg": 1e-3,').replace(b, '"numberofpersons": 1, "number": 1, "numberofperson": 1}')
    p.write_text(t, encoding="utf-8")
    print("Da va xong.")
