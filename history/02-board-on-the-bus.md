# 2. A board on the bus (2026-11-21 and 22)

**Covers:** open-crank v0.2, "Reference board on the bus". **Before:** [1. Origins](01-origins.md). **Next:** [3. The oracle](03-the-oracle.md).

## The problem

Until now the reference controller had only run as a Linux process. The promise of the three zones, "the same control source runs on a laptop, in an emulator and on a real board", had never been tested on a board. v0.2 asked three things of a NUCLEO-G431KB on a real CAN bus:

1. It controls the simulated engine **as the SIL does**, within tolerances written down **before** comparing.
2. A newcomer can set it up from a written guide.
3. Its timing and stack are measured.

## Step 1: it runs, unchanged (2026-11-21)

The board ran `portable/machine_ctrl` **without a line changed**, built in STM32CubeIDE with ST's HAL, FDCAN at 250 kbit/s and 29-bit identifiers ([#10](https://github.com/Open-Heavy-Machinery/open-crank/pull/10)). Against `open-crank-sil` on `can0` it took control at 2.0 s, settled at 1500 rpm, and drove the pump through the hoist step.

**What the board taught on day one:**

- **A real HAL difference.** On the STM32G4, the HAL's `DataLength` is not shifted by 16 as it is on the H7. Code copied from H7 examples would send wrong lengths.
- **The `.ioc` is the source of truth.** CubeMX's project file said 500 kbit/s and CAN FD, while a hand-edited init said 250 kbit/s. Regenerating the project would have silently overwritten the edit.
- **The sample point.** The bit timing was changed from an 80 % to an **87.5 % sample point** (prescaler 17, SJW 5), the usual recommendation for J1939 at 250 kbit/s ([#11](https://github.com/Open-Heavy-Machinery/open-crank/pull/11)).
- **The clock stays the internal HSI.** The NUCLEO's crystal needs a hardware change to use. That is fine for a two-node bench, not for a vehicle network, and is documented as a limit. It came back at Level 2 (chapter 8).
- **Reset the board before each run.** When the SIL stops, the controller loses EEC1 and latches a fault, as designed. The next run must start from a reset, not from FAULT.
- **Find devices by their USB serial path** (`/dev/serial/by-id/`). The ST-LINK is also a `ttyACM`, and a mid-run loss was a USB device renumbering.

**The rule that came out of it:** a build only proves the code links. "Works" means the board on the bus against the simulator.

## Step 2: how far may a board differ from the SIL?

**First, measure the bus.** An echo firmware on the board and `tools/can_rtt.py` on the PC measured the round trip through the USB-CAN adapter: 5000 frames, 0 lost, p50 1.660 ms, p99 1.949 ms, max 4.170 ms ([#12](https://github.com/Open-Heavy-Machinery/open-crank/pull/12), [#13](https://github.com/Open-Heavy-Machinery/open-crank/pull/13)). About 1.1 ms of that is the two frames on the wire.

**Then decide the tolerances, before comparing** ([#14](https://github.com/Open-Heavy-Machinery/open-crank/pull/14), [docs/board-vs-sil.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/board-vs-sil.md)). A formal method had been considered and was dropped, because a scratch experiment showed something simpler:

> **Delay moves events, not amplitudes.** With 20 or 30 ms of extra bus delay each way, or the controller's clock 1 % off, every event shifted by about the delay, while the droop minimum, the overshoot maximum and the steady speed did not move at all.

The reason is that the speed loop is closed by the simulated engine ECU. The board only sends the target and the pump command, so the comparison checks that the board gives the right commands on time, not how well speed is regulated. The limits:

- **±30 ms on event times:** the round trip, plus up to one unsynchronised 10 ms step in each direction, plus margin;
- ±5 rpm on amplitudes and ±1 rpm on steady means;
- the controlling address `0x27` held throughout.

**Result:** three board runs, **3 of 3 PASS** ([#15](https://github.com/Open-Heavy-Machinery/open-crank/pull/15)). Two were identical to the reference row by row. One was a 10 ms step later on five events, with every amplitude identical: exactly the unsynchronised clocks the tolerance allows for.

## Step 3: timing, stack, and a guide followed from scratch

- **Execution time:** `mc_step` was instrumented with the DWT cycle counter. Worst observed 2287 cycles at `-O0`, 13.5 µs, about 0.13 % of the 10 ms period. A step counter was dropped as meaningless: it counted from boot, not from the scenario.
- **Stack by call graph** ([#16](https://github.com/Open-Heavy-Machinery/open-crank/pull/16)). `tools/stack_budget.py` reads GCC's `-fcallgraph-info=su` and adds up the worst path from each public function. It fails on recursion, indirect calls, a non-static stack or more than 1024 bytes. **The figures are CI's**, from its pinned compiler: a local gcc gave `mc_step` 76 B where CI gives 68 B. Since then, a number that depends on the compiler is quoted from CI.
- **A bill of materials and a porting guide** ([#17](https://github.com/Open-Heavy-Machinery/open-crank/pull/17)). The decoupling capacitors are marked "recommended, not fitted on the maintainer's bench", because a BOM says what was really built.
- **A bring-up guide, followed from scratch** ([#18](https://github.com/Open-Heavy-Machinery/open-crank/pull/18)). Four steps did not work as written and were fixed:
  - the project must be generated in CubeMX with the IDE set to STM32CubeIDE;
  - `portable/` must be added as a source location;
  - only PA11/PA12 are needed;
  - the SJW goes in the *Nominal* field, not *Data*.

  **A guide is only right once someone has followed it.**

## Where it ended

**open-crank `v0.2`**, tagged on 2026-11-22, with a GitHub release that carries the evidence: the reference trace, three board traces and the round-trip data ([#19](https://github.com/Open-Heavy-Machinery/open-crank/pull/19)).

The known limits, written in the CHANGELOG:

- the HSI clock;
- no bus-off recovery, later moved into v0.3;
- the late-steps count not recorded in the comparison runs;
- no CI build of the firmware, later v0.2.2.

## Check yourself

<details markdown="1"><summary>1. Why are the board-vs-SIL tolerances ±30 ms on times but ±5 rpm on amplitudes?</summary>

Delay shifts events in time but does not change amplitudes, because the speed loop is closed by the simulated engine ECU. Times absorb the round trip (about 2 ms) plus up to one unsynchronised 10 ms step each way, with margin. Amplitudes should match almost exactly.
</details>

<details markdown="1"><summary>2. One board run was 10 ms late on five events. Why is that a pass?</summary>

The board's and the SIL's 10 ms ticks are not synchronised, so an event can land one step later. Every amplitude matched, and 10 ms is inside ±30 ms.
</details>

<details markdown="1"><summary>3. Why are stack figures quoted from CI and not from a developer's machine?</summary>

They depend on the compiler. A local gcc gave 76 B for `mc_step`, CI's pinned toolchain 68 B. CI is the reproducible reference.
</details>

<details markdown="1"><summary>4. What did following the bring-up guide from scratch show?</summary>

Four steps that did not work as written: generating with the right IDE setting, adding `portable/` as a source location, which pins are needed, and SJW in the Nominal field. All were fixed before the release.
</details>

**Sources:** open-crank [docs/board-vs-sil.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/board-vs-sil.md), [platforms/stm32g4/README.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/platforms/stm32g4/README.md), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/CHANGELOG.md) (v0.2); open-crank #10–#19 and the v0.2 release; the project's decision log, 2026-11-21 and 22.
