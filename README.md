# Research-Agent

A small LLM agent that answers research questions by searching and reading Wikipedia, plus an evaluation harness that measures how often it is right, and how it fails.

## What it does

1. You ask a question.
2. The model (`openai/gpt-oss-120b` on Groq's free API) decides which tool to call.
3. It uses `search` to find Wikipedia articles and `read_page` to read one.
4. It loops (up to 8 steps), then answers in a few sentences with source URLs.
5. If it cannot find the answer, it is instructed to say so instead of guessing.

The tool loop is written by hand with no agent framework. Rate-limit errors are retried automatically, and on the last step the agent is forced to give a final answer.

## Evaluation

- **20 questions**, each with an answer key written before running the agent and checked against web sources.
- Question types: 4 easy, 4 medium, 2 unanswerable (made-up items), 10 hard (multi-step, comparisons, false premises, time-sensitive).
- Scored by hand: 1 = correct, 0.5 = partly correct, 0 = wrong. For unanswerable questions, 1 means the agent admitted it could not find the answer.

| Type | Score |
|---|---|
| Easy | 4.0 / 4 |
| Medium | 3.5 / 4 |
| Unanswerable | 2.0 / 2 |
| Hard | 9.0 / 10 |
| **Overall** | **18.5 / 20 (92.5%)** |

Raw outputs are in `results_scored.csv`; earlier runs are kept as `results_v1_baseline.csv` and `results_v2.csv`.

## What went wrong (and what I learned)

**Infrastructure failures looked like wrong answers.** In my first run only 5 of 10 questions produced a real answer. The rest failed on the free tier's per-minute token limit, one oversized request, and the model calling a tool that doesn't exist. Adding retries, shorter page reads and a stricter system prompt fixed most of it. I kept the baseline file so the difference is visible. Those failures are not counted as wrong answers in the scores above.

**Agent failure modes found in the hard set:**
- **Accepts false premises.** Asked "In which year did Google discontinue TensorFlow?", it answered "December 2026" even though TensorFlow was moved to maintenance mode, not discontinued (score 0.5).
- **No staleness caveat.** Asked for the latest stable Python version, it gave the right major version but did not warn that its source might be out of date (score 0.5).
- **Incomplete coverage.** On "main techniques for reducing hallucinations" it missed prompting-based methods from the answer key (score 0.5).

On unanswerable questions about made-up items, it correctly said it could not find anything.

## After a prompt fix

I added two rules to the system prompt: check a question's premise before answering, and add a "may be out of date" caveat for latest/current-version questions. Re-running the three affected questions (`results_fix1.csv`):

| Question | Before | After |
|---|---|---|
| Q14 (latest Python version) | 0.5 | 1 |
| Q18 (false premise: "discontinued" TensorFlow) | 0.5 | 1 |
| Q9 (made-up model, regression check) | 1 | 1 |

Overall score on the same 20 questions: 18.5/20 to 19.5/20. Caveat: I wrote the fix after seeing these failures and re-tested on the same questions, so this shows the failures are addressable, not that the agent now handles false premises in general. Fresh questions would be needed to check that.
## Limitations

- Searches Wikipedia only.
- 20 questions, one person scoring, so the percentages are rough.
- The test set is mostly answerable from one or two popular pages, so 92.5% shows the agent works, not that it is excellent.
- Runs on a free API tier with daily request limits, which shaped how the evaluation was run.
- Speed numbers in the CSV files include rate-limit waits and should not be read as real latency.

## Run it

```
pip install requests python-dotenv openai
```

Create a `.env` file with your Groq key:

```
GROQ_API_KEY=your_key_here
```

```
python agent.py                 # ask the built-in sample question
python run_eval.py              # run all questions in questions.md
python run_eval.py Q8 Q9 Q10    # re-run specific questions
python score_report.py          # combine hand scores from scores.csv
```

## Files

- `agent.py`: the agent loop and its two tools
- `run_eval.py`: runs the questions and saves answers to CSV
- `questions.md`: questions and answer keys
- `scores.csv`: my hand scores
- `score_report.py`: accuracy by question type
- `merge_results.py`, `merge_hard.py`: combine result files from separate runs
- `results_*.csv`: raw outputs from each run

## Next steps

- Add a self-check step that verifies each claim against the page it read.
- Add a rule to push back on false premises.
- Expand to 50+ questions and a second scorer.