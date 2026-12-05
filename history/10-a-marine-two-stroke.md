# 10. A marine two-stroke (2026-12-04)

**Covers:** open-crank v0.6 (a marine two-stroke, its own control interface, and the plant interface extracted) and its `v0.6.0` release. open-tick did not change: open-crank v0.6.0 is built on open-tick v0.5.0. **Before:** [9. Two engines and profiles](09-two-engines.md). **Next:** [11. A ship's power plant](11-a-ships-power-plant.md).

## The problem

Up to v0.5 every engine was a four-stroke diesel with a J1939 ECU. `twin` and `mixed` had proved that the bench generalises: two engines, one bus. They had not proved that the *plant* does, because both engines shared every equation and only their parameters differed.

ARCHITECTURE had deferred a plant interface on purpose, because with one plant any abstraction would be a guess. open-crank v0.6 asked the question the deferral had left open. **Can the same runtime carry an engine that shares almost nothing with the first?** It added one, a large marine two-stroke that reverses, starts on compressed air, drives a propeller and is not controlled over J1939. Only after that engine was built was the interface written down.

## The design: one session, before any code

The design was settled with the maintainer in one session, with nothing built. The decisions that shaped it:

| Decision | Why |
|---|---|
| **The device under test is the bridge's remote control;** a simulated engine control system answers it | it mirrors Level 1, where a machine controller talks to a simulated engine ECU, and keeps one meaning of "device under test" across the project |
| **Its interface is open-crank's own messages on CAN** (`OC_ME_*`), with 29-bit identifiers in J1939's format, documented as open-crank's and not MAN's | the real engine control system's interface is proprietary. CAN keeps `vcan`, the board, the DBC, open-rig and the oracle working unchanged |
| **The plant reverses, starts on air and has auxiliary blowers. There is no ship speed** | these are what make the engine different. The hull's momentum would be a second model; leaving it out is a stated limit |
| **Build first, then extract** | the two-stroke is built beside the four-stroke. The interface both share is then taken from the real difference, with every earlier trace byte-identical |
| **A reference propulsion controller in `portable/`,** with a board exit criterion | as v0.5's claiming controller: the project's own firmware must pass its own criteria on the board |
| **The engine is a real ship's:** the main engine of the RO-RO ship SHUREI II, a Mitsui-MAN B&W 9S50ME-C | its rating and dimensions come from the ClassNK Register of Ships: 9 cylinders, 500 × 2,000 mm, 13,470 kW at 127 rpm. Everything else comes from MAN's public project-guide sections, cited by document, or is an Estimate with its reasoning |
| **Level 1 only** | an ME engine has no camshaft: each cylinder has electronically timed injection and exhaust-valve actuation, more timed channels than the bridge's six captures |
| **When the remote control's orders stop, the engine holds the last valid order and raises an alarm,** and local control can take over | on a ship, cutting propulsion on a communication fault can be the dangerous choice. This is the project's design, not a rule quoted from a class society |

**What no public source gave.** The register does not give the engine's Mark, and nothing read gives the ship's propeller. The model does not need the Mark, so none is given. The propeller is an Estimate: fixed pitch, on the reversing engine, matched to its rated point. If the ship's propeller differs, that part is the model's, not the ship's.

## Building it: eight pull requests in a day, the release included

1. **The scope** ([#63](https://github.com/Open-Heavy-Machinery/open-crank/pull/63)): ROADMAP v0.6 with four exit criteria, and the reference plant named in the README.
2. **The plant and the propeller** ([#64](https://github.com/Open-Heavy-Machinery/open-crank/pull/64)): `sim/plants/s50me`, mean-value like the four-stroke but with signed speed, air start from a 30 bar receiver, auxiliary blowers, and lube oil from pumps. `sim/loads/propeller` puts the propeller law on the shaft, with heavy running and emergence from the scenario. New profile kinds came with them, and a provenance label, **Published**, for a figure read as printed in a cited document.
3. **The engine control system and its interface** ([#65](https://github.com/Open-Heavy-Machinery/open-crank/pull/65)): `sim/engine_ecs`, and `OC_ME_TELEGRAPH`, `OC_ME_STATUS` and `OC_ME_BRIDGE` in the codec, `bus-interface.md` and the DBC. The telegraph carries a counter and a checksum, the TSC1 lesson (F-10). Requirements SR-15 to SR-20.
4. **The reference propulsion controller** ([#66](https://github.com/Open-Heavy-Machinery/open-crank/pull/66)): `portable/propulsion_ctrl` and its firmware `oc-stm32g4-propulsion`. Requirements SR-21 to SR-25. A lost engine status or lever is a fault it reports, but it does not cut propulsion.
5. **The machine `vessel`** ([#67](https://github.com/Open-Heavy-Machinery/open-crank/pull/67)): one `s50me` on the propeller `fpp`, `--machine vessel` in every Level 1 runner, `open-crank-mc --propulsion` on `vcan`, and nine scenarios in `scenarios/vessel/`. Exit criterion 1 was met here.
6. **The plant interface, extracted** ([#68](https://github.com/Open-Heavy-Machinery/open-crank/pull/68)): `opencrank/runtime/engine.h`, below.
7. **`vessel` on the board** ([#69](https://github.com/Open-Heavy-Machinery/open-crank/pull/69)), then the release ([#70](https://github.com/Open-Heavy-Machinery/open-crank/pull/70)).

**Three changes on the way,** each said in its pull request:

- **The engine's ID is `s50me`, not `9s50me`:** a profile's name cannot start with a digit.
- **The telegraph has no start or stop bits.** As on an engine telegraph, the order itself starts the engine (non-zero from stop), stops it (zero) and reverses it (the opposite sign).
- **A ninth scenario, `engine_status_lost`,** grades SR-24 on the bus: with the engine's status lost, the controller reports the fault and keeps the order.

## The plant interface

With both engines running beside each other, the interface was read from the code that ran them, not designed ahead. An engine takes an order (`oc_engine_rx()`), hears network management (`oc_engine_hear()`), decides (`oc_engine_control()`), gives the loads its speed (`oc_engine_rpm()`), moves (`oc_engine_physics()`) and sends its frames (`oc_engine_transmit()`). The bench keeps the machine: the scenario's signals, the links, the loads, the panels and time.

**A tag and a union, not function pointers** (ARCHITECTURE D20). The bench holds its engines by value, so a new kind of engine changes `engine.h` whatever the dispatch. With a `switch`, the compiler's `-Wswitch` names every call that misses a new kind, and each engine's state stays typed. Function pointers would pay only for engines from outside the repository, and those are deferred.

**Exit criterion 2 asked for a written list** of what the second plant forced to change in the core, and why. ARCHITECTURE §4.6 has ten items. Among them:

- the step order became explicit: control, then the loads at the engine's speed, then physics, then frames;
- speed is signed at the interface;
- the engine owns its protocol, and the bench only routes frames;
- there is a second reference device under test and a second panel, the bridge lever.

The list also names what did not change: the four-stroke plant, the engine ECU, the pump, Level 2, the existing J1939 messages, the machine controller and open-tick.

**Every trace, frame log, report and verdict file of every earlier machine and of Level 2 stayed byte-identical,** to `main` before the extraction and to `v0.5.0` at the release (D19).

## What broke

- **Claims from memory while sourcing the engine (F-76).** Three statements were written from what "everyone knows", not from a source read: a count of timed channels, that the lube-oil pumps on this class are electric, and a range for the light running margin. The numbers pass caught each before its commit. The rule grew: a fact about a real engine is read in a cited source, or written as an assumption or an Estimate with its reason.
- **Sources a fetch cannot read (F-80).** The class register refuses automated fetches, so the maintainer read the ship's entry. MAN's documents came compressed or too large and were read locally. A search tool's summary offered as a source contradicted itself. A summary is a lead, never a source.
- **Two cppcheck versions, two sets of MISRA findings (F-77).** A development PC's cppcheck and CI's reported different findings, and two pull requests each needed a second CI round. CI's report decides.
- **A rename while a mutation run was going (F-78).** Four mutants came back STALE: the code under test had changed under them. While a mutation run is going, only documents are edited.
- **Checks that read one machine directory (F-79).** `check_requirements.py` did not read the two-engine machines' criteria, and CI's `traces` job did not compare their scenarios. Both were fixed in #67, and the criteria that cite a requirement went from 93 to 164.
- **A total its parts did not add up to (F-84).** A ready comment said 35 scenarios had been compared, when its own parts made 31. It was corrected right after it was posted; the numbers pass now covers comments too.
- **A CI of about 22 minutes (F-85).** The `vcan` suite runs in real time, and `vessel`'s nine scenarios run for up to 110 s each. Every mutation ran the tests serially, twice. After the release, #71 split both jobs into four shards and ran the tests in parallel. CI now takes about 6 minutes, with nothing under test changed.

## On the board

The NUCLEO-G431KB ran the reference propulsion controller (`oc-stm32g4-propulsion`) against `vessel` simulated on the host ([measurements](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/docs/measurements/2026-12-04-vessel-board/README.md)). The verdict was BENCH OK: nine of nine scenarios and 42 of 42 criteria passed, with 0 late steps. The worst observed `pc_step` was 3148 cycles (18.5 µs). The reference firmware on `single` was still BENCH OK on the same commit.

Some reactions differ from the in-memory run (F-86), all within their criteria's windows. The ones read from the controller's DM1, sent once a second, differ by less than 1000 ms: the board starts at its reset, before the bench, so its DM1 falls at another point of the second. Two read from the order differ by 70 ms, less than one period of the telegraph. Why those two and not the others was not traced in v0.6.

## Where it ended

open-crank **`v0.6.0`** was released on 2026-12-04 and marked Latest ([#70](https://github.com/Open-Heavy-Machinery/open-crank/pull/70)). All four exit criteria of v0.6 are met:

1. Both plants run on the same runtime and scenario runner: `vessel` in memory and on `vcan`, two runs of each scenario identical, and every earlier machine's traces unchanged.
2. The written list of what the second plant forced to change in the core, and why; the plant interface extracted, and both four-stroke engines on it.
3. Tests for the new physics and each new safety requirement, each with a mutation; 124 mutations in all.
4. The reference propulsion controller passes `vessel`'s criteria on the board.

**Left open at the release:**

- **no ship speed:** a crash stop sees no hull momentum;
- **the propeller is an Estimate** of the ship's, and the engine's Mark is not given;
- **Level 1 only** for the two-stroke;
- **why two order-read reactions differ by 70 ms on the board** (F-86).

## Check yourself

<details markdown="1"><summary>1. Why was the plant interface written only in v0.6, after the two-stroke was built?</summary>

With one plant, any interface is a guess about what a second one will need. The two-stroke was built beside the four-stroke, and the interface was read from what the two actually shared. ARCHITECTURE §4.6 lists what the second plant forced to change in the core, and why.
</details>

<details markdown="1"><summary>2. Why is the two-stroke not controlled over J1939?</summary>

J1939 is not how that engine is controlled, and the real engine control system's interface is proprietary. open-crank defines its own messages, `OC_ME_*`, on CAN with 29-bit identifiers in J1939's format. They are documented as open-crank's, and they keep `vcan`, the board, the DBC, open-rig and the oracle working unchanged.
</details>

<details markdown="1"><summary>3. The bridge's orders stop arriving. What does the engine do, and why?</summary>

It holds the last valid order and raises an alarm, and local control can take over. On a ship, cutting propulsion on a communication fault can be the dangerous choice. This is the project's design, not a rule quoted from a class society.
</details>

<details markdown="1"><summary>4. Why a tag and a union for the engine kinds, and not function pointers?</summary>

The bench holds its engines by value, so a new kind changes `engine.h` either way. With a `switch`, `-Wswitch` names every call that misses the new kind, and each engine's state stays typed. Function pointers would pay only for engines from outside the repository, which are deferred.
</details>

<details markdown="1"><summary>5. No public source gives the SHUREI II's propeller. What does the model do?</summary>

It uses an Estimate, said to be one: a fixed-pitch propeller on the reversing engine, matched to its rated point. If the ship's propeller differs, that part is the model's, not the ship's.
</details>

**Sources:** open-crank [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/CHANGELOG.md) (v0.6.0), [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/ROADMAP.md) (v0.6), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/ARCHITECTURE.md) §4.6 and D20, [docs/bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/docs/bus-interface.md) (the two-stroke engine's control interface), [docs/safety.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/docs/safety.md) (SR-15 to SR-25), [docs/measurements/2026-12-04-vessel-board/](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/docs/measurements/2026-12-04-vessel-board/README.md); open-crank #63–#71; the project's decision log (the v0.6 design) and findings F-76 to F-86, 2026-12-04.
