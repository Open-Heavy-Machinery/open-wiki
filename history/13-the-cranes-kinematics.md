# 13. The crane's kinematics (2026-12-06)

**Covers:** open-crank v0.9 (a two-engine mobile crane, four movements on one pump, flow sharing and a load moment limiter, the reference engine ECU's address claim, Level 2 with a second engine) and its `v0.9.0` release, and open-rig v0.5, the kinematic view. open-tick did not change: open-crank v0.9.0 is built on open-tick v0.5.0. **Before:** [12. Level 1 governs Level 2](12-level-1-governs-level-2.md). **Next:** [14. The embedded control API](14-the-embedded-control-api.md).

## The problem

Up to v0.8 the machine never moved. The crane `single` had one hoist pump on one engine, and a lever that asked it for flow. v0.8 kept that engine running through a lever step, but with one consumer only: the sharing of one pump between several movements was left out (chapter 12, "Left open at the release").

On a real mobile crane, that sharing is the controller's daily work. Each movement at its published speed with a load on the hook asks for a large share of the engine. The ROADMAP computed it from the published speeds and pull: about 158 kW to hoist, 150–180 kW to luff up with a load, 75–90 kW to bring the slew up to speed. The `d936la6` gives about 134 kW at 1000 rpm and 240 kW from 1900 rpm. So two movements at once saturate the pump.

open-crank v0.9 asked three questions:

1. Can the machine move, with its motion loading the engine through the same load port as the pump, the propeller and the electrical plant?
2. Can one controller share one pump between four movements, raise the engine's speed with the flow, and stop the movements that would overload the crane, without stalling the engine?
3. Can open-rig draw that motion with no word of crane in its code?

## The design: one session, before any code

The design was settled with the maintainer in one session, with nothing built, as for v0.5 to v0.8, and written into both ROADMAPs ([#85](https://github.com/Open-Heavy-Machinery/open-crank/pull/85), open-rig [#8](https://github.com/Open-Heavy-Machinery/open-rig/pull/8)). The sources read were Liebherr's LTM 1130-5.1 operating instructions and technical data, cited and never copied. The decisions that shaped v0.9:

| Decision | Why |
|---|---|
| **A new machine, `crane`, with two engines:** the superstructure's `d936la6` at `0x00` turns the crane's pump; the chassis' `d9508a7` at `0x01` idles beside it on the same segment | the LTM 1130-5.1 has a carrier engine and a separate superstructure engine. Built from `mixed`, so the claims and the controller's following by NAME (v0.5) come for free. Whether a real crane's two engines share one segment stays unverified |
| **One load-sensing pump of 180 cm³ for four movements:** hoist, luffing, telescoping and slew | the LTM's crane movements are driven "by adjusting the hydraulic pumps, additional speed control when adjusting the diesel engine rpm". 180 cm³ is an Estimate: the published rope speed at full pull at 1900 rpm, where the 140 cm³ hoist pump reaches 86 m/min |
| **The crane is a load behind the load port,** and it holds its pump | four movements share one pump, whose pressure is the most loaded movement's. A pump beside the crane on the same engine would break the port's rule of one load per engine |
| **The machine sends its own sensors,** in three messages of open-crank's own | a load moment limiter computes the load from the luffing cylinder's pressure and the radius from the boom's angle and length (BAL 4.02 §1.1). J1939 has no crane levers, spools or limiter |
| **Flow sharing in proportion;** speed with flow up to 1900 rpm; v0.8's anti-stall over the whole pump | when the levers ask for more than the pump gives, every movement slows alike, and none stops. The speed request rises with the flow asked for, as LICCON raises the diesel's speed with the levers |
| **A load moment limiter with a chart of our own:** a warning at 90 %, a stop at 100 % that cuts hoisting up, luffing down and telescoping out | BAL 4.01: yellow above 90 %, red with "LMB-Stop" at 100 %, where "any crane movements which increase the load momentum are turned off". The chart is an Estimate, coarse; no manufacturer chart is in the repository |
| **The reference engine ECU claims its address,** behind a parameter that is off by default | on `crane` the board's engine shares the segment with a second engine that claims, and the controller follows its engine by NAME. Off by default, so `single` and every earlier Level 2 run stay unchanged |
| **open-rig draws joints, not a crane** | a side and a top view of a chain of joints (revolute, prismatic, rope) from trace columns that the application's layout names. CI already checks that open-rig's code names no machine |
| **No hook sway, boom deflection, outriggers or tipping model** | those are the 3D engine's, after v1.0 |

The maintainer approved the changes to `portable/machine_ctrl`, `portable/engine_ecu` and `portable/j1939` with the design, by the project's rule that `portable/` changes need that approval.

## Building it: one pull request with a task list

v0.9 was built in [#86](https://github.com/Open-Heavy-Machinery/open-crank/pull/86), in eight tasks, with the kinematic view in open-rig [#9](https://github.com/Open-Heavy-Machinery/open-rig/pull/9):

1. **The machine and the crane's plant** (`sim/crane`, `OC_LOAD_CRANE`), with every other trace and frame log byte-identical.
2. **Three messages:** `OC_CRANE_LEVERS` (`0xFF50`, the operator's four lever axes, from the bench), `OC_CRANE_VALVES` (`0xFF51`, the controller's four spools with the limiter's utilisation and state) and `OC_CRANE_SENSORS` (`0xFF52`, the angles, the boom's length, the rope and the cylinder's pressure, from the bench).
3. **The controller's crane mode,** with SR-38 to SR-41.
4. **The ECU's claim,** and the Level 2 runners with a second, simulated engine.
5. **Seven scenarios and a third table of observables for the oracle.**
6. **The board.**
7. **The crane's layout for open-rig** (`viewer-crane.json`), checked against the plant's radius and hook height by a test.
8. **The documents.** The release followed in [#87](https://github.com/Open-Heavy-Machinery/open-crank/pull/87).

## The crane's plant

The crane is a fourth kind of load, `OC_LOAD_CRANE`, and the first that holds another: it takes the pump's place on engine A and steps the pump itself. Its parts:

- **slew** with inertia, up to the published 1.45 rpm;
- **luffing** from 1.2° to 82°, by one differential cylinder;
- **a telescopic boom** from 12.7 m to 60 m, as one prismatic joint;
- **the rope** on its reeving, and the hook as a point mass.

The flows add up, and the most loaded movement sets the pressure. When the pump gives less than asked, every movement slows alike. The pump's torque goes to engine A through the port, as every load's does.

**Each size was checked against what the model can reach,** a rule from v0.7 (F-88, F-89). The check caught one: with the specification's luffing cylinder, 4.0 L/°, the 60 m boom could not raise its chart load below 40° within the relief margin. It takes 4.4 L/° (an Estimate).

## The controller's crane mode

`McParams.crane` turns it on (`open-crank-mc --crane`). Every 10 ms the controller reads four levers in place of the hoist lever, and:

- **shares the flow.** When the levers ask for more than the pump gives, every spool is its lever times the same factor (SR-41). One ramp acts on the total flow, and every spool keeps its share while it rises;
- **raises the speed with the flow.** The request is the speed at which the pump gives the flow asked for, between v0.8's work speed of 1000 rpm and 1900 rpm, 5 % above it for the governor's droop under load;
- **keeps v0.8's anti-stall, power cap and ramp** over the whole pump: their limit scales every spool (SR-40);
- **limits the load moment.** Its own copy of the chart, with the load computed from the luffing cylinder's pressure minus the boom's own moment. From 90 % it warns (SR-39). From 100 %, or with sensors older than 200 ms, it cuts hoisting up, luffing down and telescoping out, and leaves the movements that bring the load back (SR-38).

Its step may now send up to five frames, `OC_CRANE_VALVES` after the pump command. Every other machine's frames stay as they were.

## The ECU claims its address, and Level 2 gets a second engine

The reference engine ECU now does J1939-81 (`EcuParams.address_claiming`; firmware `oc-stm32g4-ecu-claim`). It sends Address Claimed at power-on and EEC1 250 ms later, answers a Request, and gives its address up with Cannot Claim and silence to a lower NAME. On the board, checked alone, it sent EEC1 250.7 ms after its claim, answered a Request in 8 ms and a lower NAME in 3 ms ([measurements](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/docs/measurements/2026-12-06-v09-ecu-claim/README.md)).

Until v0.9 Level 2 refused any machine but `single`. Now `--machine` in `open-crank-l2-run` and `open-crank-hil` puts engine B beside the Level 2 plant, run as Level 1 runs it, and the crane on engine A.

## The oracle's third table

The crane's criteria are about levers, spools and the limiter, which neither earlier table reads. `accept_crane.c` has 16 observables, open-tick's limit for one table, so open-tick did not change. **It computes the utilisation from the sensors itself,** with the plant's formulas, to grade the controller's figure. A limiter that reported a wrong utilisation would otherwise go unseen.

Seven scenarios in `scenarios/crane/` use it:

- each movement alone with a light hook, reaching its published speed (hoist 109.75 of 110 m/min, slew 1.4495 of 1.45 rpm);
- hoisting and slewing with 60 t, and all four movements with 30 t, where the pump is short;
- a hoist lever step with 60 t at 1000 rpm;
- three overloads of the limiter: luffing down, telescoping out, and hoisting a load that is over the chart.

Ten criteria in every scenario check SR-38 to SR-41 throughout. Five broken controllers must fail: no flow sharing, no cut, a cut of luffing up instead of down, a warning from 95 %, and no speed with flow.

## The kinematic view (open-rig v0.5)

open-rig now draws the machine at the play head, in a side view and a top view. It reads a `kinematics` block in the application's layout: a list of links, each a revolute joint about a vertical or a horizontal axis, a prismatic joint, or a rope with its falls, each driven by a trace column. A link can carry an offset and a marker, such as the load moment's utilisation shown on the boom from 90 %. An optional `check` names the trace's own radius and hook-height columns.

open-crank ships the crane's layout, `viewer-crane.json`. A test in open-crank checks that every column it names exists and that the chain's end lands within 0.01 m of the plant's radius and hook height. A test in open-rig checks that the hook it draws lands within a pixel of those columns at every row of an example run (3600 rows, both views). The word "crane" appears nowhere in open-rig's code.

## What broke

- **The power cap did not bind.** The specification expected it to bind on `crane`, because at relief the pump absorbs about 955 Nm. But the cap uses the engine's steady full-load curve, which gives at least 1280 Nm from 1000 rpm. The turbocharger's lag at a lever step is held by v0.8's ramp and anti-stall instead: in the heavy hoist step the anti-stall engages for about 0.27 s, and engine A falls no lower than 984 rpm. The ROADMAP's criterion and the release state the deviation.
- **The slew reached 97 % of its speed.** Speed with flow first asked for exactly the speed that gives the flow, and the governor's droop under load left the slew short. It now asks for 5 % more.
- **A starting pose was clamped as if on one fall.** The bench set the rope's length before the reeving. It now sets the reeving first.
- **v0.8's lever steps could not grade the crane at Level 2.** They move the hoist lever, which the controller in crane mode does not read, so their controller criteria failed by design. The crane at Level 2 got scenarios of its own, `scenarios/crane_l2/`: two of the crane's scenarios, graded by Level 2's table.
- **A misfire criterion counted a fuel cut again,** as in v0.8. At the release the request falls from 1900 to 1000 rpm, and the governor cuts the fuel for about 1.9 s. The window now starts 3 s after the release.
- **An edit to a runner broke another machine (F-103).** The crane's branch in `tools/accept_vcan.sh` was inserted where it took the power plant's 200 s time limit, and CI's `vcan` shard failed on a power scenario interrupted at 120 s. The local check had run only the crane's scenarios. The rule now: after editing a runner, run it on every machine it serves.
- **The bridge did not enumerate (F-104).** On a root USB port the Tang Nano 20K produced no USB event in the kernel log at all. Another cable fixed it.
- **A criterion's text named a requirement mid-sentence,** which `tools/check_requirements.py` refuses. The text was reworded after the board run, with its condition and window unchanged.
- **The overshoot at a release (F-102),** below under "On the board".

## On the board

The NUCLEO-G431KB ran the claiming reference ECU and the Tang Nano 20K the bridge, on a root USB port. On the host, `open-crank-hil --machine crane` ran the plant in hard runs at 1 ms, with engine B and the crane beside it, and `open-crank-mc --claim --crane` ran as its own process on `can0` ([measurements](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/docs/measurements/2026-12-06-v09-crane-board/README.md)).

- **40 of 40 criteria passed in seven scenarios:** the two of `crane_l2` and five of v0.4's Level 2 scenarios with `--machine crane`. **Every hard run was `ok` at the first attempt,** with 0 underruns and a round trip of 1.90–1.93 ms at p99. None was degraded or retried.
- **The controller's TSC1 period on the bus** was 10.00 ms at p50, 10.16–10.17 ms at p99 and 12.96 ms at most.
- **On the bus, the board's ECU answers the controller's Request** with its Address Claimed, and engine B, simulated, claims `0x01` on the same segment. The controller's TSC1 to `0x00` shows it found its engine by NAME: without that it sends none.
- **Engine A does not dip at the lever step.** Speed with flow raises the request at 500 rpm/s while the pump's ramp brings the flow up, so the engine is already rising when the load comes: 997 rpm at its lowest.
- **At the release, the overshoot comes close to a fault (F-102).** With 60 t released at 1900 rpm, the pump's 955 Nm goes at once while the governor needs about 1.9 s to bring the engine back. Engine A reached 2241–2247 rpm on the board and 2277–2280 rpm in memory, within 20–53 rpm of the controller's overspeed fault at 2300 rpm. No criterion failed and no fault followed. It is written down as a limit; changing the controller's law, by easing the pump down at a release or lowering the request first, waits for the maintainer's decision.

## Where it ended

open-crank **`v0.9.0`** was released on 2026-12-06 ([#87](https://github.com/Open-Heavy-Machinery/open-crank/pull/87)). All four exit criteria of v0.9 are met:

1. In memory and on `vcan`, the seven crane scenarios pass SR-38 to SR-41, and SR-36 and SR-37 where they apply. Every other machine's traces and frame logs are byte-identical to `v0.8.0`'s: 52 runs.
2. Tests for the plant, the flow sharing, the speed with flow, the limiter and the claim. Each has a mutation the tests kill: 26 new, 220 in all, and 29 acceptance mutants. The stack on its worst path grew to 172 bytes for `mc_step`.
3. On the board, with the claiming ECU and the controller as its own process: 40 of 40, with the step budget and the TSC1 period written down.
4. open-rig draws the crane with no machine name in its code, and open-crank's ARCHITECTURE says what the crane forced to change in the core, and why: nine items, from the fourth kind of load to the crane's trace columns. Nothing changed in the plants, the plant interface, the pump's model or open-tick.

open-rig's kinematic view was numbered **v0.5**, as the maintainer had chosen when it was specified.

**Left open at the release:**

- **the overshoot at a release** (F-102);
- **the power cap does not bind on `crane`;**
- **SR-38, SR-39 and SR-41 are graded at Level 1 only:** Level 2's table has three free slots of open-tick's 16;
- **the chart is our own and coarse:** one largest moment and one largest load per boom length;
- **no hook sway, boom deflection, outriggers or tipping model.**

## Check yourself

<details markdown="1"><summary>1. Why does the crane hold its pump instead of sitting beside it on engine A?</summary>

Because the four movements share one pump, and the pump's pressure is set by the most loaded movement. The pump cannot be stepped without knowing every movement's demand. And the load port turns each engine through one load: a pump beside the crane on the same engine would break that rule.
</details>

<details markdown="1"><summary>2. Two movements ask for more flow than the pump gives. What does the controller do?</summary>

It scales every spool by the same factor, so each movement gets the same share of its lever and none stops (SR-41). It also raises the engine's speed with the flow asked for, up to 1900 rpm, so the pump gives more. v0.8's anti-stall still acts on the whole pump if the engine falls short.
</details>

<details markdown="1"><summary>3. At 100 % utilisation, which movements are cut, and why not all of them?</summary>

Hoisting up, luffing down and telescoping out: the movements that increase the load moment. Hoisting down, luffing up, telescoping in and slewing stay allowed, so the operator can always bring the load back into the chart (BAL 4.01, SR-38).
</details>

<details markdown="1"><summary>4. Why does the oracle compute the load moment's utilisation itself?</summary>

To grade the controller's figure. If the oracle only read the utilisation the controller sends, a limiter that computed it wrongly would also be graded with the wrong number. The oracle reads the same sensor frames and applies the plant's formulas, and the two must agree within 1 % (Z6).
</details>

<details markdown="1"><summary>5. The overshoot at a release stayed 20 rpm under the overspeed fault, and no criterion failed. Why write it down?</summary>

Because a margin that small is a fault waiting for another load, another engine or another day. A release with a heavier hook, or a governor that is slightly slower, could trip the controller into FAULT. It is a known limit with a proposed fix, and the fix changes the controller's law, which is the maintainer's decision.
</details>

**Sources:** open-crank [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/CHANGELOG.md) (v0.9.0), [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/ROADMAP.md) (v0.9), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/ARCHITECTURE.md) (§4.2c, "What the crane forced to change in the core, and why"), [docs/safety.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/docs/safety.md) (SR-38 to SR-41), [docs/acceptance.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/docs/acceptance.md) ("The crane"), [docs/bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/docs/bus-interface.md) ("The crane's interface"), [docs/parameters.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/docs/parameters.md), [docs/measurements/2026-12-06-v09-ecu-claim/](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/docs/measurements/2026-12-06-v09-ecu-claim/README.md), [docs/measurements/2026-12-06-v09-crane-board/](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/docs/measurements/2026-12-06-v09-crane-board/README.md); open-rig [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-rig/blob/v0.5/ROADMAP.md) (v0.5); open-crank #85–#87, open-rig #8, #9, #11; the project's decision log (the v0.9 design) and findings log, 2026-12-06.
