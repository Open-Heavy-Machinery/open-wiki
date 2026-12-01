# The bridge: putting an engine on the pins

At Level 2 the engine ECU expects crank-wheel edges with microsecond timing, and the plant that decides the crank's speed runs on a PC behind USB. open-tick's **bridge**, a Tang Nano 20K FPGA board, joins the two. This page explains how, and what it costs. The contract itself is open-tick's [docs/bridge-protocol.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/bridge-protocol.md).

## Why an FPGA, and why the plant stays on the PC

**The usual HIL split is: the plant on a CPU, the timing on a signal generator.** The plant's equations (a few states at 1 kHz) are cheap on a PC. What a PC does badly is produce many edges with microsecond jitter, all at once.

The edge rates are not the hard part: a 60−2 wheel at 2400 rpm gives a tooth every 417 µs. The hard part is the **number of independent timed channels** Level 2 needs at the same time:

- a crank and a cam out;
- six injector captures in;
- four analog outputs;
- room for a second engine later.

Many parallel channels, each with its own timing, is what an FPGA is for. The Tang Nano 20K (Gowin GW2AR-18, 27 MHz crystal) is a hobby board. Its gateware is built with an **all-open toolchain** (yosys, nextpnr, Apycula, installed from pip and pinned by SHA-256), and the same sources give the same bitstream on different PCs.

## What the bridge does on its pins

**Crank and cam, by DDS (direct digital synthesis).**

- A **48-bit phase accumulator** gains `crank_phase_inc` on every 27 MHz tick, and 2⁴⁸ is one 720° cycle.
- Its top bits index the pattern tables: the 60−2 wheel over 360° and the cam over 720°.
- The host sends a new increment every step (1 ms), and the bridge integrates it in between. The edges therefore stay phase-continuous at any speed, although the plant only steps every millisecond.
- **Why 48 bits.** The first recommendation was 32 bits, which gives only 0.754 rpm per step of the increment (F-25). 48 bits gives 1.15 × 10⁻⁵ rpm.
- **The plant keeps the same accumulator** with the same quantised increment, so its angle equals the bridge's tick for tick from a freshly loaded bitstream. A captured injection's start tick gives its exact crank angle.

**Captures.** Each injector line is timestamped on the bridge's clock: channel, start tick, width in ticks. The captures go back to the host, which places them on the plant's angle.

**Analog outputs:** four sigma-delta channels, filtered on the DUT's side. On the reference bench two are wired and none is measured yet; no firmware reads them *(planned)*.

## The link: a BL616 that sets the architecture

The Tang's USB port is a **BL616** microcontroller running Sipeed's closed firmware, which presents itself as an FT2232 serial adapter. Two spikes on 2026-11-26 measured it before any design was fixed:

- **The round trip is about 6 ms at every baud rate** from 115 200 to 3 000 000 (F-2). That points at the firmware, not the wire.
- **Sustained traffic in both directions loses data and can hang the BL616** until it is unplugged (F-1).
- **Replies wait for a forwarding instant on a cycle of about 6 ms** (5 999.3 µs), while requests arrive almost at once (F-14, F-27). It took splitting the delay by direction to see that the link is asymmetric.
- About **448 B per direction** fit in one exchange (F-13).

A 6 ms round trip cannot carry a 1 ms step, so the design that followed (open-tick v0.4) has three parts.

1. **The bridge owns time.** In a hard run, the bridge's 27 MHz tick is the one authoritative clock, and the PC follows it.
2. **The host looks ahead.** The PC computes the plant **H steps ahead** of the bridge and keeps the bridge's setpoint buffer near H. **H = 16 ms by default.**
3. **Only the host starts an exchange,** one request and one reply, a ping-pong. The link is never busy in both directions at once.

**Why H = 16.** With the host in C and every CPU busy, H = 12 gave 1.1 % of steps without a setpoint and H = 16 gave one in 60 000 (F-16, F-33). Under load the Linux scheduler wakes a normal sender up to about 2 ms late.

**An underrun** is a step that finds the buffer empty. The bridge **holds the last setpoint**, so the wheel keeps turning smoothly, and counts it; a run with any underrun is **degraded**. A longer silence (100 ms) is a lost link: the bridge stops its outputs and the run is **aborted**.

**Scheduling against the cycle.** If the host times each request to arrive just before the BL616's next forwarding instant, the reply comes back at that instant. The round trip then falls from up to 6 ms to about 0.6–0.8 ms.

- The margin before the instant was 600 µs at first.
- It became **1200 µs** in v0.4.0, when replies carrying captures were found to miss the instant (F-56).

## Clock mapping: whose time is it?

The PC timestamps CAN frames with the kernel's clock, and the bridge counts ticks. To put both on one axis, every exchange is a timing sample:

- T1: the host sends;
- T2: the bridge receives;
- T3: the bridge replies;
- T4: the host receives.

From these, offset = ((T2 − T1) + (T3 − T4)) / 2, with an error bound of half the round trip minus the bridge's own time. The host fits a line (offset and drift, about −6 ppm) through the best samples.

