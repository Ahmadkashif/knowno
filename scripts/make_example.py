"""Write the demo's bank bot from CLINC150: the 15 banking topics of the data set, and its outside questions."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
OUT = ROOT / "src/knowno/data"
BANK = "account_blocked balance bill_balance bill_due freeze_account interest_rate min_payment order_checks pay_bill pin_change report_fraud routing spending_history transactions transfer".split()

d = json.loads((ROOT / "data/data_full.json").read_text())
for name, rows in (("bank.csv", [r for r in d["train"] if r[1] in BANK]), ("bank_questions.csv", [r for r in d["test"] if r[1] in BANK] + [[q, ""] for q, _ in d["oos_test"]])):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["topic", "question"])
        w.writerows([t, q] for q, t in rows)
    print(name, len(rows))
