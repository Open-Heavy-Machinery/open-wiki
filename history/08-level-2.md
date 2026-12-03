# 8. Level 2: your firmware as the engine ECU (2026-11-27 and 28)

**Covers:** the Level 2 harness (open-crank v0.3.3), the Level 2 design, its seven building steps, and the v0.4.0 releases of open-crank and open-tick. **Before:** [7. The bridge](07-the-bridge.md). **Next:** [9. Two engines and profiles](09-two-engines.md). The engine ideas are in [Engine basics](../concepts/engine-basics.md).

## The problem

The bridge existed (chapter 7). Now the NUCLEO had to become an **engine ECU**:

- synchronise on a 60−2 wheel and a cam generated from the simulated engine;
- fire six injectors at the right angles;
- hold a speed requested over J1939;
- do it in a closed loop, against a plant that burns each injection only if it lands in its cylinder.

## The harness, wired and checked by software (2026-11-27)

- **The pin map** ([WIRING-L2.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/platforms/stm32g4/WIRING-L2.md), [#45](https://github.com/Open-Heavy-Machinery/open-crank/pull/45)) was checked line by line against ST's manual UM2397 and the CubeMX pin database:
  - crank and cam into TIM2's 32-bit captures;
  - the six injectors from one-pulse channels of TIM1, TIM3 and TIM4;
  - pins tied to other pins by default solder bridges avoided.

  On the way, **UM2397's table 11 was found to swap the timers of D6 and D9**; table 12 and CubeMX agree with each other.
- **The table was nearly lost (F-44).** The full pin table had been left only in session notes, which are emptied at each close. It was recovered from the maintainer's own copy and re-verified. The rule since then: **nothing a later step needs stays only in scratch notes.**
- **The harness check** ([#46](https://github.com/Open-Heavy-Machinery/open-crank/pull/46), [open-tick #27](https://github.com/Open-Heavy-Machinery/open-tick/pull/27)). A test firmware gives injector k a pulse of k × 100 µs, and the bridge reports which width arrives on which channel. On the first run it found **two crossed wires** by their widths (F-46).
- open-crank **`v0.3.3`** fixed the last state before Level 2: the controller's DM1 and the checked harness ([#47](https://github.com/Open-Heavy-Machinery/open-crank/pull/47)).

## The design: seventeen decisions in one session (2026-11-28)

The design was settled with the maintainer before any code, each question asked with a recommended option. The essentials:

| # | Decision | Why |
|---|---|---|
| 1 | **The plant's crank angle is the bridge's own 48-bit accumulator**, integrated with the same quantised increment | no drift between the plant's angle and the edges the ECU sees, and an exact angle for every captured injection |
| 2 | **Torque from fuel, mean-value per cylinder.** An injection outside its window burns nothing | a wrong phase shows physically, because the engine does not run. Per-cylinder torque pulses would not be faithful with the dead time (F-21) |
| 3 | the whole `d936la6` plant in a new `sim/l2/`; Level 1 untouched | its fifteen traces must stay byte-identical |
| 5 | tested first **in memory**, with an edge model standing in for the Tang | fast, deterministic, in CI |
| 6 | the wheel geometry: TDC 1 at tooth 10, cam at 90°–120°, firing order 1-5-3-6-2-4 | the gap and the cam away from every injection window; no two injectors of one timer overlap |
| 7 | sync: gap → 58 teeth → cam; **no fuel without the full phase** | as a common-rail diesel |
| 8 | **injection edges in hardware**: the tooth's interrupt only arms a one-pulse timer, which the next tooth's edge starts through `tim2_trgo` | the edges' jitter is the timer's, not the interrupt's latency |
| 9 | the governor is Level 1's PI, every 10 ms | a check showed the dead time costs only 20–28 rpm of extra dip under a load step |
| 12 | **the ECU's logic in `portable/engine_ecu/`**, and only timers, interrupts, CAN and UART on the board | the same logic runs in memory and on the board, and sync is tested without a board |
| 13 | the exit criteria's numbers **come from the in-memory model, plus 20 %**, written down before the board run | the limit should come from the model, not from a guess |
| 14 | a **jitter budget measured in every run**: start of injection p99 ≤ 0.1°, max ≤ 0.5° | measure where each injection lands, not only add up resolutions |
| 15 | **fidelity: measure first, then write the files** | a number in the bridge's file must come from a measurement |
| 17 | order: submodule → measurements → plant → ECU → loop in memory → board → closed loop | so that a Tang that cannot capture at 25 Hz is found before software is built on it |

## Building it: seven pull requests in a day

1. **The submodule** moved to open-tick `v0.4.0-beta.1`, with all fifteen traces identical ([#48](https://github.com/Open-Heavy-Machinery/open-crank/pull/48)).
2. **Measurements first** ([#49](https://github.com/Open-Heavy-Machinery/open-crank/pull/49), [open-tick #30](https://github.com/Open-Heavy-Machinery/open-tick/pull/30)):
   - **captures:** 25 Hz on all six channels at once, none lost at 1500, 2400 and 6000 rpm;
   - **the crank's tooth period as the NUCLEO reads it:** about 200 ppm of noise, the HSI's own frequency noise (F-49). Declared as 520 ns of crank jitter.
3. **The plant** in `sim/l2/` ([#50](https://github.com/Open-Heavy-Machinery/open-crank/pull/50)).
4. **The ECU's logic** in `portable/engine_ecu/` ([#51](https://github.com/Open-Heavy-Machinery/open-crank/pull/51)).
   - **Sync took about 3.4 revolutions in the worst case**, against the design's 3 (F-50): the bound had been reasoned for the typical case. The fix remembers a cam pulse seen while counting teeth; a sweep test now finds 2.5 at worst.
   - The MISRA deviation DEV-001 was extended to the ECU's public functions, with the maintainer's yes.
5. **The Level 2 loop in memory** ([#52](https://github.com/Open-Heavy-Machinery/open-crank/pull/52)), with seven scenarios and their criteria: start, holds at 750/1500/2100 rpm, `hoist_step`, a lost tooth, overspeed.
   - **F-51:** a `memcmp` on a struct with padding passed with gcc and clang but failed in CI's sanitizer build. Compare field by field, and run the sanitizer locally.
6. **The ECU on the board** ([#54](https://github.com/Open-Heavy-Machinery/open-crank/pull/54)). At fixed speeds with no plant, the start of injection landed within **0.0066°** at p99 (the budget is 0.1°), with widths 0.26 % long from the HSI. A constant 265 ns lag is a known limit (F-61).
   - **F-54:** the ST-LINK's serial port replays output from before it was opened, so tools judge only lines inside their own run's time window.
7. **The closed loop on the board** ([#55](https://github.com/Open-Heavy-Machinery/open-crank/pull/55)): the plant on the PC at 1 ms, the ECU on the NUCLEO, TSC1 and EEC1 on the CAN bus, through open-tick's hard loop.

The harness was also drawn as WireViz diagrams that CI checks against the tables ([#53](https://github.com/Open-Heavy-Machinery/open-crank/pull/53)). Graphviz renders SVGs differently on different machines (F-52), so CI compares the source `.gv` byte for byte and the `.svg` by content.

## What the board taught in the closed loop

**The dead time was declared too short (F-55).** The design said the plant learns of an injection H plus a round trip later, 17.3 ms. The board's captures arrived **29–30 ms** late. The derivation had missed two things: the plant is up to one more step ahead at the next exchange, and a capture waits for the next forwarding cycle *and* its reply. The maintainer chose to adopt the measurement:

- open-tick declares **(H + 1) × step + 2 × cycle + round trip = 31.2 ms**;
- the in-memory loop models 30 steps, so the model reproduced the board's `hoist_step` release;
- the plant judges a misfire after 40 steps;
- `hoist_step`'s limits were re-derived from the loop's numbers plus 20 %: dip ≥ 1207 rpm, overshoot ≤ 1865 rpm.

**A fuel cut looks like a misfire.** On the overshoot after the hoist load is released, the governor cuts fuel to zero for about 60 ms, and the plant cannot tell that from a misfire. The criterion that counts misfires now leaves out the release, and two other criteria judge it.

**Two fixes in open-tick's hard loop:**

- replies carrying captures missed the forwarding instant at a 600 µs margin, so the default became **1200 µs** (F-56);
- the first exchange after the start gave way to a CAN frame, which cost exactly one underrun per run (F-57).

Both shipped in open-tick **`v0.4.0`** ([open-tick #31](https://github.com/Open-Heavy-Machinery/open-tick/pull/31)), together with the abort's cause in every budget file.

## Where it ended

On 2026-11-28 the closed loop on the board passed **29 of 29 criteria** in six scenarios ([measurements](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/measurements/2026-11-28-hil/README.md)):

- the plant held 750, 1500 and 2100 rpm;
- `hoist_step` dipped to 1267.9 rpm;
- every start of injection landed within **0.0264°** (p99) and **0.0301°** (max) of its angle.

The seventh scenario, `crank_tooth_lost`, runs only in memory, because the bridge removes no tooth. open-crank **`v0.4.0`** and open-tick **`v0.4.0`** were released, both marked Latest.

**Left open at the release:**

- **the BL616 resets its USB about every 15 minutes of hard runs (F-58).** Turning USB power management off did not stop it, and the cause is not known;
- **about one 1 ms run in four ends `degraded`** with 3–4 underruns, from a late wake-up of the sender (F-59). The criteria still hold.

## Check yourself

<details markdown="1"><summary>1. Why does the plant integrate the bridge's own accumulator instead of its own angle?</summary>

So the two angles are identical by construction, tick for tick, from a freshly loaded bitstream. A captured injection's start tick then gives its exact crank angle, with no drift.
</details>

<details markdown="1"><summary>2. How did the harness check find crossed wires without a multimeter?</summary>

The test firmware sends injector k a pulse of k × 100 µs, and the bridge reports each capture's channel and width. Swapped widths name the crossed pair.
</details>

<details markdown="1"><summary>3. The design said 17.3 ms of dead time and the board showed 29–30 ms. What was missed, and what was done?</summary>

That the plant runs up to one step further ahead, and that a capture waits for the next exchange's forwarding cycle as well as its reply. open-tick now declares (H + 1) × step + 2 × cycle + round trip = 31.2 ms. The in-memory model uses 30 steps, the misfire judgement waits 40, and `hoist_step`'s limits were re-derived.
</details>

<details markdown="1"><summary>4. Why were `hoist_step`'s dip and overshoot limits not simply chosen?</summary>

Decision 13: they come from the in-memory model's own result plus 20 %, written before the board run, so the board is judged against a prediction, not a number fitted afterwards.
</details>

<details markdown="1"><summary>5. Why can `crank_tooth_lost` not run on the board?</summary>

The Tang's bridge generates a perfect 60−2 wheel and has no fault that removes a tooth. The scenario runs only in memory, where the edge model can drop one.
</details>

**Sources:** open-crank [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/ARCHITECTURE.md) §4.1, §4.5b, §4.7, [docs/parameters.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/parameters.md), [docs/acceptance.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/acceptance.md), [WIRING-L2.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/platforms/stm32g4/WIRING-L2.md), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/CHANGELOG.md) (v0.3.3, v0.4.0); open-tick [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/CHANGELOG.md) (0.4.0); open-crank #45–#55, open-tick #27, #30, #31; the project's decision log (the Level 2 design) and findings F-44 to F-61, 2026-11-27 and 28.
