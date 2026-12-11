# WeanAge

Software for estimating weaning age from incremental dentine collagen δ15N, being extended for an MA thesis on Late Bronze Age cattle from Sicily. The design is in `docs/DESIGN.md` and the build plan in `docs/PLAN.md`. `docs/mockup.html` is the reference for the interface. Read all three before starting work.

## Git

* Never run `git commit`, `git push`, `git rebase`, `git reset` or anything else that changes history or a remote. The owner makes every commit.
* At the end of each task, stop, list the changed files, summarise the change and suggest a commit message.
* Never add a "Co-Authored-By" line or any other AI attribution to a commit message. Attribution goes in code comments, after the owner has checked with their professor.

## Sources and numbers

* Never invent a value, paper, author or citation. If a needed value is not in `DESIGN.md` or a source the owner has supplied, stop and ask.
* Label every literature value in a code comment as `# verified: <source>`, `# derived: <how>` or `# unverified: <source>`, and keep that status visible in the report.
* Do not summarise or rely on a paper you have not read in full. Say so instead.

## Code

* Python for the analysis engine. The interface is HTML, CSS and JavaScript and must match `mockup.html`.
* Prefer the simplest solution. One way to do each thing. One responsibility per function.
* Fail fast. Raise a clear error when an input is missing or invalid. No fallbacks and no silent defaults.
* Make minimal, targeted changes. Fix root causes, not symptoms. Debug with minimal, targeted logging.
* Write the failing test first, then the code.
* Read the existing WeanAge code before changing it. Where it conflicts with `DESIGN.md`, ask the owner rather than choosing.
* If you are unsure a function, method or library feature exists, check the documentation or ask. Never guess an API.

## Text the user sees

* No semicolons and no em dashes.
* Write "and", never "&", including in citations.
* Plain, specific wording. No helper text unless it changes what the user does.

## Working with the owner

* Ask a clarifying question when something is ambiguous rather than assuming.
* Tag claims that are not obvious as Certain, Likely or Guessing, and never present a guess as fact.
* Keep answers brief.
