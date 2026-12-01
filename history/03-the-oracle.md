# 3. The oracle: grading any controller (2026-11-22 to 24)

**Covers:** open-crank v0.2.1, "Acceptance suite over the bus", and open-tick v0.2, "Oracle". **Before:** [2. A board on the bus](02-board-on-the-bus.md). **Next:** [4. Automation and verdicts](04-automation-and-verdicts.md). The ideas are explained in [The oracle](../concepts/oracle-and-criteria.md); this chapter is how they were reached.

## The problem

open-crank's closed-loop tests checked the reference controller's **internal state** (`mc.state`, `mc.fault`). That is useless for anyone else's firmware: a student's controller on another board has no `mc.state` to read. The project's promise, "bring your own firmware", needed a way to grade **any** controller with no access to its insides.

## Five decisions in one night (2026-11-22)

1. **The runner is written in C, on open-tick's host layer, inside open-crank.** A Python runner would have been quicker to write. But the plan was to move the oracle into open-tick once proven, as the runtime moved in v0.1, and a C runner moves without a rewrite.
2. **open-tick never depends on anyone**, under any circumstance: not on open-crank, not on J1939. The maintainer made it a principle, and CMake guards it: the oracle links only `opentick::core`, so an open-crank include does not even compile.
3. **Criteria are data, not code.** There is one file per scenario, and conditions name **bus observables**, never raw bytes. The application supplies a table that decodes frames into observables. One C function per scenario was the rejected alternative: simpler at first, but it would tie the oracle to open-crank forever.
4. **The oracle looks only at frames the DUT sent** (source `0x27`), and times reactions from the **scenario's** events. The engine's frames are never graded: they are what the simulated engine says, not what the device did. The consequence was written down so nobody expects more: the suite grades the reaction, not the reason.
5. **The full version of "a broken controller must fail".** The ROADMAP required one broken controller. Instead, six mutants, one per safety behaviour, run in CI, and each must be killed by the criterion expected to kill it. **A survivor is a question, not an automatic new criterion:** it is accepted only with a written reason, like a MISRA deviation.

**Why so much effort on the mutants:** an oracle that sees nothing passes the reference too. An invariant over zero TSC1 frames always holds.

## The criteria, and the arguments behind them (2026-11-23)

- **Silence counts as releasing.** The simulated engine drops a TSC1 older than 200 ms, and the pump takes an old command as zero, so a "fail-silent" controller is correct and must pass. **The suite grades the safe outcome, not the reference's style.**
- **Latching is required (L1).** After a fault, a controller must not take the override again before the operator's fault reset. No automatic restart after a fault is the usual practice for machinery.
- **No slew is an accepted survivor.** The reference ramps at 500 rpm/s, but that is a parameter, not a bus requirement.
- **Every window has a reason for its length.** E2 is 300 ms: the 200 ms EEC1 timeout plus margin. H2 is 100 ms: OC_OPERATOR every 20 ms, plus a step, plus margin. The full table, with every reason, is in [docs/acceptance.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/acceptance.md).
- **A late run is INVALID (exit 3)**, neither a pass nor a fail.

## What broke

**A mutant survived that should not have.** The design had been checked first in a scratch harness that used the controller's internal state as a stand-in for the bus. With the real oracle, the mutant "override kept outside RUN" survived ([#21](https://github.com/Open-Heavy-Machinery/open-crank/pull/21)):

- it sent TSC1 in speed-control mode with the requested speed "not available";
- the first definition, "released = not in speed control with a valid speed", counted that as released;
- the simulated engine ignored it too;
- what a real engine does with such a frame is undefined.

Five of six mutants had been reported killed; with the real code it was four. **"Released" was redefined as override mode `00` or silence**, which is unambiguous and is what the bus contract says the reference does. A new observable, `tsc1_override`, followed. Lesson: **check a design against the real code before calling it checked**.

