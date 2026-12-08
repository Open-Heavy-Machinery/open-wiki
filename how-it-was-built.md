# How it was built: a maintainer and an agent

Open Heavy Machinery was built in eleven days, 2026-11-18 to 28, by one maintainer working with an AI coding agent: Claude, mostly as Claude Code in an editor. In that time the five public repositories merged 117 pull requests (open-crank 55, open-tick 30, open-rig 4, the website 16, the organisation profile 12) and published releases up to v0.4.0, with Level 2 running on a real board.

This page says how that worked, what kept it honest, and what it cost. It describes the practice, not a product. The working documents themselves are kept privately by the maintainer.

## Who does what

| | The maintainer | The agent |
|---|---|---|
| decides | every design choice, every scope change, what is next | nothing; it proposes, always with a recommendation first |
| writes | when they choose to; the early board code was theirs | the code, tests, docs, board firmware in `platforms/stm32g4/`, measurement scripts |
| touches `portable/` (the firmware logic) | yes | only with the maintainer's explicit yes for that change, stated in the pull request |
| pull requests | **merges** them | opens them as drafts, and marks them ready when they meet a checklist |
| tags | **puts** them | gives the maintainer the exact command to copy |
| hardware | plugs, wires, brings the CAN interface up (`sudo`) | programs and tests the boards through scripts, when allowed |

Early on, a second Claude in a chat window planned and reviewed while the editor agent executed. Later most of the work ran in the editor alone. Reports to the maintainer are in Spanish; everything in the repositories is in English.

## The loop

1. **A written instruction.** Each piece of work starts as an instruction that stands on its own:
   - its "why";
   - the exact files;
   - the checks to run;
   - when to stop and ask.

   It runs only when the maintainer says so. Before an instruction is written, every claim in it is checked against the code, because **designs approved in the abstract kept needing changes once read against the code** (chapters [3](history/03-the-oracle.md) and [6](history/06-the-bus-view.md) have examples).
2. **Questions before building, with a recommendation.** Where a design leaves a choice open, the agent asks, with the options and its recommendation first, rather than discovering the answer in review. The Level 2 design was seventeen such questions in one session ([chapter 8](history/08-level-2.md)).
3. **One pull request per piece of work, opened as a draft.** It moves to "ready" only when:
   - CI is green on its **last** commit;
   - every check the instruction asked for has been run, including the board when it applies;
   - a comment titled **"Why this is ready to merge"** says what it meets, with links to the runs and the evidence, what risks remain, and what is left out on purpose.

   After "ready", no more commits; a needed change sends it back to draft with a reason.
4. **The maintainer merges.** The agent never merges, never pushes to `main`, and never rewrites published history.
5. **A session close.** At the end of a working session, the private record is brought up to date in one pass:
   - the state of every repository, checked with `git` and the GitHub API, not from memory;
   - the decisions taken and why;
   - the findings;
   - the next instruction, written in full.

   A new session, with no memory of the conversation, starts from those documents.

## What kept it honest

These are the rules that mattered most. Each one exists because something went wrong without it.

- **"Compiles" is not "works".** A build proves only that the code links. "Works" means the board on the bus against the simulator.
- **No claim stronger than the code.** What does not exist is marked *(planned)*, in every README, CHANGELOG and web page. Releases were reread for sentences that said more than the code did.
- **Every number from its source.**
  - A figure in a document is read from the file or run it describes, at the time it is written (F-7).
  - A commit hash is copied from live `git` output (F-43).
  - A figure that depends on the compiler is CI's, not a laptop's.
- **Evidence or it did not happen.** Board runs leave their files and checksums in the repository's `docs/measurements/` or in a release, with the commit and the USB topology. Public evidence is scrubbed of local paths, user names and device serial numbers.
- **Tests that can fail.** Mutation checks in CI, mutants for the acceptance suite, byte-for-byte trace comparison on every pull request, and planted errors to show that a new check bites.
- **Ideas are not instructions.** Ideas live in a separate sandbox and never become work, code or requirements until the maintainer promotes one into a decision.
- **Facts live in one place.** State, decisions, how-to and findings each have one document, and the others link to it. The same rule shapes this wiki: it explains and links, and the repositories specify.

## The agent's own mistakes

The [findings](findings/README.md) mark which mistakes were the project's own, most of them the agent's; their catalogue keeps the count. They are listed here because the way they were handled is part of the method. **Each one became a written rule or a check, the same day**:

| Slip | Rule it produced |
|---|---|
| a commit pushed to a pull request after it had been merged; it never reached `main` (F-8) | check that a pull request is still open before every push |
| a `Co-Authored-By` trailer, suggested by the tooling, against the project's attribution rule (F-6) | one trailer only, `Assisted by: Claude <model>`; compare with the last commits before committing |
| a board script run on the PC that has no board (F-20) | board scripts run only on the bench PC |
| a hand-made mutation left in an untracked file (F-35) | never mutate the working tree; use a scratch copy |
| a pull request heading in Spanish (F-38) | pull request text entirely in English |
| a commit hash cited that never existed (F-43) | hashes copied from live `git` output only |
| a pin table kept only in scratch notes that get emptied (F-44) | anything a later step needs goes into the permanent record when it is made |
| a design bound reasoned for the typical case (F-50) | every bound gets a worst-case test before it is called met |
| measuring while the PC compiled (F-30) | nothing else runs during a timing measurement |

A pattern runs through them. The agent is fast and fluent, and its typical failure is a **confident statement that was not checked**: a number from memory, a hash that looked right, a bound that seemed obvious. Almost every rule above replaces "remember" or "assume" with "look it up now".

## What it cost

Speed has a price. 117 pull requests in eleven days is more than one person can absorb while also deciding everything. The maintainer made every decision, but the *understanding* behind many of them stayed in the conversations and the private logs: why H is 16, why "released" means mode `00`, why the delay is 31.2 ms.

**This wiki exists to pay that debt.** It was written after v0.4.0 from the decision log, the findings and the public record, so that the reasons live somewhere a person, not only an agent's session, can read them.

## Check yourself

<details markdown="1"><summary>1. Who decides, who merges and who puts tags?</summary>

The maintainer decides everything, merges every pull request and puts every tag. The agent proposes with a recommendation, writes, opens pull requests as drafts, marks them ready under a checklist, and gives the exact tag command.
</details>

<details markdown="1"><summary>2. What must be true before the agent marks a pull request ready?</summary>

CI green on the last commit, every check of the instruction run (the board included when it applies), and a "Why this is ready to merge" comment with what it meets, the evidence, the remaining risks and what is left out. No commits after ready.
</details>

<details markdown="1"><summary>3. What is the common thread in the agent's own mistakes, and the common fix?</summary>

Confident statements that were not checked: numbers, hashes or bounds from memory or intuition. The fix is always to read the value from its source at the moment it is written, or to test the worst case.
</details>

<details markdown="1"><summary>4. Why can an idea not turn directly into code?</summary>

Ideas live in a sandbox that is never read as state or requirements. An idea becomes work only when the maintainer promotes it into a decision, and then it arrives as a written instruction.
</details>

**Sources:** the public pull requests of the five repositories (counted with `gh pr list --state merged` on 2026-12-01) and their "Why this is ready to merge" comments; the [findings catalogue](findings/README.md); the project's private working documents, kept by the maintainer.
