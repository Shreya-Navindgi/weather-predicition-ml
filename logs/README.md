# logs/

Put `flow.sample.jsonl` here: the flow log from **one real run**, scrubbed (step E6).

1. Add `src/flowlog.py` calls at each step your `04-flows.md` names.
2. Run the program once through the main flow, and once for each error flow.
3. Copy `logs/flow.jsonl` to `logs/flow.sample.jsonl`. Replace any name with its ID, and cut it to the lines that show each flow (20–60 lines is plenty).
4. Run the checker with `--deny <your local names file>`.

Never commit `logs/flow.jsonl` itself. Add it to `.gitignore`.
