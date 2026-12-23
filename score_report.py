import csv

scores = {}
with open("scores.csv", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        scores[row["id"]] = row

rows = []
for path in ["results_final.csv", "results_hard.csv"]:
    with open(path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            s = scores.get(row["id"])
            if s:
                row["score"] = s["score"]
                row["notes"] = s["notes"]
                rows.append(row)

with open("results_scored.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

by_type = {}
for r in rows:
    by_type.setdefault(r["type"], []).append(float(r["score"]))

total = [float(r["score"]) for r in rows]
print(f"Overall: {sum(total)}/{len(total)} = {100 * sum(total) / len(total):.0f}%")
for t, vals in by_type.items():
    print(f"  {t}: {sum(vals)}/{len(vals)} = {100 * sum(vals) / len(vals):.0f}%")
times = [float(r["seconds"]) for r in rows]
print(f"Average time per question: {sum(times) / len(times):.1f}s")
print("Saved results_scored.csv")