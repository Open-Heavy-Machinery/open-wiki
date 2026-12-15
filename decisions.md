# Key decisions

The decisions that shape the projects, each with its reason and the chapter that tells the story. open-crank's own numbered decisions D1–D21 are in its [ARCHITECTURE.md §7](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/ARCHITECTURE.md); open-tick's are in its [VISION.md §5](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/VISION.md). This page gathers the ones that cross repositories, and adds the ones that were reversed.

## How decisions are made

- **The decision test**, from day one:
  1. Is it closer to real firmware?
  2. Does it work on any board, or only on mine?
  3. Is it cheap to undo?
- **A proposal comes with a recommendation**, and the maintainer decides. Where a design leaves a choice open, it is asked before building, not discovered in review.
- **A design is checked against the real code** before it is called checked. Several entries below were corrected that way.

## The decisions

### The shape of the project

| Decision | Why | Chapter |
|---|---|---|
| Physics in the plant, decisions in a separate engine ECU | a plant that helps hides whether the controller kept the engine alive | [1](history/01-origins.md) |
| Three zones, one-way dependencies, enforced in CI (`portable/`, `sim/`, `platforms/`) | the same control source must build for a board; without a rule it drifts into a Linux program | [1](history/01-origins.md) |
| The machine owns simulated time; drivers advance it | fast deterministic CI, and lockstep with an emulator | [1](history/01-origins.md) |
| Scenarios and criteria are data, not code | one file runs in tests, on `vcan`, on the board, on the pins | [1](history/01-origins.md), [3](history/03-the-oracle.md) |
| Everything not about the engine moves into open-tick; **open-tick never depends on anyone** | a second machine must not rewrite it; a core that includes an application is no longer a core | [1](history/01-origins.md), [3](history/03-the-oracle.md) |
| **The pull rule:** open-tick builds only what an application's current milestone needs | no speculative framework | [1](history/01-origins.md) |
| open-tick counts time in `uint64_t` nanoseconds | bridges timestamp edges in tens of ns; the formats need not change when they arrive | [1](history/01-origins.md), [3](history/03-the-oracle.md) |
| Moving code must not move behaviour: traces byte for byte in CI | a refactor that changes a trace by one bit is wrong, unless it says so (`behaviour-change`) | [1](history/01-origins.md) |

### Grading

| Decision | Why | Chapter |
|---|---|---|
| The oracle sees only the DUT's frames; times come from scenario events | it grades what any device does, not what the simulated engine says | [3](history/03-the-oracle.md) |
| Grade the safe outcome, not the style; silence counts as releasing | a suite for any controller, not a copy of the reference | [3](history/03-the-oracle.md) |
| Mutants prove the criteria bite; a survivor is a written, approved exception | an oracle that sees nothing passes the reference too | [3](history/03-the-oracle.md) |
| A late run is INVALID, rerun once in CI; a FAIL is never rerun | a late run was not graded on its scenario; a failure is a verdict | [3](history/03-the-oracle.md), [5](history/05-faults-and-safety.md) |
| Verdicts in a separate file, from the same state as the report | they can never disagree, and the trace format stays unchanged | [4](history/04-automation-and-verdicts.md) |

### The board

| Decision | Why | Chapter |
|---|---|---|
| Board-vs-SIL tolerances by judgment, written before comparing (±30 ms) | delay shifts events, not amplitudes | [2](history/02-board-on-the-bus.md) |
| Firmware built in CI from the repository; ST's code fetched, never copied; no CubeMX code | reproducible and reviewable, and no copyrighted code in the repository | [4](history/04-automation-and-verdicts.md) |
| No self-hosted CI runner with the board | a fork's pull request would run code on the maintainer's machine | [4](history/04-automation-and-verdicts.md) |
| A watchdog reset starts in FAULT (option B) | a restart caused by a hang is a fault like any other | [5](history/05-faults-and-safety.md) |
| Keep the HSI clock and declare its bias; no soldering | the bias is measured and fits the budgets | [2](history/02-board-on-the-bus.md), [7](history/07-the-bridge.md) |

### The bus

