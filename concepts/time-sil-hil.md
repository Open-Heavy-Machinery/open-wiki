# Time, SIL and HIL

The most important design decision in the whole project concerns time: **simulated time is a number the machine owns, and nothing in the simulation ever reads a clock.** Everything else here follows from it.

## Words first

- **Plant:** physics only. open-crank's plant is two equations (crankshaft speed and turbo boost) stepped forward by `plant_step(state, params, inputs, dt)`. It has no clock, no I/O and makes no decisions.
- **Machine** (open-crank calls it the **bench**): the plant plus everything around it that the device under test sees, such as the simulated engine ECU, the hydraulic pump and the operator panel.
- **DUT (device under test):** the firmware being developed. It is never part of open-tick, even when it is open-crank's own reference firmware.
- **Step:** one fixed advance of simulated time. The application chooses it: open-crank steps every **10 ms** at Level 1 and every **1 ms** at Level 2. `otk-flywheel` steps every 10 ms.
- **SIL (software in the loop):** the DUT is software on the same computer, or on a virtual bus.
- **HIL (hardware in the loop):** the DUT is real silicon, a microcontroller board, wired to something that plays the machine.

## One clock, owned by the machine

open-tick keeps simulated time as an integer count of nanoseconds (`OtkNs`, a `uint64_t`; 2⁶⁴ ns is about 584 years, so it never wraps). The machine advances it one step at a time. Nothing in `core/` reads the wall clock.

**Why.** In open-crank's first prototype, the 10 ms step was glued to the wall clock inside `main()`, which caused two problems:

- CI was slow: a 25-second scenario took 25 seconds.
- An emulator could not drive it. Co-simulating with Renode means "advance by N, then exchange frames", not "wait until T".

With a step function that never reads time, every way of running becomes a short loop around the same code. A 25-second scenario then runs in milliseconds in CI, and in exactly 25 seconds against a board.

**Why nanoseconds, when open-crank thinks in milliseconds?** The bridges timestamp edges in tens of nanoseconds; the Tang Nano 20K ticks every 37.037 ns. Choosing the unit in open-tick v0.1 meant that the scenario format and the player did not have to change when the FPGA arrived in v0.4. open-crank's firmware keeps its `uint32_t` milliseconds and converts at the boundary.

## Four drivers: who decides how fast time passes

| Driver | Who sets the pace | Same result every time? | Used for |
|---|---|---|---|
| **free-run** | the CPU, as fast as it can | yes, bit for bit | unit tests, CI, `open-crank-run` |
| **paced** | the host's wall clock: one step per 10 ms (soft real time) | no | a controller on `vcan` or a board on a real CAN bus (`open-crank-sil`) |
| **virtual** | an emulator, in lockstep | yes | *(planned, Track R: Renode)* |
| **hard** | the FPGA bridge's 27 MHz oscillator | no: **measured instead** | a board on the pins (Level 2, `open-crank-hil`) |

**Determinism is promised only where it can be kept.** Free-run is bit-identical, and open-crank's CI uses it to compare every scenario's trace byte for byte against the base branch of each pull request. A pull request that changes behaviour on purpose must carry the `behaviour-change` label. With real silicon in the loop nothing is bit-identical, so the hard driver **measures** its jitter and latency and writes them into a budget file next to the trace.

**Exactly one clock is authoritative in any run.** In a paced run it is the PC's. In a hard run it is the bridge's. The PC's clock is then mapped onto the bridge's, and the mapping's error is measured and published (see [The bridge](the-bridge.md)).

## INVALID: a run that cannot be trusted

A paced run on a busy machine can miss a step's deadline. Such a run gets no verdict: `open-crank-accept` exits with **3, INVALID**, not with a pass or a fail, because a controller graded on late steps was not graded on the scenario it was given.

- In CI, `accept_vcan.sh` runs an INVALID scenario once more, after a CI runner's slow step once made `main` look broken.
- A FAIL is never rerun: a failure is a verdict.

## The ladder from laptop to board

The same controller source climbs four rungs without changing:

1. **In memory** (`open-crank-run`): bench and controller in one process, joined by two queues of 32 frames. Every frame goes through the real encoders; only the socket is missing.
2. **On `vcan`** (`open-crank-sil` + `open-crank-mc`): two processes on a virtual bus, paced by the wall clock.
3. **On a real bus** (`open-crank-sil` + the NUCLEO board, through a USB-CAN adapter): the same paced run. Only the bus changes, so no new driver is needed.
4. **On the pins** (`open-crank-hil` + the NUCLEO as the engine ECU + the Tang Nano 20K): the hard driver, Level 2.

The rule that makes this possible is enforced by open-crank's zones:

- `portable/` (the code that goes to firmware) may include only `<stdint.h>`, `<stdbool.h>` and `<stddef.h>`, and uses `float`, not `double`;
- `tools/check_portable.sh` builds it for a Cortex-M4F and fails on any other dependency.

**Why that rule exists.** In the first prototype, the "reference firmware" was a Linux process that had picked up `printf`, sockets and `double`. It could not have run on a board.

## Level 1 and Level 2, as a timing problem

At **Level 1** the DUT talks in CAN frames, with tolerances in milliseconds. A PC behind a USB-CAN adapter can carry them: its round trip was measured at a p99 of 1.949 ms in v0.2. A host-paced run with ±30 ms tolerances against the simulator was enough to show the board behaves like the SIL.

At **Level 2** the DUT expects an edge within microseconds. A 60−2 wheel at 2400 rpm gives a tooth every 417 µs, and the start of injection must land within a fraction of a degree. A PC behind USB cannot do that, so the timing moves into an FPGA, and the PC computes the plant **ahead** of it. How far ahead, and what that costs, is the subject of [The bridge](the-bridge.md).

## Check yourself

<details markdown="1"><summary>1. Why can a 25-second scenario finish in milliseconds in CI but take 25 seconds against a board?</summary>

Simulated time is owned by the machine and advanced step by step. The free-run driver steps as fast as the CPU allows; the paced driver waits for the wall clock between steps. The machine's code is the same in both.
</details>

<details markdown="1"><summary>2. Which driver gives bit-identical results, and what does the project use that for?</summary>

Free-run (and the planned virtual driver). CI compares every scenario's trace byte for byte against the pull request's base branch, so a refactor that changes behaviour fails unless it is labelled `behaviour-change`.
</details>

<details markdown="1"><summary>3. What does exit code 3 mean, and why is it not a failure?</summary>

INVALID: the run had late steps, so the controller was not graded on the scenario as written. CI reruns it once. A FAIL is a verdict and is never rerun.
</details>

<details markdown="1"><summary>4. In a hard run, whose clock is authoritative?</summary>

The FPGA bridge's 27 MHz oscillator. The PC's clock and the kernel's CAN timestamps are mapped onto it, with the mapping's error measured.
</details>

<details markdown="1"><summary>5. What stops the reference controller from quietly becoming a Linux program?</summary>

The `portable/` zone rule, enforced by `tools/check_portable.sh`: it builds for a Cortex-M4F, allows only three standard headers, and fails on any symbol other than `memcpy`, `memmove`, `memset` and `memcmp`, including software `double` helpers.
</details>

**Sources:** open-tick [VISION.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/VISION.md) §4, §5.1 and [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/ARCHITECTURE.md) §3.1; open-crank [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/ARCHITECTURE.md) §3, §4.6, §5, §6 and [docs/acceptance.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/acceptance.md); open-crank #37 (INVALID retried once); open-crank v0.2 (round trip, board vs SIL).
