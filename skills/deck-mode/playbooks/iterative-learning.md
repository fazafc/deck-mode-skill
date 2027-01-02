# Iterative learning: test a skill before adopting it

Use this playbook to decide whether a new skill, instruction or workflow earns a place in Deck Mode. Use debrief to learn from an actual presented deck; use this playbook to test whether a proposed lesson improves future work.

## Run one small experiment

1. Pick one observable problem and one candidate change. A popular repository is a discovery signal, not evidence of impact. Read the source, license, required tools and permissions. Adapt the idea rather than importing an entire plugin. Do not execute third-party scripts or give them credentials as part of discovery.
2. Freeze the brief, source pack, model, audience, density mode, acceptance checks and review time budget. Use synthetic or approved public inputs for shared examples. Keep real work artifacts, private style, results and tokens outside this public repository.
3. Run the current skill and the candidate in fresh, independent runs with the same inputs and available tools. Change one thing at a time. Use the same rubric and, when practical, score without seeing the variant labels.
4. Verify in units: check the facts inventory, then the storyline, then the delivered artifact. Use the existing gate and inspect the actual render for a deck. When a task modifies a register or imports records, repeat the same input twice and verify the second pass creates no additional changes. If two fixes fail the same check, test the underlying assumption before trying another.
5. Record both runs separately. Count corrections and timed manual review; compare total cost divided by accepted outputs, including retries and review if priced. Mark missing data as not measured. Say what each metric includes and report case count. Do not call a change faster if the apparent saving only moved work to the reviewer.
6. Adopt only if there are no critical regressions and at least one meaningful measured improvement. Repeat on a fresh case before making a proposed change a default. Turn repeated, user-confirmed lessons into a scoped checklist, schema check or linter rule with a regression case; retain the previous version when evidence is inconclusive.

## Starter cases

| Case | Observable acceptance check |
|---|---|
| Meeting follow-up | An open item stays open. A missing owner, due date or source ID remains explicitly unconfirmed. Duplicate agenda labels do not erase separate actions from distinct meetings. |
| Executive deck | Each key number has a source or formula; recommendation and actual decision are separate; the final render is legible. |
| Workbook backing a deck | Formulas recalculate from changed inputs; blank or missing values are not silently converted to zero. For an import, identical re-import adds zero rows; transfers are not new expenses. |

Record: candidate and reference, baseline and candidate versions, case count, critical errors, gate/render result (when applicable), review minutes, cost per accepted output, and keep/revise/drop. These are trial fixtures and a method, not measured results.

## Sources and scope

- [Lauren Tan's Poteto Mode](https://github.com/cursor/plugins/blob/main/pstack/skills/poteto-mode/SKILL.md): small verifiable units, checking repeated operations, explaining measurements, and turning repeat lessons into structural checks.
- [Superpowers: verification before completion](https://github.com/obra/superpowers/blob/main/skills/verification-before-completion/SKILL.md): fresh evidence of completion; already reflected in Deck Mode's evidence gate.
- [Anthropic Skill Creator](https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md): paired baseline comparison.
- [Anthropic XLSX](https://github.com/anthropics/skills/blob/main/skills/xlsx/SKILL.md): recalculate and verify workbook formulas. This is a reference for workbook-specific work, not a Deck Mode dependency.

No external skill is installed by this playbook.
