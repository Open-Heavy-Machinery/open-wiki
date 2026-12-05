# 11. A ship's power plant (2026-12-05)

**Covers:** open-crank v0.7 (the electrical plant of a ship, a power management system as the device under test, and the load port) and its `v0.7.0` release. open-tick did not change: open-crank v0.7.0 is built on open-tick v0.5.0. **Before:** [10. A marine two-stroke](10-a-marine-two-stroke.md). **Next:** [12. Level 1 governs Level 2](12-level-1-governs-level-2.md).

## The problem

Up to v0.6 every load in open-crank turned one engine: the hoist pump turned engine A, and the propeller turned the two-stroke's shaft. On `twin` and `mixed` the two engines shared a bus, but nothing physical joined them.

A ship's electrical plant joins them. Its generator sets run in parallel on one bus. Each set's power depends on how its rotor angle sits against the bus, and the governors share the load between them. That makes it the first model in the project that **returns a torque to several engines from their states.** A co-simulator does the same: after v1.0, MuJoCo's crane is meant to put a torque back on the engine's shaft.

open-crank v0.7 asked two questions:

1. Can a power management system (PMS) be practised against the bench, as a machine controller and a bridge remote control already could?
2. Can the contract every load meets be written down before anything external has to meet it?

## The design: one session, before any code

The design was settled with the maintainer in one session, with nothing built, as for v0.5 and v0.6. The same session fixed the order to v1.0 (chapter 13). The decisions that shaped v0.7:

| Decision | Why |
|---|---|
| **The plant is the SHUREI II's:** four generator sets on one main switchboard | it continues v0.6's ship. The ClassNK register's entry, read by the maintainer, gives four AC generators of 4,620 kVA in all, so about 1,155 kVA each. The register does not name the sets' engines |
| **Each set is the existing four-stroke kind of engine,** with a new profile (`aux4s`), not a new kind | a generator set's engine has no physics the four-stroke model lacks. v0.7 tests the loads and the coupling between engines, not the plant interface |
| **The device under test is a PMS.** To each set it sends TSC1 in speed mode; for the breakers and the switchboard it uses open-crank's own messages, `OC_EP_*` | TSC1 is standard and already built. J1939 does have generator-set messages, but the manual read lists them without most of their resolutions, and the standard that defines them is paid for. So the switchboard's messages are open-crank's, documented as such, like v0.6's `OC_ME_*` |
| **Frequency, active power and synchronising only.** The voltage regulators are taken as ideal; reactive power is out | that is what a PMS acts on through the governors. Voltage would be a second model, and leaving it out is a stated limit |
| **TSC1 to each set every 20 ms, two sets per 10 ms step** | so that one step's frames fit the reference board's three transmit buffers. The 20 ms is a Choice with that reason, not a J1939 rate |
| **A reference PMS in `portable/`,** with a board exit criterion | as before: the project's own firmware must pass its own criteria on the board |
| **The load port is written down** in v0.7, with the pump, the propeller and the electrical plant behind it | the electrical plant is the first load on several engines, the shape of the post-1.0 co-simulation. Writing the contract now, in deterministic C, rehearses it |
| **No shaft generator, one bus only** | a shaft generator would put two kinds of engine on one machine. One bus means no bus-tie, no shore connection and no emergency generator. Each is a stated limit |
| **When the switchboard's status is lost, the PMS holds its last requests and sends no order** | v0.6's reasoning again: on a ship, acting blind on a communication fault can be the dangerous choice. It is the project's design, not a rule quoted from a class society |

**What no public source gave.** The sets' engine, the bus frequency and voltage, the power factor and every figure of the generators are Estimates, each with its reasoning in open-crank's `docs/parameters.md`. So is every setting of the PMS. Two sources were read and cited, not copied: Cummins' seminar "Basics of Paralleling" and the Basler DGC-2020 manual. Cummins gave the principles: the governors share the kW, a synchroniser only adjusts their set points, and load demand starts and stops sets. It gave no synchronising window, so the windows are Estimates. The bus runs at 60 Hz, an Estimate too: no source read gives the ship's frequency.

## Building it: seven pull requests, the release included