| Decision | Why | Chapter |
|---|---|---|
| Link faults keep the CAN CRC; same-id frames never overtake | as on a real bus; it proves the application's checksum covers the data | [5](history/05-faults-and-safety.md) |
| TSC1 carries J1939-71's counter and checksum; a jump is accepted, a repeat refused | one corrupted byte drove the engine to 2194.6 rpm unnoticed (F-10) | [5](history/05-faults-and-safety.md) |
| Frame logs with two times; `t_s` sets the axis, `t_bus_s` is a measurement | the two must never be confused once the FPGA joins | [6](history/06-the-bus-view.md) |
| A DBC as the bus dictionary, the contract still in prose | the industry's format, checked against the encoders | [6](history/06-the-bus-view.md) |

### The bridge and Level 2

| Decision | Why | Chapter |
|---|---|---|
| Measure the link first, in spikes, then design | every choice depended on numbers nobody had | [7](history/07-the-bridge.md) |
| The bridge owns time; the host looks ahead H = 16; host-initiated ping-pong | a 6 ms link against 1 ms steps; full duplex hangs the BL616 | [7](history/07-the-bridge.md) |
| CAN stays on the host, mapped onto the bridge's clock | a CAN controller in the FPGA means new hardware and far more gateware | [7](history/07-the-bridge.md) |
| Dead time accepted and declared; mean-speed control only | per-cylinder dynamics would not be faithful through this link | [7](history/07-the-bridge.md), [8](history/08-level-2.md) |
| The fidelity contract refuses what the bridge does not guarantee, with measured numbers only | a run that cannot be shown faithful is not called faithful | [7](history/07-the-bridge.md) |
| The plant uses the bridge's own 48-bit accumulator as its angle | no drift, and an exact angle for every injection | [8](history/08-level-2.md) |
| Injection edges from hardware timers; the ECU's logic in `portable/` | jitter from the timers, not interrupt latency; the same logic in memory and on the board | [8](history/08-level-2.md) |
| Criteria limits from the model plus 20 %, written before the board run | the board is judged against a prediction | [8](history/08-level-2.md) |

### Two engines and profiles

| Decision | Why | Chapter |
|---|---|---|
| A machine is a profile: parameters, wiring, provenance and fidelity requirements in YAML, **never equations** | a reviewable file whose provenance the build checks; equations stay where tests guard them | [9](history/09-two-engines.md) |
| A strict loader over PyYAML, pinned by SHA-256; every error names the file, the line and the key | YAML 1.1 and duplicate keys would otherwise change a machine silently | [9](history/09-two-engines.md) |
| One bench with N engines, not two benches | the claims between engines are bus traffic | [9](history/09-two-engines.md) |
| The device under test commands engine A only; engine B idles on its own governor | engine B is there to prove independence and claiming | [9](history/09-two-engines.md) |
| J1939-81 values from public sources only; the rest marked unverified | the standard is paywalled, and a value from memory is a claim without a source | [9](history/09-two-engines.md) |
| Every claim waits 250 ms | whether some addresses may start at once is unverified; the conservative reading | [9](history/09-two-engines.md) |
| The controller follows its engine by NAME, and sends no TSC1 without it | an address can change hands on a shared bus; it must never command the wrong engine | [9](history/09-two-engines.md) |
| `single` does not claim, and neither does the controller there | its traces stay byte-identical to v0.4.0 | [9](history/09-two-engines.md) |

### A marine two-stroke

