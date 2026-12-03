import csv
import random
from pathlib import Path

random.seed(42)

DATA = Path(__file__).resolve().parents[1] / "data"
DATA.mkdir(exist_ok=True)

def save_csv(filename, rows):
    with open(DATA / filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

resources = [{
    "scenario_id": i,
    "budget_mxn": random.randint(10000, 100000),
    "facilitators": random.randint(1, 10),
    "available_hours": random.randint(20, 160),
    "available_kits": random.randint(50, 500),
    "is_synthetic": True
} for i in range(1, 101)]

save_csv("recursosFalsosFundacion.csv", resources)