1. **The scope** ([#72](https://github.com/Open-Heavy-Machinery/open-crank/pull/72)): ROADMAP v0.7 with six exit criteria, and v0.8 to v1.0 written. open-rig's ROADMAP took the same order (open-rig [#6](https://github.com/Open-Heavy-Machinery/open-rig/pull/6)).
2. **Four engines and a fallback speed** ([#73](https://github.com/Open-Heavy-Machinery/open-crank/pull/73)): `engine3.*` and `engine4.*`, with their own links and trace columns. Without a fresh TSC1, an engine now holds its `fallback_rpm`. A generator set must hold its rated speed when its PMS goes quiet, or the bus collapses. Every earlier engine's fallback is its low idle, so none of their traces changed.
3. **The load port and the electrical plant** ([#74](https://github.com/Open-Heavy-Machinery/open-crank/pull/74)): `load.h`, with the pump and the propeller moved behind it, then `sim/elec` and the machine `power` as profiles.
4. **The switchboard on the bus** ([#75](https://github.com/Open-Heavy-Machinery/open-crank/pull/75)): `OC_EP_BREAKER` from the PMS, with a counter and a checksum; `OC_EP_STATUS` and `OC_EP_GEN` from the switchboard at `0x50`, every 100 ms; the DBC; and an overload trip.
5. **The reference PMS** ([#76](https://github.com/Open-Heavy-Machinery/open-crank/pull/76)): `portable/pms_ctrl`, start and stop orders in the breaker message, seven scenarios in `scenarios/power/`, and requirements SR-26 to SR-35.
6. **The PMS on the board** ([#77](https://github.com/Open-Heavy-Machinery/open-crank/pull/77)), then the release ([#78](https://github.com/Open-Heavy-Machinery/open-crank/pull/78)). After it, [#79](https://github.com/Open-Heavy-Machinery/open-crank/pull/79) recorded the maintainer's yes to `pms_ctrl`'s MISRA deviation.

## The electrical plant

`sim/elec` is mean-value, like the engines. There is one bus with a frequency, and up to four generators.

- **Each closed generator is coupled to the bus** by a linearised synchronising power, proportional to its angle against the bus, and a damping power, proportional to its slip. Both are integrated by a symplectic Euler step. A test shows the swing stays bounded at the bench's 10 ms step: two undamped sets keep it within ±5 % over 60 s, and with the profile's damping it falls below 5 % within 5 s.
- **The governors share the load by droop:** each set's speed falls a little as its fuel rises, so sets on one bus settle where their loads balance. A test written before the first run: four equal sets each carry their share within 2 % of rated kW.
- **Each breaker has a synchronism check.** A close onto a live bus is refused outside a window of slip and angle. A close onto a dead bus is allowed one set at a time, near rated frequency.
- **Protections:** reverse power trips a set driven as a motor, after a delay; an overload above 102 % of the closed sets' rating for 10 s opens the most loaded set; a set beyond 90° from the bus, the linear model's limit, opens at once as a pole slip.
- **The load** is essential and non-essential, follows the frequency, and its non-essential part can be shed. With no set closed the bus is in blackout.

## The PMS

The reference PMS (`portable/pms_ctrl`) runs every 10 ms, like every reference controller, and returns at most four frames a step.

- **After a blackout** it sheds the non-essential load and starts two sets. The first one up to speed closes onto the dead bus, and the second synchronises.
- **To synchronise** it steers the incoming set's slip so that its angle drifts into a window inside the switchboard's. It orders the close only inside that window. On the bench this takes about 10 s.
- **To share** it applies one trim to every online set to bring the bus back to 60 Hz. Each set then gets its own small correction towards the mean load.
- **On load** it starts a standby set above 85 % of the online rating for 5 s. It unloads and stops one when the load stays below 70 % of the rating without it for 20 s.
- **It sheds** the non-essential load when a set is lost, at a blackout, or after 2 s of overload. It restores only a shed it ordered itself.
- **Its alarms** go in its own DM1: the switchboard's status lost, a set not under its TSC1, a set's EEC1 lost, a set failed.

**The switchboard is a node on the bus.** Until v0.7 only engines sent frames. Now the machine itself has an address, a link and frames. Each set also has a local panel in the switchboard, which carries out the PMS's start and stop orders on that set's engine.

**The oracle reads the plant too.** A PMS's criteria are about the bus as much as about its own orders: the frequency, the breakers, the shedding. So `power` has a table of fifteen observables of its own, fed with the switchboard's frames as well as the PMS's. open-tick allows sixteen per table, so open-tick did not change.

## The load port

Exit criterion 6 asked for the contract every load meets, written in ARCHITECTURE §4.6. A load runs once a step, after the engines' control units and before their physics. It reads the engines' signed speeds from before the step and the scenario's signals. It advances its own state and writes the torque it puts on each engine it turns. It has no I/O, no clock and no allocation, so the same inputs give the same torques. There are three kinds, a tag and a union like the plant interface (D20): the pump, the propeller and the electrical plant.

The pump and the propeller moved behind the port first, and every trace of every earlier machine stayed byte-identical: 40 scenarios. The same section lists, marked *(planned)*, what an external physics engine would still need from the port: a step of its own, signals and trace columns of its own, proven determinism, and more than the speeds if it needs the engine's angle.

**Exit criterion 2 asked for a written list** of what the electrical plant forced to change in the core, and why. ARCHITECTURE §4.6 has ten items. Among them:

- up to four engines on a machine;
- the fallback speed in the engine ECU;
- the load port;
- the machine itself on the bus, as the switchboard;
- a third reference device under test, chosen by the machine;
- up to 17 frames in one step.

The list also names what did not change: the four-stroke plant, the two-stroke and its control system, the plant interface's calls, Level 2, the machine and propulsion controllers, and open-tick.

## What broke

- **A coefficient chosen for the integrator, not for the machine.** The design notes set the synchronising power so that the swing would be slow enough for a 10 ms step. In the first run, one set alone on the bus slipped a pole at 1.95 times its rated load, which a real set does not do. The value was re-derived from the machine instead, from a transient reactance near 0.4 pu, as an Estimate. The step was then checked by a test, not used to choose it.
- **An overload setting that could never trip.** The design's example was 110 %. On the bench, though, one set at full fuel gives at most about 104 % of its generator's rating, and a heavier load pulls the frequency down, and the load with it. So the setting is 102 %, an Estimate, with that reasoning in the CHANGELOG.
- **A runner that dropped frames.** `open-crank-sil` and `open-crank-accept` held at most eight frames per step. On `vcan`, `twin` had been losing its operator frame at each whole second, when the engines' ET1, EFL/P1 and DM1 fall in the same step. `power` sends up to 17. No criterion had failed from it. The buffer now uses the bench's own limit, 32.
- **Two mutations that survived** the first full run. Each guarded something that another guard also caught. One test was added. One rule was removed, because it could also hold a permitted set behind one that never got permission, and its mutation now targets the real guard. All 185 mutations are killed.
- **The host's transmit queue lost frames.** On the board run, the host's CAN interface came up with Linux's default queue of 10 frames, and at each whole second the bench sends 17 at once. Seven were lost before they reached the bus. A scenario still passed, and only the count of frames per identifier showed the loss. The queue was raised to 64, and `bench.sh` now refuses a queue under 32.
- **A label the CI did not see.** A pull request labelled `behaviour-change` as it was opened still failed the trace comparison, because the label arrives after the event that starts CI. Closing and reopening the draft fixed it.

## On the board

The NUCLEO-G431KB ran the reference PMS (`oc-stm32g4-pms`) against `power` simulated on the host ([measurements](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/docs/measurements/2026-12-05-power-board/README.md)). The verdict was BENCH OK: seven of seven scenarios and 62 of 62 criteria passed, with 0 late steps. The worst observed `pms_step` was 86.4 µs.

**The firmware has a transmit queue of its own.** A PMS step can return four frames, and the FDCAN has three transmit buffers. Its deepest point in the run was 3 frames, with 0 dropped and 0 received frames lost.

**The bus load was measured, not only counted.** `tools/board/busload.py` counts every frame bit by bit, its CRC and stuff bits included. With every set running, the bus carried 666.5 frames/s, **36.9 % of 250 kbit/s.** `bus-interface.md` had counted 34.1–40.5 % beforehand. The sets' TSC1 arrived 49.9 times a second, not 50, because the board's internal oscillator runs about 0.27 % slow, as measured in v0.4.

**Some reactions differ from the in-memory run,** all within their criteria's windows. The ones read from the PMS's DM1, sent once a second, differ by less than that second, as on `vessel` (chapter 10). The ones that wait for a set to synchronise differ by up to 5.8 s, both ways. They vary on `vcan` too, so the board is not the cause. Why was not traced in v0.7.

## Where it ended

open-crank **`v0.7.0`** was released on 2026-12-05 and marked Latest ([#78](https://github.com/Open-Heavy-Machinery/open-crank/pull/78)). All six exit criteria of v0.7 are met:

1. `power` runs on the same runtime and scenario runner: in memory and on `vcan`, two runs of each scenario identical, and every earlier machine's traces unchanged (40 scenarios).
2. The written list of what the electrical plant forced to change in the core, and why.
3. Tests for the new physics and each new safety requirement, each with a mutation; 185 mutations in all.
4. `blackout_recovery` passes, in memory, on `vcan` and on the board.
5. The reference PMS passes `power`'s criteria on the board, with the bus load measured.
6. The load port is written, with the pump, the propeller and the electrical plant behind it.

**Left open at the release:**

- **active power only:** the voltage regulators are ideal;
- **one bus,** and no shaft generator;
- **no protection for a set that cannot hold the bus:** a set stalled by an overload keeps its breaker closed;
- **a FAILED set stays out of service** until the PMS restarts: there is no reset for it on the bus;
- **every figure** of the sets and the PMS, other than the register's 4 × 1,155 kVA, is an Estimate or a Choice;
- **why the synchronising reactions vary** by seconds between runs;
- **Level 1 only.**

## Check yourself

<details markdown="1"><summary>1. Why is the electrical plant the first load of its kind in the project?</summary>

The pump and the propeller each turn one engine. The electrical plant couples every set on the bus: each set's power depends on its angle against the bus, so the torque on each engine depends on the others' states. A co-simulator after v1.0 would do the same, so the load port was written down with it.
</details>

<details markdown="1"><summary>2. Why does the PMS command the breakers with open-crank's own messages and not J1939's?</summary>

J1939 does have generator-set messages, but the manual read lists them without most of their resolutions, and the standard that defines them is paid for. So `OC_EP_*` are open-crank's, documented as such. The orders carry a counter and a checksum, as TSC1 does, because a breaker order needs the same integrity.
</details>

<details markdown="1"><summary>3. Why does a generator set's engine hold its rated speed when TSC1 stops, while a crane's engine falls to low idle?</summary>

A set on a live bus that falls to low idle would pull the bus's frequency down with it and could take the plant into a blackout. So the engine ECU has a fallback speed per profile. Every earlier engine's fallback is its low idle, so their traces did not change.
</details>

<details markdown="1"><summary>4. Why is the overload trip set at 102 % and not 110 %?</summary>

On the bench, one set at full fuel gives at most about 104 % of its generator's rating, and a heavier load pulls the frequency, and so the load, down. 110 % could never be reached. 102 % is an Estimate with that reasoning.
</details>

<details markdown="1"><summary>5. The bus load was counted beforehand at 34.1–40.5 %. Why measure it on the board?</summary>

A count assumes a frame length and a period for every message. The board run measured what was actually on the wire: 36.9 %, inside the count. It also showed two things a count cannot: the board's slow oscillator in the TSC1 rate, and a host queue that had been losing frames.
</details>

**Sources:** open-crank [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/CHANGELOG.md) (v0.7.0), [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/ROADMAP.md) (v0.7), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/ARCHITECTURE.md) §4.6 ("The load port", the electrical plant's list), [docs/bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/docs/bus-interface.md) (the power management interface), [docs/safety.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/docs/safety.md) (SR-26 to SR-35), [docs/parameters.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/docs/parameters.md), [docs/measurements/2026-12-05-power-board/](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/docs/measurements/2026-12-05-power-board/README.md); open-crank #72–#79, open-rig #6; the project's decision log (the v0.7 design), 2026-12-05.