**Mutants on `vcan` were too slow and not deterministic.** The first plan ran each mutant as a separate process on a virtual bus, about 13 minutes. Moving them in memory ([#22](https://github.com/Open-Heavy-Machinery/open-crank/pull/22)) took 0.08 s for 42 runs. Every mutant now runs every scenario, and a kill counts only if it comes from the expected criteria.

**G1 had no teeth.** "The requested speed never exceeds high idle" held in every scenario, but no scenario ever asked for more than 2100 rpm, so no mutant could fail it. A new scenario (`target_above_high_idle`, the operator asks for 2500 rpm) and a new mutant (target not clamped) gave it teeth ([#23](https://github.com/Open-Heavy-Machinery/open-crank/pull/23)).

## On the board, and the move to open-tick

- **v0.2.1 on the board:** seven of seven scenarios passed on the NUCLEO, 0 late steps. Reaction times equalled those on `vcan`, except two in `hoist_step` that were one 10 ms step later: the unsynchronised clocks of chapter 2 again. **Tag `v0.2.1`, 2026-11-23** ([#24](https://github.com/Open-Heavy-Machinery/open-crank/pull/24)), with the board's reports attached to the release.
- **open-tick v0.2: the oracle moves into `core/`** ([open-tick #8](https://github.com/Open-Heavy-Machinery/open-tick/pull/8), [open-crank #26](https://github.com/Open-Heavy-Machinery/open-crank/pull/26)). Before the move, the code was checked: it used only ISO C headers and no heap, so it met `core/`'s rules as it was.
  - **Time in `OtkNs`, not milliseconds.** A literal move in ms would have been cheaper, but it would have been the only ms API in `core/`, due to break when v0.4's bridges brought ns timestamps.
  - **The criteria format became an open-tick contract** ([criteria-format.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/criteria-format.md)).
  - **`otk-flywheel` became the second user**, with its own observable and three criteria. That proved the oracle is not a J1939 tool.
  - **The exit criterion:** open-crank's seven reports and the mutant script's output had to be **byte-identical** before and after the move. They were. Tag `v0.2.0`, 2026-11-23.
- **One slip:** open-crank's PR was merged before the tag existed, so its submodule pointed at a branch commit rather than the tag. It was harmless (same tree) and fixed by a one-line re-pin ([#27](https://github.com/Open-Heavy-Machinery/open-crank/pull/27)). A lasting rule came from it: **pin a submodule to a tag before ready**.

## Check yourself

<details markdown="1"><summary>1. Why must a fail-silent controller pass the suite?</summary>

Because silence has the same effect as releasing: the engine drops a TSC1 older than 200 ms and the pump takes an old command as zero. The suite grades the safe outcome, not the reference's style.
</details>

<details markdown="1"><summary>2. How did the "override kept outside RUN" mutant survive, and what changed?</summary>

It sent speed-control mode with no valid speed, which the first "released" definition accepted. "Released" became override mode `00` or silence, with a new observable `tsc1_override`.
</details>

<details markdown="1"><summary>3. Why did the mutants move from `vcan` into memory?</summary>

On `vcan` they were slow (about 13 minutes) and not deterministic: jitter could kill a mutant for the wrong reason. In memory, 42 runs took 0.08 s, the same every time. The bus path stays covered by the reference running on `vcan` and on the board.
</details>

<details markdown="1"><summary>4. What proved that moving the oracle to open-tick changed nothing?</summary>

open-crank's seven acceptance reports and the mutant script's output, byte-identical before and after the move, plus the same verdicts and reaction times on `vcan` in CI.
</details>

**Sources:** open-crank [docs/acceptance.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/acceptance.md), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/CHANGELOG.md) (v0.2.1); open-tick [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/ROADMAP.md) (v0.2), [docs/open-crank-integration.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/open-crank-integration.md); open-crank #21–#27, open-tick #8; the project's decision log, 2026-11-22 to 24.
