# 1. Origins: an engine, then a family (2026-11-18 to 20)

**Covers:** open-crank v0.1 and v0.1.1, the extraction of open-tick v0.1.0, open-rig's first page. **Next:** [2. A board on the bus](02-board-on-the-bus.md).

## The problem

Someone wants to practise firmware for heavy machinery the way it is really written: an STM32G431KB, every peripheral, a J1939 bus, against an engine that answers back. The engines in question are a Liebherr D936 and a Mitsui MAN B&W 9S50ME, and neither fits in an 8 m² apartment in Tokyo.

The first sentence written down (2026-11-18) is still open-crank's tagline:

> A heavy-duty diesel that answers back: connect your own firmware over J1939 and practise against an engine you could never keep at home.

## The first decisions

**Three layers** ([ARCHITECTURE.md §3a](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/ARCHITECTURE.md)):

- a **shared core**: plants, bench, bus contract, scenarios, fault injection;
- an **optional reference**: one cheap board, its bill of materials, a guide and example firmware;
- the **community**: everyone's own firmware, on any board.

What can be checked over the bus belongs to the core. What can only be checked inside firmware, such as MISRA, stack and execution time, is shown by the reference.

**A three-question decision test**, applied to every choice since:

1. Is it closer to real firmware?
2. Does it work on any board, or only on mine?
3. Is it cheap to undo?

**A roadmap of small, finishable milestones without dates** (v0.1 a Level 1 SIL slice → v0.7 power management), each with exit criteria. A milestone is done when its criteria are met and the evidence is linked.

## The first slice, and what was wrong with it

Before v0.1 there was a quick prototype, called the "first slice" in the docs. Rewriting it into v0.1 produced most of open-crank's founding rules, and [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/ARCHITECTURE.md) keeps each correction with its reason:

| What the first slice did | Why it was wrong | The rule it produced |
|---|---|---|
| An idle governor inside the plant: the engine spun up to about 700 rpm with no fuel and no starter | A plant that helps hides whether the controller or the plant kept the engine alive | **D1: physics in the plant, decisions in a separate engine ECU** |
| The full-load table treated as combustion torque, friction subtracted again: about 207 kW instead of ~240 kW | Datasheets give brake torque | **D12: indicated torque = brake + friction**, with a test that full fuel gives the table back |
| A throttle percentage in TSC1's requested-speed bytes while declaring speed control. A real engine would have read about 8000 rpm | It works only against its own simulator and teaches the wrong protocol | **D5: TSC1 means what the standard says** |
| The controller at address `0x03` | `0x03` is Transmission #1's preferred address | `0x27`, documented as a choice to verify |
| The "reference firmware" was a Linux process with `printf`, sockets and `double` | It could never run on a board | **D3: three zones and a one-way dependency rule, enforced in CI** (`portable/`, `sim/`, `platforms/`) |
| The 10 ms step glued to the wall clock inside `main()` | CI was slow, and an emulator could not drive it | **D6: the bench owns simulated time; drivers advance it** |
| The hoist profile hard-coded in `main.c` | Every place that runs it gets its own copy | **D7: scenarios as CSV data** |
| "Six PGNs" promised without naming them | A number picked in advance is not a requirement | **D8: add each message when a test needs it** (four in v0.1) |

**v0.1** (tagged 2026-11-18) was the Level 1 vertical slice: plant, engine ECU, J1939 codec, portable controller and closed-loop tests. It also had an 18-mutation check proving the tests can fail.

## The split: open-tick

