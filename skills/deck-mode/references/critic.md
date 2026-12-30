# Storyline critic

Lint proves the deck fits. It cannot prove the argument holds. The critic is a separate agent that reads the deck the way the audience will, without your reasoning.

## When

Twice. **First on the storyline, before any slide is built:** titles, one line of content per slide, the visual, and minutes per slide for a spoken deck. Changing a line of text is cheap there. **Then once after the gate passes,** for any deck of 2 or more slides or any document going to a leader, plus once after a large revision. Keep one gate round free for its findings. Skip it for one-slide edits and restyles (content is frozen there).

## What the critic gets, and nothing else

- The audience and the one decision or message, from `goal.json`.
- The titles in order: `scripts/extract_pptx.py --titles deck.pptx`. For a document, its headings.
- The full text in `content.md` from `scripts/extract_pptx.py`, for the vertical check only.
- The fixed constraints: house rules and brief requirements it must not suggest against (for example "every row keeps its source trace", "PIC exactly as in the source, never filled in", "at most 2 slides"). Without them the critic proposes fixes that break the brief.

Never send your storyline notes, your reasons, or the source files. The critic must judge what is on the page.

## Brief to send (fill the brackets)

```
Read ~/.claude/skills/deck-mode/worker.md before anything else.
You review a deck for [audience]. It must get them to [decision or message].
Titles in order:
[titles]
Full text per slide is in [path to content.md].
Fixed, do not suggest against: [constraints].
Score each question 0, 1 or 2 and quote the words that justify the score.
Then list at most 3 fixes, each naming the slide and the change. No praise. No rewrite of the whole deck.
1. Read alone, do the titles form one argument, each following from the one before?
2. Is the answer or the ask in the first slide or first paragraph?
3. Does each slide's body prove its own title and nothing else?
4. Is the decision, ask or next step stated with an owner and a date?
5. Would this audience understand every term without the speaker?
6. Is there any slide the argument does not need?
7. For each claim or promise: who would have to sign it? Name every line that is too big for the speaker's role.
8. Speaker notes: is there a sentence the speaker could not defend if someone asked "who says so?" or "since when?"
9. Do the minutes add up to the slot, and is any slide repeating its neighbour?
```

## Using the answer

- The critic's findings are warnings. They do not block the gate. You decide each one, and say in the reply which you applied and which you rejected and why.
- A 0 on question 1 or 2 is serious: fix the storyline before polishing anything else.
- Never ask the same critic to review its own suggested fix. A second review uses a fresh agent.
- If the critic and the user's brief disagree, the brief wins. Note the disagreement in the reply.
- A fix that breaks a fixed constraint means the constraint list was incomplete. Add it to the brief template for that format.

Found in the first test run: without the constraint line, the critic proposed dropping MoM source traces and naming a PIC the source left generic. Both break a house rule. A second run with the line kept both rules, put proposed dates in a column labeled as not from the source, and still flagged the same storyline gaps.
