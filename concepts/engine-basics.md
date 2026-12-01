# Engine basics: what an engine ECU does

At Level 2 your firmware *is* the engine's ECU. This page explains, from zero, what that job is, using the exact geometry open-crank uses. The numbers are in open-crank's [docs/parameters.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/parameters.md) (Level 2 sections).

## The four-stroke cycle in one paragraph

Each cylinder of a four-stroke diesel goes through intake, compression, power and exhaust: **two crankshaft revolutions, 720°**, per cycle. Near the top of the compression stroke (**TDC**, top dead centre), the ECU injects fuel, which ignites in the hot compressed air and pushes the piston down. In a six-cylinder engine the six power strokes are spread evenly: one every 720° / 6 = **120°**. open-crank's engine fires in the usual inline-six order 1-5-3-6-2-4, with TDCs at 0°, 120°, 240°, 360°, 480° and 600° for cylinders 1, 5, 3, 6, 2 and 4.

At 1500 rpm the shaft turns 25 times a second, so 120° takes **13.3 ms**. Keep that number in mind; it comes back in [The bridge](the-bridge.md).

## Where is the piston? The 60−2 wheel

The ECU cannot see the pistons. It sees a toothed wheel on the crankshaft through a sensor.

- The wheel has 60 tooth positions, 6° apart, with **2 teeth missing**: a **60−2** wheel.
- The gap is the reference. After it, the ECU counts teeth to know the angle within one revolution.
- In open-crank's geometry, the first tooth after the gap begins 60° before TDC 1, so **TDC 1 is the start of tooth 10**. The gap lies 48°–60° after the previous TDC, away from every injection.

The gap is easy to spot by timing alone: it lasts **three** tooth pitches. The reference ECU calls an interval a gap when it is more than 1.5× the previous one, and confirms it when the next is less than 0.5× the gap.

## Which revolution? The cam

The crank wheel repeats every 360°, but the cycle is 720°: TDC 1 at the end of compression and "TDC 1" at the end of exhaust look identical on the crank. Firing on the wrong one burns nothing.

The **cam** shaft turns at half the crank's speed, and its sensor gives **one pulse per cycle**. In open-crank it is high from 90° to 120° of the 720° cycle, in the first revolution, away from the gap. A cam pulse seen within ±30° of where it belongs tells the ECU which revolution it is in.

## Synchronisation: from nothing to "I know where every piston is"

The reference ECU's wheel logic has four states:

```
NONE --(edges)--> SEEKING --(a gap, then another exactly 58 teeth later)--> CRANK --(the cam in its window)--> FULL
CRANK, FULL --(a gap where none belongs | no gap where one belongs | cam wrong 2 cycles running)--> SEEKING
any --(no tooth for 100 ms)--> NONE
```

- **CRANK:** the angle within one revolution is known.
- **FULL:** the phase of the 720° cycle is known as well. **No fuel outside FULL.**

**How fast must it sync?** The design asked for at most three revolutions from any starting angle. The first version, reasoned for the typical case, took about **3.4 revolutions** in the worst one (finding F-50). The fix was to **remember a cam pulse seen while counting teeth**, so that FULL comes at the second gap. A test now sweeps the starting angle in 5° steps; the worst case is 2.5 revolutions. The lesson the project wrote down: **a bound written into a decision gets a worst-case test before it is called met.**

## Firing an injector

For each cylinder the ECU must decide **when** to start the injection and **how long** to hold it.

- **When.** A fixed start of injection **10° before TDC** (`soi_btdc_deg`). Real ECUs use timing maps; open-crank's plant does not model the effect of timing, so a map would be untestable here.
- **How long.** The width sets the fuel. open-crank's linear injector model: nothing below a **200 µs** dead time, and **1600 µs** more for 100 % fuel. Full load is therefore a 1.8 ms pulse, about 16° at 1500 rpm.
- **Where it counts.** The plant credits an injection to a cylinder only if it **begins between 40° before and 20° after that cylinder's TDC** and arrives on **that cylinder's channel**.
  - An injection on the wrong cylinder, or 360° off, burns nothing.
  - A window that closes without an injection is a **misfire**.
  - Fire wrongly and the engine does not run, which is the point.

