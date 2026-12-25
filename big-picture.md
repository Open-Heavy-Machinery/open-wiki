# The big picture

This page summarises: what the repositories are, what one run looks like and which program does what. Why each piece exists, one problem at a time and in the order they were met, is [The walkthrough](walkthrough.md).

## The problem

To a microcontroller, the world is voltages on its pins, edges with timing, and frames on a bus. It cannot see the crane, the vessel or the engine behind them. If something produces those signals faithfully enough, the firmware cannot tell a simulated machine from a real one.

The project began with one person's problem, told on the [website](https://open-heavy-machinery.github.io). They wanted to practise firmware for critical infrastructure the way it is really written: an STM32G431KB as the engine ECU of a Liebherr D936 and of a Mitsui MAN B&W 9S50ME, against engines that answer back. Neither engine fits in an 8 m² apartment in Tokyo. So they wrote the engine instead.

Writing a believable engine meant writing a lot that has nothing to do with diesels:

- a clock that never reads the wall;
- scenarios as data;
- a bench that grades firmware by its frames;
- tests that can fail;
- and, later, a way to put the engine on the microcontroller's pins.

None of that cares whether the machine is a crane or a robot. That part became a project of its own, **open-tick**.

## In one picture

Your firmware (orange) is one node on a CAN bus. Everything else on that bus is the simulated machine (blue), which answers it the way the real one would. A referee listens to every frame, and every run leaves files you can replay in the browser. The same picture, step by step for a newcomer, is on the website: [How it works](https://open-heavy-machinery.github.io/how-it-works/).

```mermaid
flowchart LR
    fw["<b>Your firmware</b><br/>you write this"]
    bus(["<b>CAN bus</b>, J1939<br/>virtual or real wires"])
    subgraph sim ["The simulated machine, on the PC"]
        engine["Diesel engine + hydraulics<br/><i>open-crank</i>"]
        crane["Crane physics in MuJoCo<br/><i>open-crane</i>"]
        clock["Clock, scenarios, faults<br/><i>open-tick</i>"]
    end
    cab["Cab in the browser<br/><i>open-crane</i>"]
    oracle["Oracle: PASS or FAIL<br/><i>open-tick</i>"]
    rig["Replay in the browser<br/><i>open-rig</i>"]
    fw <-- "run at 1500 rpm / running at 1500 rpm" --> bus
    bus <--> engine
    engine <-. "lockstep, every 10 ms" .-> crane
    clock -.- engine
    cab <--> bus
    bus -. listens .-> oracle
    oracle -- files --> rig
    classDef yours fill:#f0883e33,stroke:#f0883e,stroke-width:3px
    classDef here stroke:#8b949e,stroke-width:4px
    class fw yours
    style sim fill:#4493f811,stroke:#4493f8,stroke-dasharray:6 6
```

## The repositories

| Repository | What it is | Depends on |
|---|---|---|
| [open-tick](components/open-tick.md) | **The core.** Simulated time, scenarios, the oracle that grades a device under test, traces and frame logs, transport faults, the bridges to real hardware (SocketCAN, the Tang Nano 20K FPGA), the fidelity contract | nothing: "applications depend on open-tick, never the other way round" |
| [open-crank](components/open-crank.md) | **The first machine.** A heavy-duty diesel (`d936la6`, a Liebherr D936L A6-class inline six) with a hydraulic hoist pump, a simulated engine ECU, J1939, a reference machine controller, a reference engine ECU, and the STM32 firmware that runs them on a board. Since v0.6 also a marine two-stroke (`s50me`) on a propeller, with its own engine control system and a reference propulsion controller, behind one plant interface. Since v0.7 also a ship's electrical plant: four generator sets on one switchboard, a reference power management system (PMS), and the load port every load meets. Since v0.9 a two-engine mobile crane, and since v1.1 that crane with its mechanics computed by open-crane | open-tick, as a git submodule pinned to a tag |
| [open-rig](components/open-rig.md) | **The viewer.** A static web page that draws traces, the oracle's verdicts, the decoded bus and a cluster read from it, served at [open-heavy-machinery.github.io/open-rig](https://open-heavy-machinery.github.io/open-rig/) | only the file formats open-tick documents, never code |
| [open-crane](components/open-crane.md) | **The first machine in a 3D engine.** A mobile crane in MuJoCo, a physics engine the project does not write. It shows open-crank's crane live from the bus, computes that crane's mechanics as a co-simulation peer, in lockstep with open-crank's bench, and lets a person operate it from a cab in the browser, a node of its own on the bus | open-tick's co-simulation protocol and open-crank's bus messages and crane profile, copied and pinned; no code linked, and open-crank starts it as a separate process |
| [the website](https://open-heavy-machinery.github.io) | The public face: mission, projects, verified numbers | nothing; every number on it comes from a CI run |

**[open-robots](https://github.com/Open-Heavy-Machinery/open-robots/tree/v0.1.0)** proves that open-tick is not "a diesel in disguise": there is no engine in it and no J1939. Its first release, `v0.1.0`, is a four-wheel mecanum base in MuJoCo. It moves because a controller commands its four simulated ODrive motor controllers over CAN. It runs on the same open-tick release as open-crank, unchanged. Sensors, motors on PWM and direction, and Gazebo are *(planned)*.

**Machines in a 3D engine get repositories of their own.** open-crane is the first: open-crank keeps its machines' hydraulics, controllers and bus, and a 3D engine takes only what it computes best, the mechanics, through open-crank's load port. More such machines are meant to follow *(planned)*, each a repository of its own (open-crank's ROADMAP, "Beyond 1.0").

The one-way dependency is checked in CI, not promised. open-tick's `tools/check_deps.sh` fails on any include of an application header. open-crank's `tools/check_portable.sh` fails if the code meant for firmware needs anything from the host.

## One run, end to end

![One run: inputs, the host with open-crank on open-tick, three bridges, the device under test, and the files every run leaves, which open-rig draws](assets/diagrams/system.svg)

1. **Inputs are data.**
   - A scenario (`scenarios/hoist_step.csv`) says what happens and when: the key turns, the starter is pressed, the operator pulls the hoist lever to 85 %, a fault is injected.
   - Its criteria file (`hoist_step.accept.csv`) says what the device under test must do in response, in time windows measured from those events.
2. **The host runs the machine.** open-crank's plant, simulated engine ECU and hydraulic pump are stepped by open-tick's clock: every 10 ms at Level 1, every 1 ms at Level 2.
   - A **driver** decides how fast simulated time passes: as fast as the CPU allows (tests), one step per 10 ms of wall clock (a board on a real bus), or paced by the FPGA's oscillator (a board on the pins).
   - See [Time, SIL and HIL](concepts/time-sil-hil.md).
   - On the machine `crane_mj` (open-crank v1.1), the bench also steps a **peer**, open-crane's MuJoCo crane, as a separate process: one exchange per step over open-tick's co-simulation link, and the bench waits for its answer. See [open-crane](components/open-crane.md).
3. **A bridge carries the signals** to the device under test (DUT):
   - in memory: the reference controller in the same process;
   - SocketCAN: `vcan`, or a USB-CAN adapter and a real board;
   - the Tang Nano 20K: a crank wheel and a cam on the pins, injector pulses captured.
4. **The DUT is the firmware being developed.** It is never part of the project's code, even when it is the project's own reference firmware.
   - **Level 1:** it is the machine's controller, on CAN.
   - **Level 2:** it is the engine's own ECU, on the pins.
5. **The oracle grades** the DUT only by what it sends: its frames and its pulses, never its internal state. See [The oracle](concepts/oracle-and-criteria.md).
6. **Every run leaves files:**
   - a trace (one row per step);
   - a frame log (every CAN frame, with two times);
   - a verdict file (one row per criterion);
   - on the FPGA bridge, a budget file (every timing quantity, declared against measured).

   [open-rig](components/open-rig.md) draws them in a browser.

## Two levels: who is under test

The single distinction that drives open-crank's design ([README](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/README.md)):

| | Level 1: machine controller | Level 2: engine ECU |
|---|---|---|
| Your firmware is | the supervisory controller of the machine: it asks the engine for a speed and drives the hoist pump; on the vessel (v0.6), the bridge's remote control; on `power` (v0.7), the power management system of four generator sets | the controller inside the engine: it reads the crank and cam and fires the injectors |
| It talks to the plant through | CAN, J1939: TSC1 to the engine; EEC1, ET1, EFL/P1 and DM1 from it. On the vessel, open-crank's own `OC_ME_*` messages, because J1939 is not how that engine is controlled. On `power`, TSC1 to each set and open-crank's own `OC_EP_*` to and from the switchboard | pins: a 60−2 crank and a cam in, six injector pulses out; plus J1939 to the machine controller |
| Needs | nothing (in memory), `vcan`, or a board and a USB-CAN adapter | nothing (in memory), or a board, the Tang Nano 20K and a USB-CAN adapter |
| Since | open-crank v0.1 (2026-11-21 on a board) | open-crank v0.4.0 (2026-11-28) |

**Level 1 came first** because it needs only a CAN bus, and because the supervisory controllers it serves (energy and power management) are where the learning value is cheapest. **Level 2** needed a signal generator for the pins, which is why open-tick grew an FPGA bridge in v0.4.

## Which program does what

| Program | Repository | Level | What it runs | Bridge |
|---|---|---|---|---|
| `open-crank-run` | open-crank | 1 | a scenario with the reference controller, as fast as possible; `--trace`, `--frames`, `--machine` | in memory |
| `open-crank-accept-loop` | open-crank | 1 | the same, graded by the oracle; `--verdicts` | in memory |
| `open-crank-sil` | open-crank | 1 | the simulated machine, paced by the wall clock; `--cab` (v1.2) leaves the crane's levers and OC_OPERATOR to a node of your own | SocketCAN |
| `open-crank-mc` | open-crank | 1 | the reference controller as a separate process (a DUT on `vcan`); `--claim` on the two-engine machines, `--propulsion` for the reference propulsion controller on `vessel`, `--pms` for the reference PMS on `power` | SocketCAN |
| `open-crank-accept` | open-crank | 1 | the machine plus the oracle, against any DUT on a CAN interface; with `--cab` (v1.2), free operation from your own cab, ended with Ctrl+C | SocketCAN |
| `open-crank-l2-run` | open-crank | 2 | the Level 2 plant with the reference ECU's logic, through a model of the bridge | in memory |
| `open-crank-ecu-check` | open-crank | 2 | the crank at fixed speeds, no plant: where the board's injections land | Tang Nano 20K |
| `open-crank-hil` | open-crank | 2 | the Level 2 closed loop with the ECU on the board | Tang Nano 20K and SocketCAN |
| `otk-flywheel` | open-tick | — | the smallest machine that uses every module of open-tick, with no J1939; `--driver hard` on the Tang | any |
| `otk-hard-probe` | open-tick | — | measures the USB link to the Tang; `wires` checks the harness | Tang Nano 20K |

The board scripts in open-crank's `tools/board/` wrap these:

- `bench.sh`: the whole Level 1 bench check;
- `wirecheck.py`: the Level 2 harness, wire by wire;
- `ecucheck.py` and `hilrun.py`: the Level 2 runs.

They are described in [The bench](components/the-bench.md).

## Where it stands

Each repository's latest release is on the [front page](README.md). What every release added, and what it proved on a board, is told in [History](history/): Level 2 on a board in [chapter 8](history/08-level-2.md), the API and two boards in the loop in [chapter 14](history/14-the-embedded-control-api.md), and MuJoCo's crane against the board and the virtual cab in [chapter 15](history/15-mujoco-and-the-cab.md). What comes next is in each repository's ROADMAP: the NUCLEO-H755ZIT6 (a v1.x), open-rig's engine-angle view, Renode (Track R), and a design for MuJoCo with Level 2, all *(planned)*. See [16. What comes next](history/16-whats-next.md).

## Check yourself

<details markdown="1"><summary>1. Why is open-tick a separate repository from open-crank, and which way does the dependency go?</summary>

Everything around the engine (time, scenarios, grading, bridges) is the same for any machine. It was extracted so that a second machine need not write it again, and open-robots did not. open-crank depends on open-tick, pinned as a submodule. open-tick never includes an application header, and CI checks it (`tools/check_deps.sh`).
</details>

<details markdown="1"><summary>2. What is the difference between Level 1 and Level 2, in one sentence each?</summary>

At Level 1 your firmware is the machine's controller and talks to the simulated engine over CAN (J1939). At Level 2 your firmware is the engine's own ECU: it reads crank and cam edges and fires injectors on its pins.
</details>

<details markdown="1"><summary>3. Does open-rig need open-tick's code to show a run?</summary>

No. It reads only the file formats that open-tick documents (trace, verdicts, frame log) and a DBC. That is why a format change in open-tick is a contract change.
</details>

<details markdown="1"><summary>4. A board passes a scenario. What did the oracle look at to decide?</summary>

Only what the board sent: its CAN frames (and at Level 2 its injector pulses), timed from the scenario's events. Never its internal state or its source code.
</details>

<details markdown="1"><summary>5. open-crane computes the crane's mechanics. Why does open-crank still compute the pump, the flow sharing and relief?</summary>

Because those are the machine's hydraulics, which load the engine and which the controller under test commands. open-crank keeps them in its own C, next to the engine, and sends MuJoCo only a speed target and a force limit per movement. The 3D engine takes only the mechanics, which it computes best, and the controller and its embedded API do not change.
</details>

**Sources:** open-tick [VISION.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/VISION.md) §1–§3; open-crank [README.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/README.md) and [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/ARCHITECTURE.md) §2–§4.7; the website's "How it started"; open-crank #55 (v0.4.0), #61 (v0.5.0), #70 (v0.6.0), #78 (v0.7.0), its [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/CHANGELOG.md) (v0.6.0, v0.7.0) and [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/ROADMAP.md) (v0.8 to v1.0); its [CHANGELOG.md at v1.0.0](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/CHANGELOG.md) (v0.8.0 to v1.0.0) and [at v1.1.1](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.1.1/CHANGELOG.md) (v1.1.0, v1.1.1), its [ROADMAP.md at v1.1.1](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.1.1/ROADMAP.md) (Beyond 1.0); open-crane [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.3.0/ROADMAP.md) and [docs/cosim.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.3.0/docs/cosim.md).
