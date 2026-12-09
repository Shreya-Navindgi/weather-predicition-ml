# Review checklist

<!-- The reviewer (another grad, never yourself) fills this in and pastes it into the PR as a review comment.
     Mark each row ok or redo. For every redo, say what to change. -->

Dossier: `...`   Author: `g_`   Reviewer: `g_`   Round: `1`   Date: `YYYY-MM-DD`

| Req | Check | How | ok / redo | Note |
|---|---|---|---|---|
| R1 | The problem is framed | Users, need, rules, 2–3 measurable success criteria, non-goals. Could you test each criterion? | | |
| R2 | The block view is honest | Open the code. Does the as-is describe what it really does? Is the to-be labelled as a target? | | |
| R3 | Every block is specified | Pick 2 block docs. Do the steps match the code at the lines given? | | |
| R4 | Every arrow is a contract | Pick 2 contracts. Is the example realistic? Does the named test exist and check the shape? | | |
| R5 | The flows are traced | Main flow + 2 error flows drawn; each step names an event | | |
| R6 | The log replays the architecture | Pick **3 random lines** in `flow.sample.jsonl`. Does each event appear in its block's doc, at that step? Filter one trace: does it read as a flow? | | |
| R7 | The source explains itself | Follow the README's run steps on your laptop. Do comments say *why* for the magic numbers? Do they tag block IDs? | | |
| R8 | The findings are recorded | At least 3, each with file:line. Open one: is it real? | | |
| R9 | It's safe | No real names, photos, voice, datasets, secrets or employer code. Where did the project come from? | | |
| R10 | The author can tell it | (Friday review, scored by the mentor) | — | |

**Checker output** (paste the last 14 lines of `dossier_check.py`):

```text
...
```

**One thing I learned from this dossier:** ...