**On the board, a timer fires the injector, not the interrupt.** The reference ECU on the NUCLEO-G431KB works like this:

1. TIM2 (32 bits at 170 MHz) captures the crank and cam edges. Its interrupt runs the wheel logic, which computes **one tooth ahead** which injector to arm, with what delay and width.
2. The injector pulse itself is a one-pulse timer (TIM1, TIM3 or TIM4), **started in hardware by the crank edge** (`tim2_trgo` → `tim_itr1`).

So no injector edge depends on interrupt latency. In open-crank's measurements the start of injection lands within **0.0066°** (p99) of its angle at fixed speeds, and within **0.0264°** (p99) in the closed loop. The budget is 0.1°. A constant 265 ns lag between the bridge's crank edge and the captured injection is a known limit (F-61), worth 0.004°.

## Holding a speed: the governor

The other half of the ECU runs every 10 ms in the main loop:

- **low idle (750 rpm)** on its own, or the speed asked for in a valid TSC1 from the machine controller (checksum and counter checked, 200 ms timeout), clamped to 750–2100 rpm;
- a **PI controller** (kp 0.10, ki 0.30, with anti-windup) turns the speed error into a fuel percentage, which becomes a pulse width;
- start fuel until the engine runs; an **overspeed trip at 2400 rpm**, latched until the engine stops;
- it sends **EEC1** with the speed it measures over the last 120°, one firing interval, so the measurement carries no cylinder ripple.

This is the same governor as the Level 1 simulated engine ECU, in `float` instead of `double`, and a test checks that the two agree.

**The hand-over between the two halves** is the platform's job: the wheel's status is copied with the interrupt masked, and the commanded width is one 32-bit store.

## The clock the ECU counts with

The NUCLEO runs from its internal RC oscillator (HSI), not a crystal: the crystal's solder bridges are open by default. Against a host clock it runs **−2658 ppm** slow, so the ECU reads 1500 rpm as about 1504 and its pulses come out 0.27 % long (F-22). It also has about 200 ppm of short-term noise (F-49).

The project chose to **declare the bias rather than solder**. The in-memory loop models it, and the fidelity contract states it (crank `jitter_ns` 520 in the bridge's file).

## Check yourself

<details markdown="1"><summary>1. Why does an engine ECU need the cam at all, if the crank wheel already gives the angle?</summary>

The crank wheel repeats every revolution, but the four-stroke cycle is two revolutions. Only the cam, at half speed, says whether this TDC 1 ends compression or exhaust.
</details>

<details markdown="1"><summary>2. How does the ECU recognise the gap on a 60−2 wheel?</summary>

By timing: the gap spans three tooth pitches. The reference calls an interval a gap when it exceeds 1.5× the previous one, confirmed when the next is below 0.5× it.
</details>

<details markdown="1"><summary>3. The ECU injects at the right crank angle but in the wrong revolution. What does the plant do?</summary>

Nothing burns. The injection begins 360° away from that cylinder's compression TDC, outside its window of −40°/+20°, and the window closes as a misfire.
</details>

<details markdown="1"><summary>4. Why does the injector pulse come from a hardware timer started by the crank edge, rather than from the interrupt?</summary>

So its timing does not depend on interrupt latency. The interrupt only computes, one tooth ahead, what to arm. The result is a start of injection within thousandths of a degree.
</details>

<details markdown="1"><summary>5. At 1500 rpm, how long between two firings of a six-cylinder four-stroke?</summary>

120° of crank at 25 rev/s: 13.3 ms.
</details>

**Sources:** open-crank [docs/parameters.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/parameters.md) (Level 2 plant, in-memory loop, reference engine ECU), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/ARCHITECTURE.md) §4.1, §4.5b, §4.7, [platforms/stm32g4/README.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/platforms/stm32g4/README.md) (the engine ECU); open-crank #50 (plant), #51 (ECU logic), #54 (ECU on the board), #55 (closed loop).
