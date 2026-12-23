import csv

rows = {}
for path, ids in [("results_v2.csv", range(1, 8)), ("results_rerun.csv", range(8, 11))]:
    with open(path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if int(row["id"][1:]) in ids:
                rows[row["id"]] = row

ordered = [rows[k] for k in sorted(rows, key=lambda x: int(x[1:]))]
with open("results_final.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(ordered[0].keys()))
    writer.writeheader()
    writer.writerows(ordered)
print(f"Saved results_final.csv with {len(ordered)} rows")