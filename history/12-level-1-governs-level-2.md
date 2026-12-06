# 12. Level 1 governs Level 2 (2026-12-05)

**Covers:** open-crank v0.8 (a machine controller and an engine ECU as devices under test in one loop, and the reference controller's anti-stall) and its `v0.8.0` release. open-tick did not change: open-crank v0.8.0 is built on open-tick v0.5.0. **Before:** [11. A ship's power plant](11-a-ships-power-plant.md). **Next:** [13. The crane's kinematics](13-the-cranes-kinematics.md).

## The problem

Up to v0.7 each level was tested with the other side simulated. At Level 1 a machine controller asked a simulated engine ECU for speed. At Level 2 an engine ECU on the board ran the engine from the crank and cam, and a reference controller inside the host's loop asked it for speed. No run had both devices under test at once: a controller sending TSC1 to an engine ECU that answers from its own firmware.

The design session found a second problem, in memory, on `v0.7.0`. On the crane `single`, the hoist lever stepped from 0 to 100 % at 750 or 1000 rpm with 250 or 300 bar on the hook. Within 1.1 s the engine fell to 386–399 rpm, because the turbocharger had not yet built boost, and the reference controller stopped in FAULT stall (F-98). Until then no scenario had driven the engine into a stall, and `docs/safety.md` said so.

open-crank v0.8 asked two questions:

1. Can both levels be devices under test in one run, each graded by its own criteria, on the board?
2. Can the reference controller keep the engine running through a lever step, as a crane's control does?

## The design: one session, before any code

The design was settled with the maintainer in one session, with nothing built, as for v0.5 to v0.7. The decisions that shaped v0.8:

| Decision | Why |
|---|---|
| **The controller runs on the host,** as its own process on the CAN bus, governing the physical reference ECU on the NUCLEO-G431KB | it leaves the board's harness untouched, and the governing logic is the same `portable/machine_ctrl` on the host or on a board. What a second board proves (its timing, its CAN path, its watchdog, its port) belongs to v1.0, "everything together on the board" |
| **The machine is `single`,** with today's hoist pump and no new load | the stall already happens on it |
| **Anti-stall on the engine's speed,** a power cap and a ramp on the pump command; the limit always wins over the lever | the sources read limit a crane engine's load at the pump, not at the engine. Liebherr's LTM 1130-5.1 drives its pumps with "power control"; O&K's limit-load control (EP 0 497 293) uses the engine's speed as an indirect measure of its power; Sany's patent (WO 2013/007120) caps the pump from the engine's power at its speed. None uses the torque the engine ECU reports |
| **The torque the ECUs report is written down as a limit,** not used | the two engine ECUs fill SPN 512 and 513 differently (F-99). Which one is right for the API is v1.0's decision |
| **Two sets of criteria in one run, each naming the device it grades** | a failed run must say whether the ECU or the controller failed |
| **The reference ECU is not touched** | the controller is the device that changes; changing both at once would leave a failure with two suspects |

The maintainer gave his yes for `portable/machine_ctrl` only, by the project's rule that `portable/` changes need it. `portable/engine_ecu` stayed as it was.

## Building it: one pull request with a task list

The maintainer prefers one pull request with a task list to many small ones. v0.8 was built in [#82](https://github.com/Open-Heavy-Machinery/open-crank/pull/82), in five tasks, after a step 0 that brought the public pages up to the design (open-wiki [#11](https://github.com/Open-Heavy-Machinery/open-wiki/pull/11), the website [#22](https://github.com/Open-Heavy-Machinery/open-heavy-machinery.github.io/pull/22)):

1. **The external-controller mode.** The Level 2 loop now has four modes: the controller internal or external, by the ECU internal or external. In memory both stay internal and deterministic. On `vcan` the ECU stays in memory and `open-crank-mc` runs as another process. On the board both are external. A test checks that two host processes share one interface, through SocketCAN's local loopback.
2. **The law,** in `portable/machine_ctrl`.
3. **The scenarios, the Level 1 criteria and two safety requirements,** SR-36 and SR-37.
4. **The board.**
5. **The ROADMAP's exit criteria, the CHANGELOG and the README.** The release followed in [#83](https://github.com/Open-Heavy-Machinery/open-crank/pull/83).

## The law

Every 10 ms, the reference controller now does five things on top of what it did:

- **Anti-stall.** The deficit is its own speed request minus the engine speed EEC1 reports. When the deficit exceeds 120 rpm while the pump is commanded, the pump's limit falls at 300 %/s towards 20 %. Below a deficit of 40 rpm it recovers at 20 %/s. The hysteresis keeps it from chattering.
- **A power cap.** The engine's full-load torque at its current speed, from the profile's curve, over the pump's torque at full displacement and relief pressure, 743 Nm. The pressure is not on the bus, so the worst case is used. On `single` the engine gives at least about 950 Nm from 600 rpm, so the cap never binds. A unit test with a 1900 Nm pump makes it bind, so that its mutation can be killed.
- **A ramp.** The pump command rises at most 50 %/s and falls at once.
- **A work speed.** While the lever asks for flow, the controller asks the engine for at least 1000 rpm, as a crane's control raises the diesel's speed with the pumps (LTM 1130-5.1: LICCON's "additional speed control"). Why this was needed is under "What broke".
- **The lowest limit wins.** The effective limit is the lowest of limp-home, anti-stall and the power cap, and the pump command never exceeds it or the lever.

FAULT stall, at 400 rpm, stays as the last resort. There is no new DTC: the limit shows on the bus as a pump command below the lever, and both are frames.

Every value is a Choice or an Estimate with its reason, found by sweeping the lever steps in both models and checked by a test. Two examples: the ramp is 50 %/s because at 100 %/s the 1000 rpm steps still stalled; `as_on_rpm` is 120 because the ramp's own dip at 1000 and 1500 rpm stays under it, so the limit engages only where it must.

## Two sets of criteria

The new scenarios step the lever from 0 to 100 % at 8 s and release it at 18 s: at 750 rpm with 250 and with 300 bar, at 1000 rpm with 300 bar, and at 1500 rpm, where the limit should not engage. The 1500 rpm one also holds the lever at 50 % for a while, so that a pump command above the lever cannot hide behind a full lever.

In one run, the ECU's criteria of v0.4 grade the ECU: every injection in its window, the first one within 3.5 revolutions, no misfire, the requested speed held. New criteria, `LV1` to `LV6`, grade the controller, all read from its frames:

- it never enters FAULT (its DM1's red lamp);
- the engine stays at or above `rpm_min`, 600 rpm, through the step and the release;
- its pump command is never above the lever;
- a deficit above 120 rpm is answered by a pump command below the lever within 100 ms;
- the lever's flow is delivered within 8 s of the step;
- in the 1500 rpm control, the pump reaches the lever 2.5 s after the step, at its ramp's rate, and the limit never engages.

**Some criteria compare two observables.** The oracle's terms compare an observable with a number. So the loop derives new observables, such as the pump command minus the lever and the request minus EEC1's speed. Six were added, 13 of the 16 that open-tick allows per table (F-92), so open-tick did not change.

## What broke

- **A limit cycle no law could fix (F-101).** With the first parameters, the Level 2 loop at 750 rpm and 300 bar fell to 422 rpm while Level 1 held. A probe with no controller law, the lever ramped slowly to full load, found the cause. The reference ECU's governor and the bridge's delay from the ECU to the plant, 30 steps, go into a limit cycle at low speed under a heavy pump load: at 750 rpm above about 410 Nm, between 478 and 1147 rpm at 633 Nm. At 1000 rpm the full 743 Nm is stable. With the delay at 5 steps it is stable too, and halving the governor's gains makes it worse, so the delay is the cause. The Level 1 SIL, with no such delay, is stable. The maintainer chose the work speed, over keeping 750 rpm as a stated limit or changing the reference ECU.
- **A threshold set too late.** The ROADMAP asked for the engine speed threshold to be written before the first run. `rpm_min` was set after the first run with the law and before the tuning, at the controller's own `running_rpm`, 600 rpm. The ROADMAP's criterion and the pull request say when it was really set.
- **Anti-stall at start-up.** The controller raises its speed request at start-up, and the deficit engaged the limit with no pump commanded. The anti-stall now engages only while the pump is commanded.
- **A misfire criterion caught a fuel cut.** At 750 rpm, when the full load goes at once on release, the governor cuts the fuel for up to 1.3 s on the overshoot. A cut is not a misfire, and the window of the criterion that counts misfires after the release now starts 2.5 s after it.
- **Mutants that survived.** A mutant that let the pump command exceed the lever survived the full-lever scenarios: with the lever at 100 % there is nothing above it. The 50 % lever phase was added to the 1500 rpm scenario, and it is killed. Every mutation and every acceptance mutant is now killed: 194 mutations and 24 acceptance mutants.
- **A stale mutation.** A mutation written against an older shape of the oracle's decoder no longer found its pattern after the decoder changed, and the mutation job failed on it. Its pattern was updated.

## On the board

The NUCLEO-G431KB ran the reference ECU, and the Tang Nano 20K the bridge, as in v0.4. On the host, `open-crank-hil` ran the plant in hard runs at 1 ms, without a controller of its own, and `open-crank-mc` ran as its own process on the same CAN interface ([measurements](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.8.0/docs/measurements/2026-12-05-v08-board/README.md)). `hilrun.py --mc` starts a fresh controller for each scenario and logs the bus with the kernel's timestamps.

- **74 of 74 criteria passed in ten scenarios,** the four lever steps among them. The engine's minimum during the step was 747.9, 888.2 and 1413.5 rpm at 750, 1000 and 1500 rpm, as in memory.
- **The controller's TSC1 period on the bus** was 10.00 ms at p50 in every run, 10.15–10.20 ms at p99 and 12.75 ms at most. The controller runs on a desktop kernel, and its jitter is reported, not hidden.
- **No hard run was degraded.** One aborted 8 s in: the Tang's BL616 reset its USB, and the kernel logged the disconnect in the same second. That is a known open item of Level 2. The run was retried, and both runs are kept.
- **Before the run, the Tang was found behind two hubs again** (F-23). It was moved back to a root port, and `meta.txt` now records the hubs between the root and the bridge.

## Where it ended

open-crank **`v0.8.0`** was released on 2026-12-05 ([#83](https://github.com/Open-Heavy-Machinery/open-crank/pull/83)). All four exit criteria of v0.8 are met:

1. In memory and on `vcan`, the lever steps pass both sets of criteria: no FAULT, the engine at or above 747 rpm at 750, 887–899 at 1000 and 1414–1422 at 1500, against 278–370 rpm and FAULT with `v0.7.0`'s controller. Every trace with no lever step is byte-identical to `v0.7.0`'s. The 18 with a lever step changed, because the pump now ramps, and each is listed.
2. Tests for the anti-stall, the power cap, the ramp and SR-36 and SR-37, each with a mutation the tests kill.
3. On the board, with the controller as its own process: both sets pass, and the TSC1 period, the budget and the degraded runs are measured.
4. The torque reporting is written as a limit, and `safety.md` no longer says that no scenario drives the engine into a stall.

**Left open at the release:**

- **the controller runs on the host,** not as firmware on a second board: v1.0;
- **the work speed keeps the lever steps away from F-101;** the reference ECU and the bridge are unchanged;
- **the power cap binds only in a unit test,** not on `single`;
- **one hydraulic consumer:** no slewing, no telescoping, no sharing between them;
- **the ECUs' torque reporting differs** (F-99).

## Check yourself

<details markdown="1"><summary>1. Why does the anti-stall act on the pump and not on the engine?</summary>

Because the pump is where the load comes from, and the controller commands it. Every source read limits a crane engine's load at the pump: Liebherr's power control, O&K's limit-load control on speed, Sany's cap from the engine's power at its speed. The engine ECU only governs speed; asking it for more cannot create torque the turbocharger has not built yet.
</details>

<details markdown="1"><summary>2. Why speed and not the torque the engine ECU reports?</summary>

The speed is in EEC1 from both engine ECUs in the same units, and a falling speed already means the engine cannot carry the load. The torque is not: the reference ECU reports its governor's fuel share in SPN 512 and 513, while the simulated one reports torque over the reference torque (F-99). A law on reported torque would behave differently against the two.
</details>

<details markdown="1"><summary>3. Why does each criterion name the device it grades?</summary>

With two devices under test in one run, a failure must point at one of them. A misplaced injection is the ECU's; a pump command above the lever is the controller's. The ECU's criteria of v0.4 stay as they were, and the new ones read only the controller's frames.
</details>

<details markdown="1"><summary>4. The 750 rpm steps needed a work speed. Why not tune the anti-stall harder instead?</summary>

Because the problem was not the controller. With no law at all, the ECU's governor and the bridge's 30-step delay oscillate at 750 rpm under the pump's full load (F-101). No limit on the pump removes that without also refusing the flow. A crane's control raises the diesel's speed with the pumps, and at 1000 rpm the loop is stable.
</details>

<details markdown="1"><summary>5. The controller's TSC1 period on the bus reached 12.75 ms at most. Is that a failure?</summary>

No criterion fails on it. The engine ECU accepts a request up to its timeout, and the controller runs on a desktop kernel at 10 ms on its own clock, not synchronised to the plant. The figure is reported so that the controller's timing is known; on a second board, in v1.0, it would be measured again.
</details>

**Sources:** open-crank [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.8.0/CHANGELOG.md) (v0.8.0), [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.8.0/ROADMAP.md) (v0.8), [docs/safety.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.8.0/docs/safety.md) (SR-36, SR-37), [docs/acceptance.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.8.0/docs/acceptance.md) ("Level 1 governs Level 2"), [docs/bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.8.0/docs/bus-interface.md) (the torque limit), [docs/parameters.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.8.0/docs/parameters.md), [docs/measurements/2026-12-05-v08-board/](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.8.0/docs/measurements/2026-12-05-v08-board/README.md); open-crank #81–#83, open-wiki #11, website #22; the project's decision log (the v0.8 design), 2026-12-05.
