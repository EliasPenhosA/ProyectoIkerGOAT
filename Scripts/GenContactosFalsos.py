import csv
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
DATA.mkdir(exist_ok=True)


def save_csv(filename, rows):
    with open(DATA / filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


schools = pd.read_csv(DATA / "infoEscuelas.csv", dtype=str)

contacts = []

for cct in schools["clavecct"].dropna().unique():
    contacts.append({
        "contact_id": len(contacts) + 1,
        "cct": cct,
        "role": "Dirección escolar",
        "email": f"{cct.lower()}@example.invalid",
        "is_synthetic": True
    })

save_csv("contactosFalsosFundacion.csv", contacts)
