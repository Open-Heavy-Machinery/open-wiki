# open-crank: the engine

> A heavy-duty diesel that answers back: connect your own firmware over J1939 and practise against an engine you could never keep at home.

open-crank is the first machine built on open-tick. It brings what is about its machines: the physics of the engines and their loads, a ship's electrical plant and a crane among them, the engines' own logic, J1939 and open-crank's own messages, the machines described as profiles, reference firmware for both levels, the scenarios and their criteria, and the scripts that drive a real board. Since v1.0.0 the codec headers and the reference units' call pattern are a public API under Semantic Versioning (below). Since v1.1.0 a physics engine it does not write, [open-crane](open-crane.md)'s MuJoCo crane, can sit behind its load port in lockstep. Since v1.2.0 a person can drive the crane from a node of their own on the bus, a cab, with no script, while the oracle watches. Since v1.3.0 the load moment limiter's cut holds until the lever returns to neutral. Repository: [Open-Heavy-Machinery/open-crank](https://github.com/Open-Heavy-Machinery/open-crank/tree/v1.3.0).

## Three zones and one rule

The repository is cut into three zones, and dependencies point one way only. CI enforces this.

| Zone | Holds | May use | Must not contain |
|---|---|---|---|
| `portable/` | what goes to firmware: the J1939 codec and open-crank's own messages, the two-stroke's `OC_ME_*`, the switchboard's `OC_EP_*` and the crane's `OC_CRANE_*` (`j1939/`), the Level 1 reference controllers (`machine_ctrl/`, `propulsion_ctrl/` since v0.6 and `pms_ctrl/` since v0.7), the Level 2 engine-ECU logic (`engine_ecu/`) | only `<stdint.h>`, `<stdbool.h>`, `<stddef.h>` | `printf`, `malloc`, files, `double`, open-tick, the plant |
| `sim/` | what simulates the machine on a PC: plant physics, the pump, the propeller, the electrical plant (`elec/`) and the crane (`crane/`), the simulated engine ECU and the two-stroke's engine control system, the bench, the Level 2 plant (`l2/`), the oracle's observables (`accept/`); the C generated from `profiles/` at build time | `portable/`, open-tick's core, the C library | sockets, an OS, firmware HALs |
| `platforms/` | thin glue per target: `host/` (in-memory runners), `linux-socketcan/` (bus and hard-run programs), `stm32g4/` (the board's firmware) | everything above, and open-tick's host side | control logic, physics |

`portable/` never uses open-tick, because firmware must not depend on a host library. It uses `float`, because the STM32G431's FPU is single precision and `double` there is slow software. `sim/` uses `double`, because precision on a PC is free.

## The pieces, and why each is separate

- **The four-stroke plant** (`sim/core`, `sim/plants/d936la6`) is physics only.
  - It has two states, crankshaft speed and turbo boost; coolant and oil are placeholders.
  - It never starts itself: the first prototype had an idle governor hidden inside the plant, so the engine spun up to about 700 rpm with no fuel. "The plant must respond; an ECU must decide."
  - Its torque table is **brake** torque, and indicated torque = brake + friction. The prototype had subtracted friction twice and made about 207 kW instead of the class's ~240 kW.
  - Its numbers are not C: they are in a profile (below), and every one has its provenance in [docs/parameters.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/docs/parameters.md).
- **The simulated engine ECU** (`sim/engine_ecu`): starter, idle and PI speed governor, TSC1 handling with timeout, overspeed trip, stall. At Level 1 it is part of the simulated world; at Level 2 the DUT replaces it.
- **The hydraulic pump** (`sim/loads`): a load-sensing hoist pump. The **controller** drives it, not the scenario, because on a real crane energy management sits between the lever and the pump.
- **The two-stroke plant** (`sim/plants/s50me`, `two_stroke.h`, v0.6): `s50me`, modelled on the main engine of the RO-RO ship SHUREI II, a Mitsui-MAN B&W 9S50ME-C (9 cylinders, 500 × 2,000 mm, 13,470 kW at 127 rpm, from the ClassNK Register of Ships). Mean-value like the four-stroke, but its speed is signed, because it reverses. It starts on compressed air from a 30 bar receiver that each start draws down, has auxiliary blowers in its air path, and its lube oil comes from pumps, not from its own speed.
- **The propeller** (`sim/loads/propeller`, v0.6): a fixed-pitch propeller on the propeller law, its torque reversing with the shaft, with a heavy-running factor and an emergence fraction from the scenario. There is no ship speed, so a crash stop sees no hull momentum: a stated limit. No public source gives the ship's propeller, so it is an Estimate matched to the engine's rated point.
- **The engine control system** (`sim/engine_ecs`, v0.6): the two-stroke's counterpart of the engine ECU, ME-style. It starts the engine on air, governs speed with a load programme, reverses through stop, runs the blowers, shuts down on overspeed or low lube-oil pressure and slows down on hot jacket water. **When the remote control's orders stop, it holds the last valid order and raises an alarm,** and local control can take over: on a ship, cutting propulsion on a communication fault can be the dangerous choice. That is the project's design, not a rule quoted from a class society. It is not controlled over J1939 but over open-crank's own `OC_ME_*` messages ([bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/docs/bus-interface.md)), because J1939 is not how this engine is controlled.
- **The electrical plant** (`sim/elec`, v0.7): a ship's main switchboard, mean-value, active power only. One bus with a frequency and up to four generators, each coupled to the bus by a linearised synchronising and damping power, so the governors share the load by droop. Each breaker has a synchronism check; reverse power, overload and a pole slip open a breaker; the load is essential and non-essential, and the non-essential part can be shed. With no set closed the bus is in blackout. The voltage regulators are taken as ideal: a stated limit.
- **The crane** (`sim/crane`, v0.9): a mobile crane's superstructure, a fourth kind of load behind the load port and the first that holds another: it steps its own load-sensing pump of 180 cm³. Slew with inertia, luffing from 1.2° to 82° by one cylinder, a telescopic boom from 12.7 m to 60 m, the rope on its reeving and the hook as a point mass. The flows add up, the most loaded movement sets the pressure, and when the pump gives less than asked every movement slows alike. Its speeds are the LTM 1130-5.1's published ones; its load chart is open-crank's own, coarse, and no tipping, sway or deflection is modelled. The bench sends the crane's levers and sensors on the bus (`OC_CRANE_LEVERS`, `OC_CRANE_SENSORS`) and takes the controller's spools (`OC_CRANE_VALVES`). See [13. The crane's kinematics](../history/13-the-cranes-kinematics.md).
- **The external crane** (`sim/runtime`, `OC_LOAD_EXTERNAL`, v1.1): the same crane with its joints owned by a peer, open-crane's MuJoCo crane, over open-tick v0.6's lockstep link. The crane plant was split for it, byte-identical: its hydraulics (`sim/crane/src/crane_hyd.c`: the pump, the flow sharing, relief, the stalls, the torque on engine A) stay here, and its kinematics (`crane.c`) are left out. Each step the load sends the peer, per movement, a speed target and a force limit, and reads back positions, speeds, forces and the hook's offset; six trace columns carry the sway and the forces. `--peer <command>` starts the peer, on every runner; a peer that is missing, slow or gone ends the run with exit 6. See [open-crane](open-crane.md).
- **The bench** (`sim/runtime`): the machine as seen from the bus. `oc_bench_rx()` takes a frame from the DUT; `oc_bench_step()` advances 10 ms and returns the frames the machine sends. The same code runs in the tests and in every runner.
  - Since v0.6 it holds its engines behind **the plant interface** (`opencrank/runtime/engine.h`, `OcEngine`): an engine takes orders, hears network management, decides, gives its speed to the loads, moves and sends its frames. There are two kinds, the four-stroke with its J1939 ECU (`d936la6`, `d9508a7`) and the two-stroke with its control system (`s50me`). The bench keeps the machine: signals, links, loads, panels and time. Each step is, for every engine: control, then the loads at its speed, then physics, then its frames.
  - The dispatch is a tag and a union, not function pointers (ARCHITECTURE D20). The bench holds its engines by value, so a new kind changes `engine.h` whatever the dispatch, and the compiler's `-Wswitch` names every call that misses a new kind. Function pointers would pay only for engines from outside the repository, which are deferred.
  - The interface was extracted only once both engines ran side by side, from the code that ran them, and every earlier trace stayed byte-identical. ARCHITECTURE §4.6 lists what the second plant forced to change in the core, and why, and what the electrical plant forced in v0.7.
  - Since v0.5 it runs several engines, each with its own plant, ECU, link, DM1 and J1939-81 claim: up to two until v0.6, up to four since v0.7. Engine A answers to the signals it always had, engines B to D to `engine2.*` … `engine4.*`.
  - Since v0.7 its loads are behind **the load port** (`opencrank/runtime/load.h`): once a step, after the engines' control units and before their physics, a load reads the engines' speeds and the scenario's signals and puts a torque on each engine it turns. The pump turns the engine that `drives_pump`, the propeller its shaft, the electrical plant every engine of the machine, one generator each, and the crane (v0.9) engine A through its pump. ARCHITECTURE §4.6 lists the five things an external physics engine needed from the port, and how v1.1 gave each: the peer declares the bench's step and sub-steps inside it, no new scenario signals, six trace columns, determinism checked against a reference, and torque still from the speeds alone.
  - Since v0.7 the machine itself can be a node on the bus: on `power` the switchboard, at `0x50`, takes the PMS's `OC_EP_BREAKER` orders and sends `OC_EP_STATUS` and `OC_EP_GEN`. Without a fresh TSC1, an engine holds its `fallback_rpm`: a generator set's rated speed, every earlier engine's low idle.
  - One bench with N engines, not two benches: the claims between engines are bus traffic, and two benches would need a bus between them.
  - Since v1.2 it can **leave the operator to another node**: with `--cab <address>` (`open-crank-sil`, `open-crank-accept`, on `crane` and `crane_mj`) it sends neither OC_CRANE_LEVERS nor OC_OPERATOR, and a cab at that address does. The reference controller already read both from any source address, so nothing in `portable/` changed: anyone can drive the crane with any CAN node that sends those two messages. The oracle reads the levers from the cab, and Ctrl+C ends such a run with its verdicts, every window graded up to the last step ([docs/acceptance.md, "Free operation"](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/docs/acceptance.md#free-operation-v12)).
- **The machines are profiles** (`profiles/`, v0.5): YAML files of parameters, wiring and provenance, never equations, compiled to C at build time by open-tick's profile compiler. The tables of `docs/parameters.md` are generated from them, and a test fails while they differ.
  - The engines are `d936la6`, `d9508a7` (a D9508 A7-class V8 from Liebherr's published figures and estimates, with no Level 2 section) `s50me` (v0.6) and `aux4s` (v0.7, the `d936la6` scaled to a 1,155 kVA generator set, an Estimate); the loads are the pumps `hoist` and `ls180` (v0.9), the propeller `fpp`, the switchboard `msb` and the crane `boom60` (v0.9).
  - The machines are `single` (one `d936la6`, the default), `twin` (two `d936la6`), `mixed` (a `d936la6` and a `d9508a7`, SIL only), two conflict variants, `twin_conflict_a_wins` and `twin_conflict_b_wins`, `vessel` (one `s50me` on `fpp`, Level 1 only) and `power` (four `aux4s` generator sets on `msb`, after the SHUREI II's four 1,155 kVA generators, Level 1 only) and `crane` (v0.9: a `d936la6` at `0x00` turning `ls180` behind `boom60`, and a `d9508a7` at `0x01` idling beside it; at Level 2 too) and `crane_mj` (v1.1: `crane` with its joints in MuJoCo, Level 1 only). Every runner takes `--machine`.
  - A figure read as printed in a cited public document has its own provenance label, **Published** (v0.6).
- **The reference machine controller** (`portable/machine_ctrl`): WAIT_ENGINE → RUN → FAULT. FAULT latches until a fault-reset press. It checks that the engine actually honours it (EEC1 SPN 1483), sends TSC1 with counter and checksum, limps home on an amber lamp, and reports its own DM1.
  - On the two-engine machines (v0.5) it claims `0x27` and follows its engine by NAME, not by address. Without its engine it sends no TSC1 at all, and if another node wins `0x27` it goes silent. On `single` it does not claim, so `single`'s traces are unchanged. See [CAN and J1939](../concepts/can-and-j1939.md#address-claiming-who-is-who-on-a-shared-bus).
  - Since v0.8 it has **anti-stall**: when its speed request exceeds EEC1's speed by more than 120 rpm while the pump is commanded, the pump's limit falls, and it recovers with hysteresis. A power cap from the engine's full-load curve, a 50 %/s ramp on the pump command and a work speed of 1000 rpm while the lever asks for flow come with it. The lowest limit always wins over the lever (SR-36, SR-37). See [12. Level 1 governs Level 2](../history/12-level-1-governs-level-2.md).
  - Since v0.9 it has a **crane mode** (`open-crank-mc --crane`): four levers instead of the hoist lever, **flow sharing** (every spool its lever times the same factor when the pump is short, SR-41), **speed with flow** (the request rises with the flow asked for, up to 1900 rpm), v0.8's anti-stall over the whole pump (SR-40), and a **load moment limiter** with its own chart: a warning from 90 % (SR-39), and from 100 % or with stale sensors it cuts hoisting up, luffing down and telescoping out (SR-38). See [13. The crane's kinematics](../history/13-the-cranes-kinematics.md).
  - Since v1.0 a released lever is followed down at 100 %/s in crane mode, so the pump's load leaves engine A gradually (SR-42, F-102); the limiter's cut, FAULT and the anti-stall stay immediate. Its firmware `oc-stm32g4-demo-crane` runs it on a second board, with a 16-frame transmit queue in front of the FDCAN. See [14. The embedded control API](../history/14-the-embedded-control-api.md).
  - Since v1.3 **the limiter's cut is held until the lever returns to neutral** (SR-43). A movement the stop cut stays cut while its lever is held that way, even once the utilisation falls back under 100 %; a fresh lever in the dead band or the other way releases it. Without it, with MuJoCo's crane and a person at the cab, a held lever took the boom into the cut and out of it in a cycle of about 8 s: once the boom stopped, the utilisation fell back under 100 % and the cut let go. It was found on the board in the demo ([open-crane's measurements](https://github.com/Open-Heavy-Machinery/open-crane/blob/774f079eb1802a2cb972a87ec7706b07efd2ae20/docs/measurements/2026-12-08-demo-cut1-board/README.md)). How the cut is released is open-crank's design, not a quoted rule: no standard consulted fixes it. On the Level 1 board the limiter also lights two LEDs, green below 90 %, red blinking from 90 % and red steady at the cut, so that a video shows the board is the controller.
- **The reference propulsion controller** (`portable/propulsion_ctrl`, v0.6): the bridge's remote control, the device under test on `vessel`. It follows the bridge lever and sends the engine a telegraph order (`OC_ME_TELEGRAPH`) every 100 ms, with a counter and a checksum. After an engine shutdown it orders stop until the lever is at stop and the reset is pressed. A lost engine status or lever is a fault it reports, in its own DM1, but it **does not cut propulsion**. It runs on the reference board as `oc-stm32g4-propulsion`.
- **The reference PMS** (`portable/pms_ctrl`, v0.7): the device under test on `power`, at `0x27`. It recovers from a blackout (it sheds, starts two sets, closes the first onto the dead bus and synchronises the other), brings the bus back to 60 Hz and shares the load, starts a standby set on load and stops one when the load falls, and sheds the non-essential load when a set is lost or the plant is overloaded. It commands the sets with TSC1, two per 10 ms step, and the switchboard with `OC_EP_BREAKER`, which carries the breaker, shed and start/stop orders with a counter and a checksum. **When the switchboard's status is lost it holds its requests and sends no order,** and reports it in its DM1. It runs on the reference board as `oc-stm32g4-pms`.
- **The reference engine ECU** (`portable/engine_ecu`, v0.4): the wheel logic in the capture interrupt and the governor in the main loop. See [Engine basics](../concepts/engine-basics.md). Since v0.9 it can claim its address (J1939-81, off by default; the firmware `oc-stm32g4-ecu-claim`), for a board that shares the segment with a second engine. Since v1.0 it reports EEC1's torque (SPN 512, 513) in percent of a 1600 Nm reference torque, as J1939 defines it and as the simulated ECU does (F-99); until then both fields carried its governor's fuel %.
- **The Level 2 plant and loop** (`sim/l2`): the crank angle from the bridge's own accumulator, fuel by cylinder from captured pulses, misfires, and a model of the bridge for the in-memory loop. Since v0.8 the machine controller and the engine ECU can each be internal or external: in memory both are internal, on `vcan` the controller is `open-crank-mc` as another process, and on the board both are real devices under test, each graded by its own criteria. Since v0.9 `--machine` puts a second, simulated engine beside the Level 2 plant, and the crane on engine A.

## The API (v1.0)

From 1.0.0 open-crank keeps a public API under Semantic Versioning, described in [docs/api.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/docs/api.md):

- **the codec headers** (`j1939.h`, `j1939_81.h`, `j1939_diag.h`, `oc_msgs.h`, `oc_crane_msgs.h`, `oc_ep_msgs.h`, `oc_me_msgs.h`);
- **the call pattern of the four reference units:** `init`, `handle_frame` and `step`, the bound on a step's frames (`*_STEP_MAX_FRAMES`), the default parameters and the context rules;
- **its promises:** no heap, no `double`, no blocking, no I/O, a wrap-safe millisecond counter, and only the four `mem*` functions from the C library;
- **`opencrank/version.h`.**

A minor version may add parameters, functions and messages; removing or renaming anything, or changing a meaning, is a major version. The contexts are plain structs, so the platform can store them statically, but their fields are not contract (D21).

## Where to start reading the code

1. `scenarios/hoist_step.csv` and `scenarios/hoist_step.accept.csv`: what a run is.
2. `profiles/machines/single.yml`, then `profiles/engines/d936la6.yml`: what the machine is, with a provenance for every number.
3. `sim/runtime/src/bench.c`: how the machine meets the bus.
4. `portable/machine_ctrl/src/machine_ctrl.c`: the reference controller, a few hundred lines of plain C.
5. For the two-stroke: `scenarios/vessel/crash_stop.csv`, `profiles/machines/vessel.yml`, `sim/runtime/include/opencrank/runtime/engine.h` (the plant interface), then `sim/engine_ecs` and `portable/propulsion_ctrl`.
   For the electrical plant: `scenarios/power/blackout_recovery.csv`, `profiles/machines/power.yml`, `sim/runtime/include/opencrank/runtime/load.h` (the load port), then `sim/elec` and `portable/pms_ctrl`.
   For the crane: `scenarios/crane/hoist_and_slew_heavy.csv`, `profiles/machines/crane.yml` and `profiles/cranes/boom60.yml`, then `sim/crane` and the crane mode in `portable/machine_ctrl`.
   For the crane in MuJoCo: `scenarios/crane_mj/slew_stop_sway.csv`, `sim/runtime/include/opencrank/runtime/load.h` (`OC_EXTERNAL_TO_PEER`, `OC_EXTERNAL_TO_BENCH`), then `sim/runtime/src/load_external.c` and `sim/crane/src/crane_hyd.c`.
6. `sim/core` and `sim/engine_ecu`: the physics and the engine's logic.
7. For Level 2: `portable/engine_ecu/src/ecu.c`, then `sim/l2/`, then `platforms/stm32g4/ecu/main.c`.

## The checks that guard it

Every one runs in CI unless marked. The full list is in the [README](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/README.md):

- `ctest`: unit, closed-loop and acceptance tests, with gcc and clang, Debug and Release, warnings as errors, plus sanitizers. Tests use a `CHECK` macro, never `assert`, which vanishes in Release builds.
- `tools/check_portable.sh`: `portable/` built for Cortex-M4F; no foreign symbols except `memcpy`, `memmove`, `memset`, `memcmp`; a **stack budget by call graph** (`tools/stack_budget.py`, at most 1024 B on any path).
- `tools/check_misra.sh`: cppcheck's MISRA addon on `portable/` against a baseline. Every finding kept is a documented deviation ([docs/misra_deviations.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/docs/misra_deviations.md)). MISRA-*oriented*, not compliant.
- `tools/mutation_check.sh` and `tools/accept_mutants.sh`: the tests and the acceptance suite must catch deliberate bugs. `mutation_check.sh` has 92 mutations at v0.5.0, 124 at v0.6.0, 185 at v0.7.0, 194 at v0.8.0, 220 at v0.9.0, 230 at v1.0.0, 237 at v1.1.0 and 239 at v1.3.0, one for each claiming rule and for each of SR-15 to SR-43 among them. `accept_mutants.sh` grades 29 broken controllers at v0.9.0 and 31 at v1.0.0. On `main` since [#104](https://github.com/Open-Heavy-Machinery/open-crank/pull/104), after v1.3.0 and not yet released, it grades 32: the controller without the held cut (SR-43) is graded on `crane_mj/luff_down_held` with open-crane's MuJoCo crane as the peer, and reported SKIPPED where no peer is given.
- `tools/check_requirements.py`: every safety requirement SR-1…SR-43 in [docs/safety.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/docs/safety.md) is cited by a test, and every citation exists.
- `tools/check_api.py` (v1.0): the public prototypes, constants and parameter fields against the snapshot `api/v1.0.0.txt` (507 entries); anything removed or changed fails. With it, `examples/api_consumer` is built for the Cortex-M4F against the installed headers alone.
- The job `crane_mj` (v1.1): open-crane's peer at a pinned commit, with MuJoCo 3.17.0 from its installer. Each `crane_mj` scenario runs twice, byte for byte, and against the reference in `scenarios/crane_mj/reference/` within a tolerance written before measuring (`tools/cosim/compare_reference.py`). `tools/cosim/crane_kinematic_peer.py`, a peer of the standard library, tests the link without MuJoCo.
- `tools/free_vcan_check.sh` (v1.2, in the `vcan` and `crane_mj` jobs): free operation on `vcan` with `tools/scripted_cab.py`, a cab of Python's standard library: the spools follow its levers, silence brings them to 0, the bench sends no levers, and the run stopped with Ctrl+C passes its fifteen criteria; without a cab, every spool stays at 0.
- `tools/compare_traces.sh` (job `traces`): every scenario's trace, of every machine since v0.6 (F-79), byte for byte against the pull request's base. A change on purpose carries the label `behaviour-change`.
- `tools/check_dbc.sh`: `open-crank.dbc` against the encoders.
- `tools/wireviz.sh --check` (job `wiring`): the Level 2 harness diagrams against the pin tables and open-tick's pin file.
- The firmware (job `firmware`): every STM32 build with the pinned Arm toolchain. ST's CMSIS and HAL are fetched at pinned versions, never copied in, and no CubeMX-generated code is allowed.
- **Not in CI** (they need a board): `tools/board/*`. See [The bench](the-bench.md).

## Releases

| Version | What it added |
|---|---|
| v0.1, v0.1.1 | the Level 1 SIL vertical slice; MISRA-oriented checks and stack usage |
| v0.2 | the reference board on a real CAN bus |
| v0.2.1 | the acceptance suite over the bus |
| v0.2.2 | board automation: one command builds, programs and tests the board |
| v0.3.1 | robustness: transport faults, the TSC1 checksum, the watchdog, the engine's DM1 and limp-home, thirteen safety requirements traced (no v0.3.0 was tagged) |
| v0.3.2 | frame logs and the DBC |
| v0.3.3 | the controller's own DM1; the Level 2 harness checked wire by wire |
| v0.4.0 | Level 2: your firmware as the engine ECU, in a closed loop on the board |
| v0.5.0 | two engines on one machine: the machines as profiles, J1939-81 address claiming, the claiming controller on the board |
| v0.6.0 | a marine two-stroke on a fixed-pitch propeller, its ME-style engine control system and `OC_ME_*` messages, the reference propulsion controller on the board, and the plant interface extracted |
| v0.7.0 | a ship's electrical plant: four generator sets on one switchboard, `OC_EP_*` messages, the reference PMS on the board with the bus load measured, and the load port written down |
| v0.8.0 | Level 1 governs Level 2: the machine controller and the engine ECU as devices under test in one loop, on the board; the reference controller's anti-stall |
| v0.9.0 | the crane's kinematics: a two-engine mobile crane, four movements on one pump, `OC_CRANE_*` messages, flow sharing, speed with flow and a load moment limiter; the reference ECU's address claim; Level 2 with a second engine, on the board |
| v1.0.0 | the embedded control API: a public API under SemVer, checked against a snapshot and by an example; the release eased on the crane (SR-42); EEC1's torque as J1939 defines it; both levels on two G431KBs at once, the tools choosing each board by serial |
| v1.1.0 | the external load: MuJoCo's crane behind the load port, in lockstep over open-tick v0.6's link (`OC_LOAD_EXTERNAL`, the machine `crane_mj`, `--peer`); the crane plant split into hydraulics and kinematics; every earlier trace byte-identical |
| v1.1.1 | Z6 on a real bus: the oracle compares the controller's utilisation with the last two crane sensor frames, found when open-crane v0.3 ran `crane_mj` against the Level 1 board (F-132); every trace byte-identical to v1.1.0's |
| v1.2.0 | free operation: a cab of your own on the bus drives the crane (`--cab`), the scenario `free_operation` with only the criteria that hold whatever the operator does, and Ctrl+C ending the run with its verdicts; checked on `vcan`, not yet on the board; every earlier trace byte-identical |
| v1.3.0 | the limiter's cut held until the lever returns to neutral (SR-43), found on the board in the demo with a person at the cab; the scenario `luff_down_held`; the Level 1 board's limiter on two LEDs; checked on the board at Level 1 and at Level 2 |

The story behind each is in the [history](../history/). The plan ahead is in its [ROADMAP](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/ROADMAP.md).

## Check yourself

<details markdown="1"><summary>1. Why is the simulated engine ECU in `sim/` but the reference engine ECU in `portable/`?</summary>

At Level 1 the engine is part of the simulated world, host code in `double`. At Level 2 the engine ECU is the device under test: its reference logic must run on the board, so it lives in `portable/`, in `float`, with no I/O.
</details>

<details markdown="1"><summary>2. A contributor adds `#include <stdio.h>` to `machine_ctrl.c` for debugging. What catches it?</summary>

`tools/check_portable.sh`: only three standard headers are allowed in `portable/`, and the Cortex-M4F link must need nothing but the four `mem*` functions.
</details>

<details markdown="1"><summary>3. A refactor of `bench.c` changes one scenario's trace by one bit. What happens to the pull request?</summary>

The CI job `traces` fails: every trace is compared byte for byte against the base branch. If the change is intended, the pull request says so with the `behaviour-change` label and shows the difference.
</details>

<details markdown="1"><summary>4. Why does the reference controller drive the pump rather than the scenario?</summary>

On a real crane the machine controller sits between the lever and the pump; that is where energy management happens. If the scenario drove the pump, the controller could never influence its own load.
</details>

<details markdown="1"><summary>5. A contributor changes the idle speed in `profiles/engines/d936la6.yml` but forgets its provenance. What happens?</summary>

The build fails: every value in a profile carries a provenance from the schema's closed set, and the profile compiler refuses a missing or unknown one. If the value changes, the generated table in `docs/parameters.md` differs from the committed one, and the test `parameters_doc` fails until the document is regenerated.
</details>

<details markdown="1"><summary>6. On `vessel`, the engine's status stops reaching the reference propulsion controller. What does the controller do?</summary>

It reports the fault, in its own DM1, but it keeps sending the order: a lost engine status or lever does not cut propulsion (SR-24). It is the same reasoning as the engine control system's, which holds the last order when the bridge goes silent: on a ship, cutting propulsion on a communication fault can be the dangerous choice.
</details>

<details markdown="1"><summary>7. On a real bus, Z6 failed on the Level 1 board in four `crane_mj` scenarios that passed in memory. Why, and what changed in v1.1.1?</summary>

Z6 checks the controller's utilisation against the oracle's, computed from the newest OC_CRANE_SENSORS. On a real bus the controller may send its valves after the newest sensors reach the oracle but before its own loop has read them, and with MuJoCo's crane the utilisation can move 50 % in one 20 ms sensor period. In memory the controller reads the sensors in the same step, so it never showed. v1.1.1 compares with the nearer of the last two sensor frames; its test fails on the old oracle, and every verdict in memory stays the same.
</details>

<details markdown="1"><summary>8. In free operation, why are Z3 to Z5 left out, and what do C1 to C8 check instead?</summary>

Z3 to Z5 grade each spool against its lever: no spool beyond its lever, and every held lever's spool the same share of it. They assume a lever held still between steps, and a hand moves a lever all the time, so they would fail on correct behaviour. C1 to C8 check what holds whatever the operator does: a spool away from 0 only while the cab's levers are fresh. When the cab falls silent, the controller counts a lever older than 200 ms as 0 at once (SR-42), so every spool must be back at 0 within 100 ms more. Two controllers broken by hand, one that keeps a lost lever and one that eases it down, both fail C2.
</details>

**Sources:** open-crank [README.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/README.md), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/ARCHITECTURE.md) §2–§7 (§4.6, §4.9 for v0.5; §4.6 and D20 for v0.6; §4.2b and §4.6 for v0.7; §4.2c and §4.6 for v0.9; D21 for v1.0; §4.6 for v1.1), [docs/bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/docs/bus-interface.md) ("Address claiming", the two-stroke engine's control interface, the power management interface, the crane's interface), [docs/safety.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/docs/safety.md) (SR-15 to SR-42), [docs/api.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/docs/api.md), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/CHANGELOG.md), [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/ROADMAP.md), [docs/acceptance.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/docs/acceptance.md) ("The crane with MuJoCo"); [#93](https://github.com/Open-Heavy-Machinery/open-crank/pull/93) (v1.1), [#95](https://github.com/Open-Heavy-Machinery/open-crank/pull/95) (Z6); the mutation count from CI's run of `v1.1.1` ([run 47937075926](https://github.com/Open-Heavy-Machinery/open-crank/actions/runs/47937075926)); open-crane's [board evidence](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.3.0/docs/measurements/2026-12-08-board-cosim/README.md); for v1.3, open-crank [#100](https://github.com/Open-Heavy-Machinery/open-crank/pull/100) (the LEDs), [#101](https://github.com/Open-Heavy-Machinery/open-crank/pull/101) (SR-43) and its [CHANGELOG at v1.3.0](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/CHANGELOG.md), the mutation count from `tools/mutation_check.sh` at the tag, and open-crane's [demo evidence](https://github.com/Open-Heavy-Machinery/open-crane/blob/774f079eb1802a2cb972a87ec7706b07efd2ae20/docs/measurements/2026-12-08-demo-cut1-board/README.md).
