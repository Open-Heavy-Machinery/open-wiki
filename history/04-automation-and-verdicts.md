# 4. Automation and verdicts (2026-11-24 and 25)

**Covers:** open-crank v0.2.2, "Board automation"; open-tick v0.2.1, "Verdict files"; open-rig v0.2. **Before:** [3. The oracle](03-the-oracle.md). **Next:** [5. Faults and safety](05-faults-and-safety.md).

## The problem

After v0.2.1, testing the board still took a person:

- open STM32CubeIDE and build;
- press a button to flash;
- reset the board by hand before each of seven scenarios;
- read seven text reports.

Nobody else could easily check that their bench matched the reference. And the firmware itself was never built by CI, so a change could break the board without anyone noticing.

## v0.2.2: the board without anyone pressing a button

The milestone was inserted before v0.3. Its exit criteria:

1. The firmware **builds in CI from the repository alone.** CMake, a pinned `arm-none-eabi-gcc`, ST's CMSIS and HAL **fetched at pinned tags, never copied in**, and no CubeMX-generated code ([#28](https://github.com/Open-Heavy-Machinery/open-crank/pull/28)). ST's code is copyrighted, and generated code is not something to review.
2. **One command** builds, flashes, checks that the board runs this exact build, and runs every scenario with a software reset before each.
3. The CubeIDE path stays for beginners, and says that tests do not use it.

**A decision about who writes board code.** Until then, code that runs on the microcontroller had been the maintainer's alone. To build it in CI and automate it, the agent now writes everything in `platforms/stm32g4/`: start-up, clock, FDCAN, linker script, CMake. `portable/` still needs the maintainer's yes.

**The flash tool is OpenOCD,** through the NUCLEO's on-board ST-LINK. The reset is a system reset over SWD, with no wire to add.

**No self-hosted runner with the board.** Real HIL in CI was considered and rejected: on a public repository, a pull request from a fork would run its code on the maintainer's machine.

## `bench.sh`: "is my bench right?"

The maintainer wanted a standard check that **any user** could run to compare their physical setup with the reference, and watch the demo run. `tools/board/bench.sh` ([#29](https://github.com/Open-Heavy-Machinery/open-crank/pull/29)):

1. checks the PC, and that the CAN interface is up;
2. builds from the current commit;
3. programs an echo firmware and measures the round trip: 1000 requests, 0 lost, p99 ≤ 5 ms, which checks the wiring, termination, adapter and bit rate;
4. programs the demo with OpenOCD's verify, which proves the board runs exactly this build;
5. for each scenario: reset, wait for the first TSC1, run the acceptance suite;
6. writes `report.md` against the reference bench. Exit 0 is **BENCH OK**.

The first run on the reference bench gave BENCH OK in 2 min 19 s. A planted negative check (lost echoes, a late reaction, a silent board) was reported and exited 1.

**One exit criterion was wrong as written.** "Reaction times equal to v0.2.1's board run" failed by exactly one 10 ms step on several scenarios. The phase between the board's tick and the bench's moves results by one step from run to run, and v0.2.1's own board run had already differed from `vcan` that way. The criterion became **"within one 10 ms step"**.

**A process accident that became a rule.** The second step was pushed to #28 after #28 had already been merged. The commit never reached `main`, and was redone as #29. From then on: **check that a pull request is still open before every push.** The same day the PR workflow changed: the agent opens pull requests as drafts and marks them ready itself, after green CI on the last commit, every check of the instruction, and a written "Why this is ready to merge". Merging stays the maintainer's.

Tag **`v0.2.2`**, 2026-11-24, released with the bench's 18 report files ([#30](https://github.com/Open-Heavy-Machinery/open-crank/pull/30)). Then `bench.sh` learned to mask the serial numbers of the ST-LINK and the adapter in its reports by default ([#31](https://github.com/Open-Heavy-Machinery/open-crank/pull/31)): public evidence carries no device identity.

## Verdict files: seeing a failure on the plot

The next milestone, v0.3, would inject faults that make criteria fail on purpose. Debugging those from a text report means reading "first violation at 8.30 s" and imagining the plot. So, before v0.3:

- **open-tick v0.2.1** writes the oracle's verdicts as a CSV, one row per criterion ([open-tick #10](https://github.com/Open-Heavy-Machinery/open-tick/pull/10), [verdict-format.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/verdict-format.md));
- **open-rig v0.2** draws them over the trace ([open-rig #2](https://github.com/Open-Heavy-Machinery/open-rig/pull/2)): windows shaded green or red, the event, the end of the reaction, the first violation;
- **open-crank** writes them from both runners and from `bench.sh` ([#32](https://github.com/Open-Heavy-Machinery/open-crank/pull/32)).

**Why a separate file, and why CSV.** The trace format stays unchanged, and any reader can open the file. It is written from the same oracle state as the text report, so the two **can never disagree**: a test checks every row against the report.

## Check yourself

<details markdown="1"><summary>1. Why are ST's HAL and CMSIS downloaded at build time instead of committed?</summary>

They are ST's copyrighted code, and the repository must not carry it. Fetching them at pinned tags keeps the build reproducible without copying them in. CubeMX-generated code is excluded for the same reason, and because it is not reviewable.
</details>

<details markdown="1"><summary>2. Why was "reaction times equal to the previous board run" changed to "within one 10 ms step"?</summary>

The board's and the bench's 10 ms ticks are not synchronised, so a reaction can land one step earlier or later from run to run. Equality was too strict to be meaningful.
</details>

<details markdown="1"><summary>3. Why is there no CI runner with the board attached?</summary>

On a public repository, a pull request from a fork would run arbitrary code on the maintainer's machine.
</details>

<details markdown="1"><summary>4. What guarantees that a verdict file agrees with the text report?</summary>

Both are written from the same oracle state, and open-tick's tests compare them row by row for every status and reaction state.
</details>

**Sources:** open-crank [platforms/stm32g4/README.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/platforms/stm32g4/README.md) ("The bench check"), [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/ROADMAP.md) (v0.2.2); open-tick [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/ROADMAP.md) (v0.2.1); open-crank #28–#32, open-tick #10, open-rig #2; the project's decision log, 2026-11-24.