| Decision | Why | Chapter |
|---|---|---|
| The two-stroke's device under test is the bridge's remote control; a simulated engine control system answers it | it mirrors Level 1's machine controller and engine ECU, and keeps one meaning of "device under test" | [10](history/10-a-marine-two-stroke.md) |
| The two-stroke speaks open-crank's own `OC_ME_*` messages, not J1939 | J1939 is not how that engine is controlled, and the real interface is proprietary; CAN keeps every tool working | [10](history/10-a-marine-two-stroke.md) |
| Build the second plant first, then extract the plant interface from the code | with one plant any interface is a guess; every earlier trace stays byte-identical (D19) | [10](history/10-a-marine-two-stroke.md) |
| The plant interface is a tag and a union, not function pointers (D20) | the bench holds engines by value, so a new kind changes `engine.h` anyway; `-Wswitch` names every call that misses it | [10](history/10-a-marine-two-stroke.md) |
| When the bridge's orders stop, the engine holds the last order and raises an alarm | cutting propulsion on a communication fault can be the dangerous choice on a ship; the project's design, not a class rule | [10](history/10-a-marine-two-stroke.md) |
| A real ship's engine, from its class register and the maker's public documents; what no source gives is an Estimate, said so | a fact about a real engine is read in a cited source, never recalled (F-76, F-80) | [10](history/10-a-marine-two-stroke.md) |
| No ship speed, and Level 1 only | the hull and the electronically timed cylinders are models of their own; both are stated limits | [10](history/10-a-marine-two-stroke.md) |

### A ship's power plant

| Decision | Why | Chapter |
|---|---|---|
| The same ship's four generator sets, each the existing four-stroke kind of engine with a new profile | a set's engine has no physics the four-stroke lacks; v0.7 tests the loads and the coupling, not the plant interface | [11](history/11-a-ships-power-plant.md) |
| The device under test is a PMS: TSC1 to the sets, open-crank's own `OC_EP_*` to the switchboard | J1939's generator-set messages are in a paid standard, and the manual read leaves most resolutions out | [11](history/11-a-ships-power-plant.md) |
| Frequency, active power and synchronising only; voltage regulators ideal | that is what a PMS acts on through the governors; voltage would be a second model, a stated limit | [11](history/11-a-ships-power-plant.md) |
| TSC1 to each set every 20 ms, two sets per step | a step's frames fit the reference board's three transmit buffers; a Choice, not a J1939 rate | [11](history/11-a-ships-power-plant.md) |
| The load port written down, with the pump, the propeller and the electrical plant behind it | the first load on several engines is the shape of the post-1.0 co-simulation; its contract is rehearsed in deterministic C | [11](history/11-a-ships-power-plant.md) |
| When the switchboard's status is lost, the PMS holds its requests and sends no order | acting blind on a communication fault can be the dangerous choice on a ship, as in v0.6 | [11](history/11-a-ships-power-plant.md) |
| The order to v1.0: Level 1 governs Level 2 (v0.8), the crane's kinematics (v0.9), the embedded control API (v1.0) | v1.0 is your firmware at both levels at once; the crane's anti-stall goes inside v0.8: it limits the pump on the engine speed the engine ECU reports, as the sources read do, not on its reported torque | [16](history/16-whats-next.md) |
| The controller governs the board's ECU from the host in v0.8; the second board is v1.0's | the governing logic is the same `portable/machine_ctrl` on the host or on a board; what a board proves (timing, its CAN path, its watchdog, its port) belongs to "everything together on the board" | [12](history/12-level-1-governs-level-2.md) |
| Two sets of criteria in one run, each naming the device it grades | with two devices under test, a failure must point at one; the ECU's criteria stay as in v0.4, the controller's read only its frames | [12](history/12-level-1-governs-level-2.md) |
| A work speed of 1000 rpm while the lever asks for flow, instead of changing the reference ECU | at 750 rpm the ECU's governor and the bridge's delay oscillate under full load (F-101); a crane's control raises the diesel's speed with its pumps, and the ECU stays the fixed device | [12](history/12-level-1-governs-level-2.md) |

### The crane

