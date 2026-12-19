### Brief: turn a rambling request into an optimal prompt

**You own the translation. Every fact the user said survives. Nothing the user did not say is added as fact.**

Use when the user's message is long, spoken-style, mixes languages, jumps between ideas, or says "jadikan prompt", "rapikan permintaanku", "optimize this prompt", "/deck-mode brief". Also run it silently as the first step of any big deck or research job, and show the result.

1. **Extract, don't interpret yet.** List every concrete item in the message, in the user's own words: names, numbers, dates, files, people, audiences, likes, dislikes, deadlines. Keep this list. It is the checklist for step 5.
2. **Find the real job.** One sentence: what artifact or answer, for whom, to do what. If the message holds two jobs, split them and say so. The user often names the topic but not the decision. Infer the decision from context (memory, earlier turns, the audience) and mark it as inferred.
3. **Sharpen.** Ask yourself the four sharpen questions from poteto's `sharpen` skill, and use the answers only where they make the task deeper, not bigger:
   - What would a top professional do here that the user did not ask for?
   - What raw material would they start from?
   - Which methods and tools would they use?
   - What, other than the model, would show the result is right?
4. **Write the prompt** in the template below. Short lines. No filler, no politeness, no "you are a world-class". Specific beats long: one exact constraint is worth ten adjectives.
5. **Check.** Every item from step 1 appears in the prompt, or is listed under "Dropped" with a reason. Every line of the prompt traces to something the user said, to memory, or is marked `[assumed]`.
6. **Show and act.** Show the user the prompt and the mapping table. If nothing is marked `[assumed]` that changes the outcome, proceed with the prompt in the same turn. If an assumption changes the outcome, ask at most 3 questions, each with your default.

## Template

```
GOAL: <one sentence: the artifact or answer, for whom, so that they can decide or do what>
CONTEXT: <2 to 4 lines the executor cannot know: who the audience is, what happened before, why now>
INPUTS: <files, links, notes, data, with paths>
TASK:
1. <verb-first step>
2. <...>
CONSTRAINTS: <must and must-not, each checkable: length, language, brand, slide limit, sources allowed, what not to change>
OUTPUT: <exact format: file type and path, sections, language, length>
DONE WHEN: <checkable criteria; for a deck or document these become goal.json>
ASSUMED: <each [assumed] item, with the default chosen>
```

Rules for the template:

- Language: write the prompt in English unless the user asks otherwise or the output must be in Indonesian. English is shorter for the model. The OUTPUT line still says which language the result is in.
- Keep the user's exact words for names, titles, numbers and quoted phrases. Translate everything else.
- A vague wish becomes a measurable constraint: "jangan terlalu panjang" becomes "at most 3 slides" or "under 200 words", marked `[assumed]` when the number is yours.
- Drop: repetition, thinking out loud, apologies, and options the user rejected in the same message. List anything else you drop.
- For a deck or document, DONE WHEN maps one to one onto `goal.json` keys, so the prompt and the gate agree.
- Every DONE WHEN line names how it is checked, and the check must really exist: a gate key, a lint rule id, a count, or "the critic scores question N at 2". Never credit a tool with a check it does not do. A criterion no tool checks (for example "no jargon") is written as a critic or human check.
- Keep the prompt block under 250 words. If it runs longer, the inputs belong in a file the prompt points to.
- For a prompt meant for another tool or model (ChatGPT, Gemini, an image model), keep it self-contained: no references to this conversation, memory or local paths unless that tool can read them.

## Mapping table to show the user

| You said | In the prompt |
|---|---|
| "<short quote>" | GOAL / CONSTRAINT / ... line |
| "<quote>" | Dropped: <reason> |

**Reply:** the prompt in a code block, the mapping table, the assumptions, then either "Running it now" or the questions.
