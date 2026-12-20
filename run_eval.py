import csv
import re
import sys
import time

from agent import run_agent


def load_questions(path="questions.md"):
    with open(path, encoding="utf-8") as f:
        text = f.read()

    questions = []
    blocks = re.split(r"^## ", text, flags=re.MULTILINE)[1:]
    for block in blocks:
        header, _, body = block.partition("\n")
        m = re.match(r"(Q\d+)\s*\((.*?)\)", header.strip())
        q = re.search(r"Question:\s*(.+)", body)
        a = re.search(r"Good answer includes:\s*(.+)", body)
        if m and q and a:
            questions.append(
                {
                    "id": m.group(1),
                    "type": m.group(2),
                    "question": q.group(1).strip(),
                    "expected": a.group(1).strip(),
                }
            )
    return questions


def main():
    questions = load_questions()
    wanted = [a.upper() for a in sys.argv[1:]]
    if wanted:
        questions = [q for q in questions if q["id"] in wanted]
    out_file = "results_rerun.csv" if wanted else "results.csv"
    print(f"Running {len(questions)} questions\n")

    rows = []
    for i, q in enumerate(questions, 1):
        print(f"=== {q['id']} ({q['type']}) [{i}/{len(questions)}] ===")
        print(q["question"])
        start = time.time()
        answer = run_agent(q["question"])
        seconds = round(time.time() - start, 1)
        print(f"-> done in {seconds}s\n")

        rows.append(
            {
                "id": q["id"],
                "type": q["type"],
                "question": q["question"],
                "expected": q["expected"],
                "answer": answer,
                "seconds": seconds,
                "score": "",
                "notes": "",
            }
        )
        time.sleep(3)

    with open(out_file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {out_file}")


if __name__ == "__main__":
    main()