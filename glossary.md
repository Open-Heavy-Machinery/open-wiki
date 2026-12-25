# Glossary

Each term in a sentence or two, with the page that explains it. The authoritative definition, where one exists, is in the linked repository document. open-tick's own vocabulary is in its [VISION.md §4](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/VISION.md).

## The project's own words

| Term | Meaning | Explained in |
|---|---|---|
| **application** | a project that brings a machine and runs on open-tick: open-crank, and [open-robots](https://github.com/Open-Heavy-Machinery/open-robots/tree/v0.1.0) | [open-tick](components/open-tick.md) |
| **bench** | open-crank's name for its simulated machine as seen from the bus: its engines (one or two since v0.5, up to four since v0.7, each a plant and its control unit, behind the plant interface since v0.6), the loads (the pump, a propeller, an electrical plant, behind the load port since v0.7) and the operator's or the bridge's panel | [open-crank](components/open-crank.md) |
| **anti-stall** | the reference machine controller's limit on the pump command when the engine's speed falls short of its own request (v0.8, SR-36) | [12. Level 1 governs Level 2](history/12-level-1-governs-level-2.md) |
| **API** | what open-crank keeps stable for your firmware from 1.0.0 (v1.0, `docs/api.md`): the codec headers and the reference units' `init`, `handle_frame` and `step`, their frame bounds and default parameters, checked in CI against the snapshot `api/v1.0.0.txt` | [14. The embedded control API](history/14-the-embedded-control-api.md) |
| **behaviour-change** | the label a pull request carries when it changes a scenario's trace on purpose | [Time, SIL and HIL](concepts/time-sil-hil.md) |
| **bridge** | what carries signals between the simulation and the DUT: in memory, SocketCAN, or the Tang Nano 20K | [The bridge](concepts/the-bridge.md) |
| **budget file** | written by every hard run: each timing quantity, declared against measured | [The bridge](concepts/the-bridge.md) |
| **crane mode** | the reference machine controller's mode for the machine `crane` (v0.9, `open-crank-mc --crane`): four levers, flow sharing, speed with flow and the load moment limiter | [13. The crane's kinematics](history/13-the-cranes-kinematics.md) |
| **criteria file** | `<scenario>.accept.csv`: windows and conditions the DUT must meet | [The oracle](concepts/oracle-and-criteria.md) |
| **degraded / aborted** | a hard run with at least one underrun / with a lost link | [The bridge](concepts/the-bridge.md) |
| **driver** | what decides how fast simulated time passes: free-run, paced, virtual, hard | [Time, SIL and HIL](concepts/time-sil-hil.md) |
| **DUT** | device under test: the firmware being developed. Never part of open-tick | [The big picture](big-picture.md) |
| **DUT-to-plant delay** | how late the plant learns what the DUT did in a hard run: (H + 1) × step + 2 × cycle + round trip, 31.2 ms at Level 2 | [The bridge](concepts/the-bridge.md) |
| **ease-down** | on `crane`, a released lever followed down at 100 %/s, so the pump's load leaves the engine over a second rather than at once (v1.0, SR-42, F-102) | [14. The embedded control API](history/14-the-embedded-control-api.md) |
| **external controller** | the Level 2 loop's mode where the machine controller is not inside the loop but another process or board on the bus (v0.8): `open-crank-mc` on `vcan` or `can0` | [12. Level 1 governs Level 2](history/12-level-1-governs-level-2.md) |
| **F-n** | a numbered finding: a failure, known limit or mistake, with its evidence and the decision it caused | [Findings](findings/) |
| **fidelity contract** | the machine's needs against the bridge's guarantees, checked before a run; a run that cannot be faithful is refused (exit 5) | [The bridge](concepts/the-bridge.md) |
| **flow sharing** | when the levers ask for more flow than the pump gives, every spool is its lever times the same factor, so every movement slows alike (v0.9, SR-41) | [13. The crane's kinematics](history/13-the-cranes-kinematics.md) |
| **frame log** | every CAN frame of a run, with logical time `t_s` and bus time `t_bus_s` | [The oracle](concepts/oracle-and-criteria.md) |
| **H** | the look-ahead: how many steps the host computes the plant ahead of the bridge; 16 by default | [The bridge](concepts/the-bridge.md) |
| **hard run** | a run paced by the bridge's oscillator, with real silicon on the pins | [Time, SIL and HIL](concepts/time-sil-hil.md) |
| **INVALID** | a run with late steps: no verdict, exit 3 | [Time, SIL and HIL](concepts/time-sil-hil.md) |
| **kinematic view** | open-rig's side and top view of the machine at the play head, drawn as a chain of joints from trace columns (open-rig v0.5) | [open-rig](components/open-rig.md) |
| **Level 1 / Level 2** | the DUT is the machine's controller on CAN / the engine's own ECU on the pins | [The big picture](big-picture.md) |
| **Level 1 board, Level 2 board** | on the two-board bench (v1.0): the NUCLEO-G431KB running the machine controller, and the one running the engine ECU on the Tang's pins. Each tool names its board by ST-LINK serial | [14. The embedded control API](history/14-the-embedded-control-api.md) |
| **link** | a named path for frames in open-tick, where transport faults are applied | [open-tick](components/open-tick.md) |
| **load port** | the contract every load of an open-crank machine meets (`opencrank/runtime/load.h`, v0.7): once a step, before the engines' physics, it reads their speeds and the scenario's signals and puts a torque on each engine it turns. The pump, the propeller and the electrical plant are behind it | [open-crank](components/open-crank.md) |
| **machine** | open-tick's word for plants, loads and domain logic assembled into what the DUT sees | [Time, SIL and HIL](concepts/time-sil-hil.md) |
| **mutant** | a deliberately broken copy of the code; the tests must fail it | [The oracle](concepts/oracle-and-criteria.md) |
| **observable** | a named value the oracle can see, decoded from the DUT's frames, such as `tsc1_override` | [The oracle](concepts/oracle-and-criteria.md) |
| **oracle** | the grader: pass or fail from what the DUT sends, against criteria | [The oracle](concepts/oracle-and-criteria.md) |
| **plant** | physics only: `step(state, params, inputs, dt)`; no clock, no I/O, no decisions | [Time, SIL and HIL](concepts/time-sil-hil.md) |
| **plant interface** | what open-crank's bench needs from any engine (`OcEngine`, `opencrank/runtime/engine.h`, v0.6): take orders, decide, give the loads its speed, move, send frames. Two kinds, four-stroke and two-stroke, dispatched by a tag and a union | [open-crank](components/open-crank.md) |
| **PMS** | power management system: the controller that starts, synchronises, loads and stops a ship's generator sets and sheds load. The device under test on `power`; the reference one is `portable/pms_ctrl` (v0.7) | [11. A ship's power plant](history/11-a-ships-power-plant.md) |
| **portable/** | open-crank's zone for code that goes to firmware: three standard headers, `float`, no OS | [open-crank](components/open-crank.md) |
| **profile** | a machine, or a part of one, described in YAML: parameters, wiring, provenance and fidelity requirements, never equations. open-tick's compiler turns it into C at build time (open-tick v0.5) | [open-tick](components/open-tick.md) |
| **provenance** | where a value comes from, from a closed set (open-crank's: Inherited, Estimate, Derived, Choice, J1939, Measured, and since v0.6 Published, a figure read as printed in a cited public document); a profile value without one fails the build | [open-crank](components/open-crank.md) |
| **pull rule** | open-tick builds only what an application's current milestone needs | [open-tick](components/open-tick.md) |
| **single, twin, mixed, vessel, power, crane** | open-crank's machines: one `d936la6`; two `d936la6`; a `d936la6` and a `d9508a7` (SIL only); one `s50me` on a fixed-pitch propeller (v0.6, Level 1 only); four `aux4s` generator sets on the switchboard `msb` (v0.7, Level 1 only); a `d936la6` turning the crane `boom60`'s pump and a `d9508a7` beside it (v0.9). `twin_conflict_a_wins` and `twin_conflict_b_wins` are `twin` with both engines wanting `0x00` | [open-crank](components/open-crank.md) |
| **scenario** | a CSV of time-ordered signal changes and faults | [The oracle](concepts/oracle-and-criteria.md) |
| **SemVer** | Semantic Versioning 2.0.0: a major version for a breaking change to the public API, a minor one for additions. open-crank follows it from 1.0.0 | [14. The embedded control API](history/14-the-embedded-control-api.md) |
| **SR-n** | a numbered safety requirement, traced to its tests: SR-1 to SR-14 for the machine controller, SR-15 to SR-25 (v0.6) for the two-stroke's engine control system and the propulsion controller, SR-26 to SR-35 (v0.7) for the power management system | [CAN and J1939](concepts/can-and-j1939.md) |
| **speed with flow** | the reference controller's speed request rising with the flow the levers ask for, up to 1900 rpm (v0.9) | [13. The crane's kinematics](history/13-the-cranes-kinematics.md) |
| **step** | one fixed advance of simulated time: 10 ms at Level 1, 1 ms at Level 2 | [Time, SIL and HIL](concepts/time-sil-hil.md) |
| **trace** | one CSV row per step of a run | [The oracle](concepts/oracle-and-criteria.md) |
| **underrun** | a step that finds the bridge's setpoint buffer empty; the bridge holds the last setpoint | [The bridge](concepts/the-bridge.md) |
| **verdict file** | one CSV row per criterion: status, window, reaction | [The oracle](concepts/oracle-and-criteria.md) |
| **work speed** | the speed the reference controller asks the engine for, at least, while the lever asks for flow: 1000 rpm (v0.8) | [12. Level 1 governs Level 2](history/12-level-1-governs-level-2.md) |

## CAN and J1939

| Term | Meaning | Explained in |
|---|---|---|
| **address claiming** | J1939-81: each node announces its NAME and the address it takes; the lower NAME wins a contested address | [CAN and J1939](concepts/can-and-j1939.md#address-claiming-who-is-who-on-a-shared-bus) |
| **Address Claimed, Cannot Claim** | PGN 60928 from the claimed address, with the NAME; the same from the null address `0xFE` when a node has lost | [CAN and J1939](concepts/can-and-j1939.md#address-claiming-who-is-who-on-a-shared-bus) |
| **BAM** | Broadcast Announce Message: J1939's way to send more than 8 bytes, as TP.CM then TP.DT frames | [CAN and J1939](concepts/can-and-j1939.md) |
| **bus-off** | the state a CAN node enters after too many errors: it stops transmitting | [CAN and J1939](concepts/can-and-j1939.md) |
| **CAN FD** | CAN with up to 64 data bytes; open-tick supports it, J1939 here does not use it | [CAN and J1939](concepts/can-and-j1939.md) |
| **DBC** | the industry's file format for a bus's messages and signals; `open-crank.dbc` | [CAN and J1939](concepts/can-and-j1939.md) |
| **DM1** | J1939's active trouble codes, with the four lamps (red stop, amber warning…) | [CAN and J1939](concepts/can-and-j1939.md) |
| **EEC1** | the engine's status every 10 ms: speed, torque, and who controls it (SPN 1483) | [CAN and J1939](concepts/can-and-j1939.md) |
| **ET1, EFL/P1** | coolant temperature; oil pressure | [CAN and J1939](concepts/can-and-j1939.md) |
| **FMI** | failure mode identifier: how an SPN has failed | [CAN and J1939](concepts/can-and-j1939.md) |
| **limp-home** | the controller's response to the engine's amber lamp: at most 1200 rpm and 50 % pump | [CAN and J1939](concepts/can-and-j1939.md) |
| **NAME** | a J1939 node's 64-bit identity (function, manufacturer, instance, serial number…); it says who a node is, whatever its address | [CAN and J1939](concepts/can-and-j1939.md#address-claiming-who-is-who-on-a-shared-bus) |
| **OC_ME_TELEGRAPH, OC_ME_STATUS, OC_ME_BRIDGE** | open-crank's own messages for the two-stroke (v0.6), not J1939 and not MAN's: the remote control's signed order, with a counter and checksum; the engine's state and alarms; the bridge lever | [10. A marine two-stroke](history/10-a-marine-two-stroke.md) |
| **OC_EP_BREAKER, OC_EP_STATUS, OC_EP_GEN** | open-crank's own messages for the electrical plant (v0.7), not J1939: the PMS's breaker, shed and start/stop orders, with a counter and checksum; the switchboard's state; each generator's power, slip and phase angle | [11. A ship's power plant](history/11-a-ships-power-plant.md) |
| **OC_OPERATOR, OC_PUMP_CMD** | open-crank's own (not J1939) messages for the operator's controls and the pump command | [CAN and J1939](concepts/can-and-j1939.md) |
| **PGN** | parameter group number: which J1939 message a frame is | [CAN and J1939](concepts/can-and-j1939.md) |
| **reference torque** | the torque J1939's percent-torque fields are scaled by: SPN 512 and 513 are percent of it. 1600 Nm for open-crank's `d936la6` (v1.0, F-99) | [CAN and J1939](concepts/can-and-j1939.md) |
| **SA** | source address: who sent a J1939 frame. Engine `0x00` (engine B `0x01` on the two-engine machines; sets 1 to 4 `0x00`–`0x03` on `power`), controller or PMS `0x27`, switchboard `0x50` on `power`, bench `0xFC` | [CAN and J1939](concepts/can-and-j1939.md) |
| **slcan, SocketCAN, vcan** | a serial protocol for USB-CAN adapters; Linux's CAN-as-a-socket; a virtual CAN bus | [CAN and J1939](concepts/can-and-j1939.md) |
| **SPN** | suspect parameter number: one quantity inside a J1939 message | [CAN and J1939](concepts/can-and-j1939.md) |
| **TSC1** | Torque/Speed Control 1: the controller's speed request to the engine, with a counter and checksum | [CAN and J1939](concepts/can-and-j1939.md) |

## Engines and hardware

| Term | Meaning | Explained in |
|---|---|---|
| **60−2 wheel** | a crank wheel with 60 tooth positions and 2 missing; the gap marks the angle | [Engine basics](concepts/engine-basics.md) |
| **aux4s** | open-crank's generator-set engine (v0.7): the `d936la6` scaled to a 1,155 kVA generator of the SHUREI II, droop 4 %, holding 1800 rpm without TSC1; its figures are Estimates and Choices | [open-crank](components/open-crank.md) |
| **boom60** | open-crank's crane (v0.9): slew, luffing from 1.2° to 82°, a telescopic boom from 12.7 m to 60 m and the rope on its reeving, with the LTM 1130-5.1's published speeds and a load chart of open-crank's own | [13. The crane's kinematics](history/13-the-cranes-kinematics.md) |
| **BL616** | the Tang Nano 20K's USB chip; its 6 ms forwarding cycle shapes the bridge's design | [The bridge](concepts/the-bridge.md) |
| **cam** | one pulse per 720° cycle: tells which crank revolution is which | [Engine basics](concepts/engine-basics.md) |
| **d936la6** | open-crank's reference engine: a Liebherr D936L A6-class inline six, 10.5 L, ~240 kW | [open-crank](components/open-crank.md) |
| **d9508a7** | open-crank's second engine (v0.5): a D9508 A7-class V8, 16.2 L, from Liebherr's published figures and estimates; no Level 2 section, so SIL only | [open-crank](components/open-crank.md) |
| **DDS** | direct digital synthesis: the bridge's phase accumulator that turns a speed into crank and cam edges | [The bridge](concepts/the-bridge.md) |
| **droop** | a governor's speed falling a little as its fuel rises; sets on one bus settle where their loads balance, so droop shares the load between them (v0.7) | [11. A ship's power plant](history/11-a-ships-power-plant.md) |
| **gateware** | the logic loaded into an FPGA (here, Verilog for the Tang Nano 20K) | [open-tick](components/open-tick.md) |
| **governor** | the ECU's speed controller: PI, from speed error to fuel | [Engine basics](concepts/engine-basics.md) |
| **HSI** | the STM32's internal RC oscillator; −2658 ppm on the reference board | [Engine basics](concepts/engine-basics.md) |
| **IWDG** | the STM32's independent watchdog; 100 ms on the reference board | [The bench](components/the-bench.md) |
| **LMB** | load moment limiter (*Lastmomentbegrenzung*): the crane's overload protection. It warns from 90 % of the chart and, at 100 %, cuts the movements that increase the load moment (v0.9, SR-38, SR-39) | [13. The crane's kinematics](history/13-the-cranes-kinematics.md) |
| **luffing, slewing, telescoping** | raising or lowering the boom; turning the superstructure; extending or retracting the boom | [13. The crane's kinematics](history/13-the-cranes-kinematics.md) |
| **MISRA C** | coding rules for critical C; open-crank's `portable/` is checked against what cppcheck covers ("MISRA-oriented") | [open-crank](components/open-crank.md) |
| **ME engine** | MAN B&W's electronically controlled two-stroke: no camshaft, injection and exhaust valves timed electronically per cylinder | [10. A marine two-stroke](history/10-a-marine-two-stroke.md) |
| **misfire** | a cylinder's injection window that closes without a valid injection | [Engine basics](concepts/engine-basics.md) |
| **msb** | open-crank's main switchboard (v0.7): one bus, up to four generators, breakers with a synchronism check, reverse-power and overload trips, essential and non-essential load; on the bus at `0x50` | [11. A ship's power plant](history/11-a-ships-power-plant.md) |
| **NUCLEO-G431KB** | ST's small board with the STM32G431KB: the reference DUT at both levels | [The bench](components/the-bench.md) |
| **reeving** | how many falls of rope carry the hook: more falls, more load and less hook speed for the same winch | [13. The crane's kinematics](history/13-the-cranes-kinematics.md) |
| **s50me** | open-crank's third engine (v0.6): modelled on the main engine of the RO-RO ship SHUREI II, a Mitsui-MAN B&W 9S50ME-C, 9 cylinders, 13,470 kW at 127 rpm; it reverses and starts on air; Level 1 only | [open-crank](components/open-crank.md) |
| **SOI** | start of injection; the reference ECU uses 10° before TDC | [Engine basics](concepts/engine-basics.md) |
| **synchronism check** | the switchboard's refusal to close a breaker onto a live bus unless the set's slip and phase angle are inside a window (v0.7) | [11. A ship's power plant](history/11-a-ships-power-plant.md) |
| **Tang Nano 20K** | Sipeed's FPGA board (Gowin GW2AR-18): open-tick's first pin-level bridge | [The bridge](concepts/the-bridge.md) |
| **TDC** | top dead centre: where a piston is highest; injection happens near the compression TDC | [Engine basics](concepts/engine-basics.md) |

## Check yourself

<details markdown="1"><summary>1. What is the difference between the bench and the plant?</summary>

The plant is physics only. The bench is open-crank's whole simulated machine as the bus sees it: plant, simulated engine ECU, pump and operator panel.
</details>

<details markdown="1"><summary>2. SPN, PGN, SA: which one says "who sent this"?</summary>

SA, the source address. The PGN says which message it is, and an SPN names one quantity inside it.
</details>

<details markdown="1"><summary>3. Underrun, degraded, aborted: put them in order of severity.</summary>

An underrun is one step without a fresh setpoint (the bridge holds the last one). A run with any underrun is degraded. A run whose link is silent for 100 ms is aborted: outputs at rest, no resume.
</details>

**Sources:** the pages linked above; open-tick [VISION.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/VISION.md) §4; open-crank [docs/bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.5.0/docs/bus-interface.md), [docs/parameters.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.5.0/docs/parameters.md).