Writing open-crank meant writing much that has nothing to do with diesels: the clock, the scenario parser, the CAN queues, the trace writer, the pacer, the SocketCAN glue. A robot or a set of train doors would need the same things. On **2026-11-19** they moved into a new repository, **open-tick v0.1.0**, which open-crank pins as a git submodule ([open-crank #1](https://github.com/Open-Heavy-Machinery/open-crank/pull/1)).

**The safety net was byte-identical traces.** All six scenarios had to produce the same trace before and after the move, compared byte by byte in a new CI job, `traces`. If a trace changed by one bit, the extraction had changed behaviour and was wrong. That CI job still runs on every open-crank pull request (decision D19).

Three rules came with the split:

- **The one-way rule:** applications depend on open-tick, never the reverse. It is enforced by `tools/check_deps.sh`.
- **The pull rule:** open-tick grows only when an application's current milestone needs it ([open-crank #4](https://github.com/Open-Heavy-Machinery/open-crank/pull/4)). The roadmap was redrawn so that each open-tick version names the open-crank version that pulls it.
- **Nanoseconds:** open-tick's timebase is `uint64_t` nanoseconds, because the bridges planned for v0.4 timestamp edges in tens of nanoseconds.

The same day fixed:

- **the mission:** "Open tools to practise and develop embedded control for machines you cannot keep at home, starting with heavy machinery";
- **the umbrella organisation**, Open Heavy Machinery;
- **the v0.4 signal generator:** a Tang Nano 20K FPGA ([open-crank #2](https://github.com/Open-Heavy-Machinery/open-crank/pull/2));
- **the marine reference engine:** the 9S50ME.

## v0.1.1: practising critical-firmware techniques

On 2026-11-19 and 20, **v0.1.x** added the techniques the project exists to practise, on `portable/` only:

- **a MISRA-oriented check** with cppcheck's addon and a baseline ([#5](https://github.com/Open-Heavy-Machinery/open-crank/pull/5)). 21 findings were fixed ([#6](https://github.com/Open-Heavy-Machinery/open-crank/pull/6)). The rest became four documented deviations, DEV-001 to DEV-004, and CI checks that every baseline entry has an approved deviation ([#8](https://github.com/Open-Heavy-Machinery/open-crank/pull/8)). The wording stays "MISRA-oriented", never "compliant";
- **stack usage** on Cortex-M4F (`-fstack-usage`);
- **"worst observed execution time (DWT; not a proven bound)"**, the exact wording decided on 2026-11-19, so that no measurement claims to be a guarantee.

**open-rig** appeared on 2026-11-20 as a static browser page for open-tick traces, with open-crank's `viewer.json` saying which columns go in which panel ([#9](https://github.com/Open-Heavy-Machinery/open-crank/pull/9)).

## Where it ended

open-crank `v0.1.1` (2026-11-20), open-tick `v0.1.0` and open-rig's first page. The simulated engine ran headless in CI and on `vcan`. Nothing had touched real hardware yet.

## Check yourself

<details markdown="1"><summary>1. What was the safety net when open-tick was extracted from open-crank?</summary>

Every scenario's trace had to be byte-identical before and after the move, compared in a new CI job (`traces`), together with the closed-loop tests and the 18 mutation checks. The job still guards every open-crank pull request.
</details>

<details markdown="1"><summary>2. Why was the idle governor removed from the plant?</summary>

A plant that keeps itself alive hides whether the controller under test did. The engine started itself to about 700 rpm with no fuel. Physics went to the plant and decisions to a separate engine ECU (D1).
</details>

<details markdown="1"><summary>3. What are the three questions of the decision test?</summary>

Closer to real firmware? Any board, or only mine? Cheap to undo?
</details>

<details markdown="1"><summary>4. Why does the timing wording say "worst observed execution time (DWT; not a proven bound)"?</summary>

A measurement on some runs is not a worst-case analysis, and the project's rule is that no claim is stronger than the evidence.
</details>

**Sources:** open-crank [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/ARCHITECTURE.md) §1–§4, §7, §8, [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/ROADMAP.md); open-tick [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/ROADMAP.md) (v0.1), [docs/open-crank-integration.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/open-crank-integration.md); open-crank #1–#9; the project's decision log, 2026-11-18 to 20.