Three lessons are written into the protocol:

- **On an asymmetric link the symmetric offset is biased** by half the difference between the directions. Setpoints aimed with it arrived 3 steps late. They are now aimed from the fast direction: T2 + (now − T1) (F-28).
- **The bound published is still the symmetric one,** which holds whatever the link. It is measured in every run (`bus_clock_err_ns`), never assumed.
- **One rare sample can set a whole run's bound.** About one read in 10 000 of the kernel's REALTIME clock was interrupted for 12–20 µs, which made that step's error 19.3 µs. A sample wider than 2 µs is now read again, then dropped, and the error fell to 0.2–1.4 µs (F-39).

## The price: dead time

Everything the DUT does reaches the plant late. A capture waits for the next exchange (the plant is up to H + 1 steps ahead of the bridge), and for the next forwarding cycle, and for a round trip:

**DUT-to-plant delay = (H + 1) × step + 2 × cycle + round trip = 31.2 ms** at 1 ms steps (`otk_hard_dut_to_plant_ns()`).

That formula is itself a correction. It was first declared as H plus a round trip, 17.3 ms. The first closed-loop runs on the board showed captures arriving 29–30 ms late, and the declaration and the plant's misfire judgement (now 40 steps) were changed to match (F-55).

**What it means for the engine.**

- A real diesel turns an injection into torque in about 4–5 ms.
- **Mean-speed control is faithful** within the dead time: 6–18° of extra phase lag at 1–3 Hz, which is declared.
- **Per-cylinder dynamics are not.** At 1500 rpm a cylinder fires every 13.3 ms, so one injection's torque would land in the next cylinder's interval. This is why the Level 2 plant stays a mean-value model.
- Only a link without the BL616's 6 ms cycle (an FT232H, parked as a deferred improvement) would remove most of it.

## The fidelity contract: refuse what cannot be faithful

"The microcontroller cannot tell the difference" is true only within limits, so open-tick makes the limits explicit.

- **The machine** declares, per signal, what it needs: rate, resolution, latency, jitter, logic level. open-crank's file is `sim/l2/fidelity.csv`.
- **The bridge** declares what it guarantees, with **measured numbers only**: `gateware/tang_nano_20k/fidelity.csv`.
- **Before the bridge is even opened, the runner checks one against the other** and refuses a run that cannot be faithful (exit 5), naming the signal and the number.

The rationale is VISION's: a DUT must not pass against a degraded reality without anyone knowing.

**Every hard run writes a budget file:**

- every timing quantity, declared against measured, each marked within or not;
- the run's result: `ok` (exit 0), `degraded` (3) or `aborted` (4);
- since v0.4.0, on an abort, its cause.

## What is still open

- **The BL616 resets its USB** about every 15 minutes of hard runs (F-58). Keeping USB power management off did not stop it; a powered hub is next.
- **About one 1 ms run in four ends degraded,** with 3–4 underruns from a late sender wake-up (F-59). The criteria still hold.
- **The clock mapping's bound under full load** measured once at 1469 µs against 500 µs stated for a quiet host (F-45).

## Check yourself

<details markdown="1"><summary>1. Why does the host compute the plant ahead of the bridge instead of exchanging one setpoint per step?</summary>

The BL616 link has a round trip of up to about 6 ms and at most one exchange per 6 ms cycle, while a step is 1 ms. The host sends batches of setpoints H steps ahead (16 by default), and the bridge applies one per step on its own clock.
</details>

<details markdown="1"><summary>2. What does the bridge do when a step finds its buffer empty?</summary>

It holds the last setpoint, so the crank keeps turning smoothly, counts an underrun, and reports it. The run is then degraded. After 100 ms without a valid request it aborts and puts its outputs at rest.
</details>

<details markdown="1"><summary>3. Why is the accumulator 48 bits and not 32?</summary>

With 32 bits, one step of the increment is 0.754 rpm, too coarse to follow the plant. 48 bits gives 1.15 × 10⁻⁵ rpm per step, and up to 49 438 rpm.
</details>

<details markdown="1"><summary>4. Why is Level 2's plant faithful for speed control but not for per-cylinder torque?</summary>

The DUT-to-plant delay is about 30 ms. That adds acceptable phase lag to a 1–3 Hz speed loop, but it is longer than the 13.3 ms between firings at 1500 rpm, so one cylinder's torque would land in another's interval.
</details>

<details markdown="1"><summary>5. What happens if open-crank asks the bridge for a capture rate the bridge's file does not guarantee?</summary>

The fidelity check refuses the run before the bridge is opened (exit 5), naming the signal and the number that fails.
</details>

**Sources:** open-tick [docs/bridge-protocol.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/bridge-protocol.md) §1–§9 and "Measured link", [VISION.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/VISION.md) §5.2–§5.4, §8, [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/CHANGELOG.md) (0.4.0); open-crank [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/ARCHITECTURE.md) §4.1, §5; open-tick #19–#31; open-crank #55.
