# 14. The embedded control API (2026-12-06)

**Covers:** open-crank v1.0 (a public API under Semantic Versioning, the crane's pump easing down at a release, the reference ECU's torque as J1939 defines it, and both levels on two boards at once) and its `v1.0.0` release. open-tick and open-rig did not change: open-crank v1.0.0 is built on open-tick v0.5.0. **Before:** [13. The crane's kinematics](13-the-cranes-kinematics.md). **Next:** [15. MuJoCo and the cab](15-mujoco-and-the-cab.md).

## The problem

From v0.4 the project's promise was "your firmware at Level 1 and at Level 2". By v0.9 both levels had run in one loop, but the machine controller was always a process on the host, and the only way to write firmware for the bench was to read the reference units' code and copy what they did. Nothing said which of their functions and messages a user could rely on, and which could change in the next release.

Two known differences were also still in the bus. The reference engine ECU sent its governor's fuel % in EEC1's torque fields, where the simulated ECU sent torque as J1939 defines it (F-99). And on the crane, releasing 60 t at 1900 rpm brought engine A within 20–53 rpm of the controller's overspeed fault (F-102).

open-crank v1.0 asked three questions:

1. Can open-crank declare what a user's firmware may rely on, keep it stable, and check that in CI?
2. Can the controller run as firmware on a second board, governing the first board's engine ECU, with both sets of criteria grading their own board?
3. Can the two known differences be fixed before the contract freezes them?

## The design: one session, before any code

The design was settled with the maintainer in one session, with nothing built, as for v0.5 to v0.9, and written into the ROADMAP ([#88](https://github.com/Open-Heavy-Machinery/open-crank/pull/88)). The sources read were Semantic Versioning 2.0.0 and the Zephyr Project's "API Lifecycle", cited and never copied. The decisions that shaped v1.0:

| Decision | Why |
|---|---|
| **The Level 1 board is a second NUCLEO-G431KB,** not the NUCLEO-H755ZIT6 that [#84](https://github.com/Open-Heavy-Machinery/open-crank/pull/84) had put first | the maintainer's choice, when the bench was wired: it reuses the board platform and tools, so v1.0's work goes into the API and the two-board loop rather than a port. The H755 becomes a later v1.x |
| **The API is the codec headers and the call pattern of the four reference units:** `init`, `handle_frame` and `step`, the frames a step can return, their default parameters and the context rules | SemVer: software that uses it "MUST declare a public API", and "Version 1.0.0 defines the public API". Users already write against exactly these |
| **A minor version may add parameters, functions and messages;** removing or renaming anything, or changing a meaning, is a major version | Zephyr counts as breaking only a change that forces users to modify their code to keep its behaviour; a recompile is not one. Users start from the default parameters, so a new field changes nothing for them |
| **The contexts stay plain structs, and their fields are not contract** | a unit is stored statically by the platform, so its context's size must be visible. Opaque handles would need a heap or a size constant per unit (D21) |
| **Checked in CI two ways:** an example built only against the installed headers, and a diff of the public declarations against a committed snapshot | a removed function or a changed signature is caught before a release is, and the example proves the headers stand on their own |
| **F-99 fixed in the reference ECU,** before the freeze | changing EEC1's meaning after 1.0.0 would be a major version |
| **F-102 fixed on the crane only,** as v1.0's first task, with the target written before the first run: 2200 rpm at most | the overshoot was measured only on `crane`; every other machine keeps its traces |
| **F-101 stays a limit,** written in `docs/api.md` | moving the controller to a board does not change the bridge's 30-step delay, and v0.8's work speed already keeps the runs away from it |
| **open-tick and open-rig unchanged,** and a stop to ask the maintainer if the oracle's 16 observables per table bind (F-92) | the pull rule. They did not bind: F-102's peak reads engine speed, which both tables already observe |

The maintainer approved the changes to `portable/` (the version header, `engine_ecu` and `machine_ctrl`) with the design, by the project's rule that `portable/` changes need that approval.

## Building it: one pull request with a task list

v1.0 was built in [#89](https://github.com/Open-Heavy-Machinery/open-crank/pull/89), in six tasks:

1. **F-102:** the release's ease-down, SR-42.
2. **F-99:** the reference ECU's torque.
3. **The API:** `opencrank/version.h`, `docs/api.md`, install rules for `portable/`, the example and the snapshot check.
4. **Two boards:** every board tool chooses its board by serial number, a controller build for the crane, and a transmit queue in the controller's firmware.
5. **The board runs.**
6. **The documents.** The release followed in [#90](https://github.com/Open-Heavy-Machinery/open-crank/pull/90).

## The release eases the load off the engine (F-102)

In v0.9 a released lever took the pump's 955 Nm off engine A at once, while the governor needed about 1.9 s to bring the engine back. Now, on `crane`, a lever moving towards 0 is followed down at most 100 %/s (SR-42), every spool keeping its share. The load moment limiter's cut, FAULT, stale levers or sensors, limp-home and the anti-stall's limit stay immediate: easing applies only to a release.

**The rate came from a sweep,** at Level 1 and in the Level 2 loop, of 400, 200, 133, 100, 67 and 50 %/s ([docs/parameters.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/parameters.md)). 100 %/s is the fastest that keeps engine A at its 1900 rpm request: 200 %/s still peaked at 1972–1992 rpm in the loop, and 400 %/s at 2143–2145 rpm. A full lever's release now takes 1 s.

That bounded SR-41 in time. SR-41 said a spool never exceeds its lever, and during an ease-down it does. Z3 now allows it for 1.1 s after a release: the ease-down's second, plus 100 ms for the lever to reach the controller and its spools to come back. Two new acceptance mutants check the new law from both sides: a release that falls at once and one that never falls.

## The reference ECU reports torque as J1939 defines it (F-99)

Until v1.0 the reference ECU put its governor's fuel % into SPN 512 and 513, EEC1's demanded and actual torque. The simulated ECU put torque over a reference torque there, as J1939 defines them. A controller reading EEC1 would have read two meanings from two ECUs on the same bus.

The reference ECU now has a reference torque of 1600 Nm, a full-load curve and friction in its parameters, and reports both fields in percent of the reference torque, as the simulated ECU does. Unit tests check them against values computed by hand. The controller's laws still use speed, so no trace changed: only EEC1's two torque bytes on the bus, from the board's ECU and from Level 2's in memory.

## The API

[docs/api.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/api.md) is the contract open-crank keeps from 1.0.0:

- **the codec headers:** `j1939.h`, `j1939_81.h`, `j1939_diag.h`, `oc_msgs.h`, `oc_crane_msgs.h`, `oc_ep_msgs.h` and `oc_me_msgs.h`;
- **the call pattern of the four reference units:** the machine controller, the engine ECU with its wheel, the power management system and the propulsion controller. Each has an `init`, a `handle_frame` and a `step`, a bound on the frames a step returns (`*_STEP_MAX_FRAMES`) and its default parameters;
- **the promises:** no heap, no `double`, no blocking, no I/O, a wrap-safe millisecond counter, and only `memcpy`, `memmove`, `memset` and `memcmp` from the C library;
- **`opencrank/version.h`,** with the version as numbers and as a string.

CI checks it two ways. `tools/check_api.py` extracts the public prototypes, constants and parameter fields and compares them with the snapshot `api/v1.0.0.txt`, 507 entries: anything removed or changed fails, and anything added passes and is listed. `examples/api_consumer` is built for the Cortex-M4F against the installed headers alone and drives every unit through the contract.

The propulsion controller was the one unit with no named bound on its frames. It gained `PC_STEP_MAX_FRAMES`, so that every unit names its bound, and `vessel`'s traces stayed byte-identical.

## Two boards on one bench

The second NUCLEO-G431KB joined the bus with its own MCP2562FD transceiver. It runs the reference controller (`oc-stm32g4-demo`, or `oc-stm32g4-demo-crane` with address claiming and crane mode), and the first board runs the reference engine ECU, which the Tang Nano 20K's bridge turns. `open-crank-hil` on the host plays the plant, the pump, the crane and engine B; no controller runs on the host.

**Two boards of the same part cannot be told apart by the tools (F-105).** `flash.sh` programmed whichever ST-LINK OpenOCD found first, and the run tool stopped with two serial ports. Every tool in `tools/board/` now chooses its board by ST-LINK serial (`--serial`, `OC_STLINK_SERIAL`; `hilrun.py --l1-serial` and `--l2-serial`) and refuses to run with two boards connected and none named. A CTest checks the choice against a fake sysfs, and on the bench, with only the Level 2 board plugged in, the tools picked it and refused the absent one.

**A step can return more frames than the CAN controller holds.** In crane mode the controller's step returns up to five frames, and the G431's FDCAN has three transmit buffers. Every controller build now puts a 16-frame software queue in front of them and counts what it drops. Once a second it writes a line to the ST-LINK's virtual COM port: the frames sent, the queue's high-water mark, the drops and the step's worst cycles.

## What broke

- **The Tang's USB failed over and over:** 319 disconnects in about three hours, with `error -71`, `-62` and `-110` in the kernel's log, where the morning's v0.9 runs had none. Found one change at a time: the Tang alone on its port had no disconnect in 5 minutes, nor with the Level 2 board's ST-LINK and the CANable added; with the harness to the board, the disconnects came back. The harness was reseated wire by wire and checked with `wirecheck.py`, the Tang was pressed back fully into the breadboard, where it was slightly out, and the two analog wires to the board's filter were removed. After that it held over the runs, except once while the Tang was being reseated. Which contact it was is not known. The spoiled runs were repeated, and their outputs are kept with the evidence (F-107).
- **The reconnection itself was wrong at first.** While the harness was reseated, `wirecheck.py` found the crank and cam lines swapped and the injectors shifted by one; two rounds of rewiring gave eight of eight lines right. That miswiring was made during the test, so it does not explain the earlier disconnects (F-108). The first diagnosis said it did, and was corrected (F-109).
- **The run tool chose the wrong controller for `single`.** `hilrun.py --mc-board` first programmed the claiming build for `single`, whose engine ECU does not claim. The choice is now per machine: `demo` for `single`, `demo-claim` for `twin` and `mixed`, `demo-crane` for `crane` (F-110).
- **A new constant was a MISRA finding.** `PC_STEP_MAX_FRAMES` was declared and not used (rule 2.5), and CI's cppcheck reported it where the development PC's did not (F-77). The propulsion controller's step now uses it as its bound, with `vessel`'s traces unchanged (F-111).
- **A figure in the pull request's description was not from the sweep.** The description gave a peak for 200 %/s that no run had produced; it was replaced by the sweep's 1972–1992 rpm (F-112).
- **The evidence carried the bench's serial numbers and home paths.** They were masked before the commit: `<L1 serial>`, `<L2 serial>`, and paths relative to the repository.

## On the board

Two NUCLEO-G431KBs and the Tang Nano 20K on a root USB port, with hard runs at 1 ms ([measurements](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/measurements/2026-12-06-v10-two-boards/README.md)):

- **Every Level 2 scenario passed every criterion with both boards in the loop:** v0.4's Level 2 scenarios and v0.8's four lever steps on `single`, and `crane_l2`'s two scenarios with five of v0.4's on `crane`. 17 hard runs `ok`, with 0 underruns, 0 late setpoints and 0 timeouts.
- **The release on the crane:** engine A peaked at 1895 rpm in both heavy scenarios, where v0.9 on the board reached 2241–2247 rpm. It no longer overshoots its 1900 rpm request.
- **The TSC1 period from the board:** 10.00 ms at p50, 10.30–10.54 ms at p99 and 10.61–12.72 ms at most. From the host in v0.8 and v0.9 the p99 was 10.15–10.20 ms and the worst 12.96 ms, so the board's p99 is about 0.3 ms higher and its worst mostly lower. A likely reason, not measured apart: the board starts each step on a 1 ms tick, and its frames may wait for a transmit buffer.
- **The Level 1 board's counters:** the queue's high-water mark was 3 frames on `single` and 4 on `crane`, with none dropped. The worst controller step was 32 µs on `single` and 86 µs on `crane` (Debug build).
- **`vessel` and `power` on the Level 1 board,** against `open-crank-sil`: 42 of 42 and 62 of 62 criteria, as on the first board in v0.6 and v0.7. The watchdog check passed, as on the first board.

## Where it ended

open-crank **`v1.0.0`** was released on 2026-12-06 ([#90](https://github.com/Open-Heavy-Machinery/open-crank/pull/90)). All six exit criteria of v1.0 are met:

1. **F-102:** engine A at most 2200 rpm after the release in memory, in the Level 2 loop and on the board; the released spool at 0 within the ramp's time plus 100 ms; every other machine's traces byte-identical to `v0.9.0`'s.
2. **F-99:** the reference ECU's SPN 512 and 513 have the simulated ECU's meaning, checked against values computed by hand.
3. **The API:** the version header, `docs/api.md`, the example and the snapshot check in CI, with the snapshot of 1.0.0 committed.
4. **On the board:** both sets of criteria pass with two G431KBs and the Tang, with the TSC1 period, the step's worst time, the queue's drops and the watchdog written down against v0.8 and v0.9; `vessel` and `power` pass on the Level 1 board.
5. **The tools** choose each board by its serial and refuse an ambiguous bench.
6. **The documents:** ARCHITECTURE has the API as its decision D21; the bus interface, porting guide, safety, acceptance, the board's README and the CHANGELOG are updated.

The test suites grew with it: 230 mutations in all (10 new) and 31 acceptance mutants, and the stack of `mc_step` on its worst path is 180 bytes.

**Left open at the release:**

- **the STM32CubeIDE variant of the controller** has neither the transmit queue nor the serial lines;
- **the Level 2 harness's analog filter** was disconnected for the runs and is not yet built and checked on a soldered board;
- **F-101** stays a limit of the reference ECU, written in `docs/api.md`;
- **the cause of the Tang's disconnects** is not known.

## Check yourself

<details markdown="1"><summary>1. A minor version adds a field to `McParams`. Why is that not a breaking change?</summary>

Because users start from `MC_DEFAULT_PARAMS` and change the fields they need. Their code keeps compiling and keeps its behaviour; at most it needs a recompile, which the Zephyr lifecycle does not count as breaking. Removing or renaming a field, or changing what one means, would force them to change code, and that is a major version.
</details>

<details markdown="1"><summary>2. Why are the contexts' fields not part of the contract, when their structs are in the public headers?</summary>

The platform stores each unit's context statically, so the struct and its size must be visible to the compiler. But the fields are storage: the API documents them as such, and `check_api.py` checks only what is declared as contract. That keeps static allocation and still lets a minor version change a unit's internals.
</details>

<details markdown="1"><summary>3. Why was F-99 fixed before 1.0.0 and not after?</summary>

Because it changes what EEC1's torque fields mean on the bus, and the codec and its meaning are part of the contract. After 1.0.0 that would be a major version. Before it, it is a fix: the controller's laws use speed, so no trace changed, only the two torque bytes.
</details>

<details markdown="1"><summary>4. The release now eases down at 100 %/s. Why not faster, and why not slower?</summary>

From the sweep: at 200 %/s engine A still peaked at 1972–1992 rpm in the Level 2 loop, above its 1900 rpm request. 100 %/s is the fastest rate that keeps it at the request at Level 1 and in the loop. A slower rate keeps the pump loaded longer after the operator let go, and every second of that is allowed by Z3 as a spool above its lever.
</details>

<details markdown="1"><summary>5. Why does the controller's firmware need a queue in front of the FDCAN?</summary>

In crane mode one step can return five frames, and the G431's FDCAN has three transmit buffers. Without a queue the extra frames would be lost or the step would have to wait. The queue holds 16 and counts any it drops: on the board its high-water mark was 4 on `crane`, and none was dropped.
</details>

**Sources:** open-crank [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/CHANGELOG.md) (v1.0.0), [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/ROADMAP.md) (v1.0), [docs/api.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/api.md), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/ARCHITECTURE.md) (§7, D21), [docs/porting.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/porting.md) ("The two-board bench"), [docs/safety.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/safety.md) (SR-41, SR-42), [docs/acceptance.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/acceptance.md) ("The crane"), [docs/parameters.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/parameters.md) (`release_pct_per_s`), [docs/measurements/2026-12-06-v10-two-boards/](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/measurements/2026-12-06-v10-two-boards/README.md); Semantic Versioning 2.0.0 (semver.org); the Zephyr Project, "API Lifecycle"; open-crank #88–#90; the project's decision log (the v1.0 design) and findings log, 2026-12-06.