| Decision | Why | Chapter |
|---|---|---|
| A new machine, `crane`: the superstructure's `d936la6` turns one load-sensing pump for four movements; the chassis' `d9508a7` idles beside it on the same segment | a mobile crane has a carrier and a superstructure engine (LTM 1130-5.1); two movements at once saturate the pump, the sharing v0.8 left out | [13](history/13-the-cranes-kinematics.md) |
| The crane is a fourth kind of load and holds its pump | four movements share one pump, whose pressure is the most loaded movement's; the port turns each engine through one load | [13](history/13-the-cranes-kinematics.md) |
| The machine sends its own levers and sensors, in three messages of open-crank's own | a load moment limiter computes from the crane's own sensors (BAL 4.02 §1.1); J1939 has no crane messages | [13](history/13-the-cranes-kinematics.md) |
| Flow sharing in proportion, and speed with flow up to 1900 rpm | when the pump is short every movement slows alike and none stops; a crane's control raises the diesel's speed with the levers | [13](history/13-the-cranes-kinematics.md) |
| A load moment limiter with a chart of open-crank's own: a warning at 90 %, a stop at 100 % that cuts only the movements that increase the moment | as BAL 4.01 describes it, so the operator can always bring the load back; no manufacturer chart is copied | [13](history/13-the-cranes-kinematics.md) |
| The oracle computes the utilisation itself, from the sensors' frames | to grade the controller's figure, not to trust it | [13](history/13-the-cranes-kinematics.md) |
| The reference engine ECU claims its address, off by default | the board's engine shares a segment with a second engine that claims; `single` and every earlier Level 2 run stay unchanged | [13](history/13-the-cranes-kinematics.md) |
| open-rig draws joints from trace columns, never a crane | the viewer must stay free of machines; the application's layout describes the chain | [13](history/13-the-cranes-kinematics.md) |
| The overshoot at a release is written down, not fixed in v0.9 | its fix changes the controller's law, which is the maintainer's decision (F-102) | [13](history/13-the-cranes-kinematics.md) |

### The embedded control API

