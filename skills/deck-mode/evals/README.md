# Evals

Run these after changing the skill. Method from Anthropic's skill-creator: test the description and test the outputs.

**Trigger cases.** For each prompt in `evals.json` `trigger`, start a fresh session and check whether deck-mode loads. Every `should_trigger` prompt loads it. No `should_not_trigger` prompt does.

**Output cases.** For each case in `output`, give a fresh agent only the `prompt`, with deck-mode installed. Do not tell it that it is being tested. Then:

```bash
python3 evals/check_output.py <case-id> <the file it produced>
```

Compare against the previous version of the skill on the same prompts. A change that fails a case that used to pass is a regression.
