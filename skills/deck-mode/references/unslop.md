# Unslop for decks and documents

Rule numbers match poteto's `unslop` skill where the rule carries over. `scripts/prose_lint.py` checks the rules marked [lint].

3. No trailing "-ing" phrase that adds no fact ("..., ensuring alignment"). Indonesian: no trailing "sehingga mendorong...", "guna memastikan..." with no fact. [lint, partial]
5. No vague attributions ("experts believe", "banyak pihak menilai"). Name the source or delete.
7. No AI vocabulary. EN: additionally, crucial, delve, enhance, foster, landscape, pivotal, showcase, testament, underscore, vibrant, seamless, robust, leverage, unlock, empower, holistic, synergy, game-changer. ID: krusial, holistik, sinergi, komprehensif, signifikan (without a number), lanskap, ekosistem (as filler), memainkan peran penting, menjadi kunci, di era digital, tidak dapat dipungkiri, perlu dicatat bahwa. [lint]
8. Say "is" or "has". Not "serves as", "stands as", "boasts". ID: "adalah"/"punya", not "hadir sebagai", "berperan sebagai". [lint]
9. No "not just X, but Y". ID: no "tidak hanya X, tetapi juga Y". [lint]
10. Don't force ideas into threes. Group by what the content has.
11. One name per thing. Pick one term per entity and repeat it. Do not alternate "Holding", "HoldCo", "induk".
13. No em dashes or en dashes as punctuation. Use a period or a comma. Ranges in numbers ("9–13 Nov") are allowed. [lint]
14. A colon goes before a list or an example, never mid-sentence as a connector.
16. No bold label that restates its line ("**Performance:** Performance improved").
17. Sentence case for titles and headings unless the brand says otherwise.
18. No decorative emoji. Status symbols (✓ ● ▲) are allowed when a legend explains them. [lint]
20. No chatbot phrases in the artifact: "I hope this helps", "here is your deck", "semoga bermanfaat". [lint]
23. Cut filler: "in order to" is "to". "dalam rangka" is usually "untuk". [lint]
25. No generic closing slide or paragraph ("Together we can achieve more", "Mari bersama wujudkan"). End with the ask, the decision, or next steps with owners and dates. [lint]
27. Say what it does with a number. Cut any sentence that could appear unchanged in another company's deck.
30. No intensifier adverbs ("significantly", "sangat", "secara signifikan") without a number. [lint]
31. Plain word: "use", not "utilize" or "leverage". ID: "pakai"/"gunakan", not "mendayagunakan". [lint]

Deck-specific additions:

D1. No workflow metadata on a slide: "Option A", "Draft v2", "TODO", "lorem ipsum", "[insert", "placeholder", template names. [lint]
D2. Titles are sentences with a verb. A one-word or two-word title other than "Agenda" or "Appendix" is a topic title. [lint]
D3. Abbreviations defined once, on first use, or in a footer glossary.
