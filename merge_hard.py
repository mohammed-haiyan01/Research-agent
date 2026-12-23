import csv

rows = []
for path in ["results_hard_a.csv", "results_hard_b.csv"]:
    with open(path, encoding="utf-8-sig") as f:
        rows.extend(csv.DictReader(f))

rows.sort(key=lambda r: int(r["id"][1:]))
with open("results_hard.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
print(f"Saved results_hard.csv with {len(rows)} rows")