| Decision | Why | Chapter |
|---|---|---|
| The public API is the codec headers and the call pattern of the four reference units, under Semantic Versioning from 1.0.0 | SemVer asks for a declared public API at 1.0.0, and users already write against exactly these | [14](history/14-the-embedded-control-api.md) |
| A minor version may add parameters, functions and messages; removing, renaming or changing a meaning is a major version | a breaking change is one that forces users to change their code (Zephyr's API lifecycle); users start from the default parameters | [14](history/14-the-embedded-control-api.md) |
| The contexts stay plain structs whose fields are not contract (D21) | a unit is stored statically, so its size must be visible; opaque handles would need a heap or a size constant per unit | [14](history/14-the-embedded-control-api.md) |
| The API is checked against a committed snapshot, and by an example built against the installed headers alone | a removal or a changed signature is caught before a release is | [14](history/14-the-embedded-control-api.md) |
| EEC1's torque gets J1939's meaning in the reference ECU before 1.0.0 (F-99) | after 1.0.0 a changed meaning would be a major version | [14](history/14-the-embedded-control-api.md) |
| The Level 1 board is a second NUCLEO-G431KB | it reuses the board platform and tools, so the work goes into the API and the two-board loop; the H755 becomes a v1.x | [14](history/14-the-embedded-control-api.md) |
| Every board tool chooses its board by ST-LINK serial and refuses an ambiguous bench (F-105) | two boards of the same part cannot be told apart otherwise | [14](history/14-the-embedded-control-api.md) |

### Co-simulation

| Decision | Why | Chapter |
|---|---|---|
| A physics engine the project does not write runs as a separate process, the peer, over a local socket (open-tick v0.6) | a socket pair keeps message boundaries at a few microseconds a round trip, and the bench knows at once when the peer's process ends, and can kill it | [15](history/15-mujoco-and-the-cab.md) |
| The bench owns time: one exchange per step, and the peer reads no clock | free runs stay deterministic, and the same peer runs as fast as the CPU allows or paced against a board | [15](history/15-mujoco-and-the-cab.md) |
| A peer that does not answer within 500 ms ends the run with a named error | a missing answer is a failure to report, never a value to guess | [15](history/15-mujoco-and-the-cab.md) |
| The crane's hydraulics stay in open-crank; MuJoCo gets only the mechanics, a speed target and a force limit per movement (open-crank v1.1) | the controller under test commands the hydraulics and they load the engine; the controller and its API do not change | [15](history/15-mujoco-and-the-cab.md) |
| open-crane's MuJoCo model is shaped like open-crank's crane `boom60` (open-crane v0.2) | the controller's load moment limiter is calibrated for `boom60`, so it reads this crane correctly | [15](history/15-mujoco-and-the-cab.md) |
| Level 2 with MuJoCo gets a design of its own *(planned)* | the worst lateness measured, 2.9 ms, is more than the hard loop's 1 ms step, so a Python peer cannot run in lockstep inside it | [15](history/15-mujoco-and-the-cab.md) |

### Process

| Decision | Why | Chapter |
|---|---|---|
| Installers, demos and evidence live in the public repositories | people run them from there | [7](history/07-the-bridge.md) |
| A release pull request before every tag | the code's version (`CMakeLists.txt`, `version.h`) must match the tag | [9](history/09-two-engines.md) |

## Reversed or corrected

Decisions are not sacred. This is what changed, and the reason that changed it.

| First | Then | Because | Chapter |
|---|---|---|---|
| CAN sample point at 80 % | 87.5 % (prescaler 17, SJW 5) | the usual recommendation for J1939 at 250 kbit/s | [2](history/02-board-on-the-bus.md) |
| tolerances from a formal method | engineering judgment, ±30 ms | delay only shifts events in time | [2](history/02-board-on-the-bus.md) |
| "released" = not in speed control | override mode `00` or silence | a mutant sending speed mode with no speed survived | [3](history/03-the-oracle.md) |
| mutants on `vcan`, about 13 min | in memory, 0.08 s | deterministic and always available | [3](history/03-the-oracle.md) |
| the oracle moved as-is, in ms | in `OtkNs` | the only ms API in `core/`, due to break with the bridges | [3](history/03-the-oracle.md) |
| "reaction times equal to the last board run" | "within one 10 ms step" | the board's and the bench's ticks are not synchronised | [4](history/04-automation-and-verdicts.md) |
| PRs left as drafts for the maintainer | the agent marks them ready under a checklist | a commit pushed after a merge never reached `main` | [4](history/04-automation-and-verdicts.md) |
| board code written only by the maintainer | the agent writes `platforms/stm32g4/` | needed to build it in CI and automate the bench | [4](history/04-automation-and-verdicts.md) |
| `corrupt` always flips the last byte; jitter may reorder | the scenario picks the byte; same-id order kept | flipping TSC1's checksum byte proves nothing; real CAN ordering | [5](history/05-faults-and-safety.md) |
| the controller's DM1 in v0.3.1 | v0.3.3, one frame, no BAM | MISRA scope, then a re-check: the controller holds one fault | [5](history/05-faults-and-safety.md), [6](history/06-the-bus-view.md) |
| the frame log written "at the links" | at the application's bus boundary | the code showed links are elsewhere (F-4) | [6](history/06-the-bus-view.md) |
| analog setpoints every 10 ms | every 1 ms | bandwidth did not require less | [7](history/07-the-bridge.md) |
| a 32-bit crank accumulator | 48 bits | 0.754 rpm per step was too coarse (F-25) | [7](history/07-the-bridge.md) |
| H = 12 with the C host | H = 16 kept | 12 held only on a quiet host | [7](history/07-the-bridge.md) |
| "no release for now" | a release when its reason is good | open-crank had to pin the hard driver at a tag | [7](history/07-the-bridge.md) |
| a scheduling margin of 600 µs | 1200 µs | replies carrying captures missed the instant (F-56) | [8](history/08-level-2.md) |
| cam taken only in CRANK | remembered while counting teeth | sync took 3.4 revolutions at worst, not 3 (F-50) | [8](history/08-level-2.md) |
| DUT-to-plant delay 17.3 ms; dip limit 1227 rpm | 31.2 ms declared, 30 steps modelled; 1207 rpm | the board showed 29–30 ms (F-55) | [8](history/08-level-2.md) |
| the BL616's resets blamed on USB autosuspend | ruled out, cause unknown | they continued with power management off (F-58) | [8](history/08-level-2.md) |
| open-tick's v0.5 criterion 1: two-engine traces equal "the hand-written version" | two runs of each are identical | that version did not exist | [9](history/09-two-engines.md) |
| the controller's claim expected to leave the traces unchanged, since it comes before the 500 ms run confirmation | the two-engine traces changed, as [#60](https://github.com/Open-Heavy-Machinery/open-crank/pull/60) explains; `single` does not claim | the 250 ms wait holds back the first TSC1, pump command and DM1 | [9](history/09-two-engines.md) |
| the controller sends Address Claimed, then a Request | the Request first | after a claim, only answers may be sent for 250 ms, and a Request is not an answer | [9](history/09-two-engines.md) |
| the engine ID `9s50me` | `s50me` | a profile's name cannot start with a digit | [10](history/10-a-marine-two-stroke.md) |
| a telegraph order with start and stop bits | the order alone starts (non-zero from stop), stops (zero) and reverses (the opposite sign) | as on an engine telegraph | [10](history/10-a-marine-two-stroke.md) |
| a synchronising power of 1.0 pu/rad, chosen for the 10 ms step | 2.5 pu/rad, from a transient reactance near 0.4 pu (Estimate) | a set alone slipped a pole at 1.95 times its rated load | [11](history/11-a-ships-power-plant.md) |
| an overload trip at 110 % | 102 % for 10 s (Estimate) | one set gives at most about 104 % of its rating, so 110 % could never trip | [11](history/11-a-ships-power-plant.md) |
| "a lower set closes first" onto a dead bus | removed; one close at a time is the guard | the rule could hold a permitted set behind one that never gets permission | [11](history/11-a-ships-power-plant.md) |
| a luffing cylinder of 4.0 L/° | 4.4 L/° (Estimate) | with 4.0 the 60 m boom could not raise its chart load below 40° within the relief margin | [13](history/13-the-cranes-kinematics.md) |
| the power cap binds on `crane` | it does not: the lag at a lever step is held by the ramp and the anti-stall | the engine's steady full-load torque from 1000 rpm, 1280 Nm, is above the pump's 955 Nm at relief | [13](history/13-the-cranes-kinematics.md) |
| speed with flow asks for the speed that gives the flow | 5 % more | the governor's droop under load left the slew at 97 % of its speed | [13](history/13-the-cranes-kinematics.md) |
| v0.8's lever steps grade the crane at Level 2 | `scenarios/crane_l2/`, two of the crane's own | the lever steps move the hoist lever, which the crane mode does not read | [13](history/13-the-cranes-kinematics.md) |
| the NUCLEO-H755ZIT6 as v1.0's Level 1 board (#84) | a second NUCLEO-G431KB; the H755 a later v1.x | the maintainer's choice when the bench was wired: the same board platform and tools | [14](history/14-the-embedded-control-api.md) |
| the overshoot at a release written down as a limit (v0.9) | the pump eases down at 100 %/s on `crane` (SR-42) | the maintainer approved the fix with v1.0, before the API froze; the peak fell from 2241–2247 to 1895 rpm on the board | [14](history/14-the-embedded-control-api.md) |
| SR-41: a spool never exceeds its lever | bounded in time: for 1.1 s after a release (Z3) | the ease-down holds a released spool above its lever | [14](history/14-the-embedded-control-api.md) |

## Check yourself

<details markdown="1"><summary>1. Name the three questions of the decision test.</summary>

Closer to real firmware? Any board, or only mine? Cheap to undo?
</details>

<details markdown="1"><summary>2. Pick one reversed decision and say what evidence reversed it.</summary>

For example: the DUT-to-plant delay was declared 17.3 ms, and the board's captures arrived 29–30 ms late (F-55). The declaration became 31.2 ms, the model 30 steps, and the criteria limits were re-derived.
</details>

<details markdown="1"><summary>3. Why was the plant interface not written before v0.6?</summary>

With one plant any abstraction is a guess (ARCHITECTURE §9). It was extracted in v0.6, from the code that ran the diesel and the marine two-stroke side by side, with every earlier trace byte-identical.
</details>

**Sources:** the [history chapters](history/), open-crank [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/ARCHITECTURE.md) §7, §9, open-tick [VISION.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/VISION.md) §5; for co-simulation, open-tick [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/ARCHITECTURE.md) §3.18 and open-crank [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.1.0/ARCHITECTURE.md) §4.6 (the load port); the project's decision log, 2026-11-18 to 12-06.
