# Demos

What Open Heavy Machinery does, shown rather than told. The demos are a ladder. Each rung needs a little more than the one before, so start at the top and stop where your desk does:

| Rung | You need | Demo | Time measured here |
|---|---|---|---|
| 1 | a browser | [A run, replayed in open-rig](#1-a-run-replayed-in-open-rig) | about 2 s to load |
| 2 | Linux with a display, Python 3.10–3.12 | [Drive the MuJoCo crane](#2a-drive-the-mujoco-crane) | under a minute from `git clone` |
| 2 | Linux, a C compiler, CMake, Python 3.10–3.14 | [The engine and its controller, in memory](#2b-the-engine-and-its-controller-in-memory) | about 35 s from `git clone` |
| 3 | 2b, and `vcan` | [The controller as its own process, on a virtual bus](#3a-the-controller-as-its-own-process-on-a-virtual-bus) | 25 s, after 2b |
| 3 | 2a and 2b, and `vcan` | [Operate the crane from a cab in the browser](#3b-operate-the-crane-from-a-cab-in-the-browser) | as long as you like, after 2a and 2b |
| 4 | a NUCLEO-G431KB, a transceiver, a USB-CAN adapter | [The controller on a real board](#4-the-controller-on-a-real-board) | *(not measured here)* |
| 5 | rung 4, and a Tang Nano 20K | [Your firmware as the engine's own ECU](#5-your-firmware-as-the-engines-own-ecu) | *(not measured here)* |

**How the times were measured.** Rungs 1 to 3 were run on 2026-12-09, on a Linux laptop with 22 threads and a home connection, from fresh clones and an empty cache, following each repository's own steps. Downloads are part of the times. Rungs 4 and 5 need hardware this run did not have; their times are the repositories' own figures, marked *(not measured here)*.

**The steps live in the repositories.** Each demo links to the procedure in the repository that owns it, at a tagged version: open-rig `v0.5`, open-crane `v0.4.1`, open-crank `v1.3.0`. This page says what you will see and what to expect, and does not copy the commands. Where a repository and this page disagree, the repository is right.

## 1. A run, replayed in open-rig

**What you see.** A run of open-crank's engine and its controller, in your browser: the engine's speed, fuel, torque and the controller's state on one time axis, the acceptance oracle's verdict on each criterion, every CAN frame of the run decoded with J1939, and a cab's instrument cluster replaying what the bus said.

**You need** a browser. Nothing is installed, and no file leaves your computer.

**Steps.** Open [open-rig on GitHub Pages](https://open-heavy-machinery.github.io/open-rig/) and press an example button: *hoist step, with its bus and cluster (open-crank)* shows the most. The others show a corrupted speed command on the bus, two engine faults with their lamps, and a crane's four movements drawn as a chain of joints. The viewer's controls are in its [README, "Use it"](https://github.com/Open-Heavy-Machinery/open-rig/blob/v0.5/README.md#use-it).

**Expected.** The cards read *hoist_step.csv · 2500 rows · 26 columns*, *8 criteria · all PASS* and *8849 frames · bus_clock=sim*. The page loaded in 0.55 s, and the whole example with its frame log (600 KB) in about 2 s.

## 2a. Drive the MuJoCo crane

**What you see.** A 6-axle mobile crane in [MuJoCo](https://mujoco.org), a physics engine: drive it, set it up on its outriggers, slew, luff, telescope and hoist, and lift a container. Its load moment indicator stops a movement before the crane tips. Press **P** for the automatic pick-and-place.

**You need** Linux with a display and CPython 3.10 to 3.12. The installer puts MuJoCo 3.17.0 and its packages in `~/.cache/open-crane`, pinned by SHA-256, without sudo.

**Steps.** open-crane's [README, "Quick start"](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/README.md#quick-start).

**Expected.** A window with the crane on its outriggers, the keys on the left and the indicator's readings on the right (load moment, radius, boom, hook height). Measured: `git clone` 10 s, `tools/install.sh` 21 s with every download, and the window up in about 5 s.

## 2b. The engine and its controller, in memory

**What you see.** open-crank's heavy-duty diesel, its simulated engine ECU, the hydraulic pump's load and the reference machine controller, closed loop over an in-memory CAN bus, as fast as the CPU allows. A 25 s scenario: start, take speed control, hold 1500 rpm through a hoist load step.

**You need** a C compiler, CMake 3.20 or newer and Python 3.10 to 3.14 (the profile compiler's, installed into `~/.cache` by open-tick's installer).

**Steps.** open-crank's [README, "Building"](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/README.md#building), then ["Running without a CAN bus"](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/README.md#running-without-a-can-bus). Add `--trace hoist.csv` to keep the run, and open it in open-rig (rung 1) with open-crank's `viewer.json`.

**Expected.** One line per second, ending `rpm 1500.0 | fuel 8.8 % | load 1.5 Nm | ECU RUNNING | MC RUN`; `hoist.csv` has 2501 lines. Measured: `git clone --recursive` 17 s, the profile installer 4 s, the build about 7 s as written (1.4 s with `-j`), `ctest` 6 s (224 of 224), and the run 10 ms.

## 3a. The controller as its own process, on a virtual bus

**What you see.** The same run, in real time, with the controller and the simulated machine as two programs that only talk over a Linux virtual CAN bus, `vcan0`. Watch the frames with `candump`: this is the path a real controller board takes.

**You need** 2b's build, Linux with the `vcan` module and `can-utils`.

**Steps.** open-crank's [README, "Running on a virtual CAN bus"](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/README.md#running-on-a-virtual-can-bus).

**Expected.** The controller prints `WAIT_ENGINE -> RUN` at 1.79 s and holds 1500 rpm. Measured: 25.0 s, 8934 frames on `vcan0`, 0 late steps. Two more things:

- `open-crank-sil` keeps running after the scenario's end, until Ctrl+C or with `--stop-at-end`: open-crank's [guide, under "Running on a virtual CAN bus"](https://github.com/Open-Heavy-Machinery/open-crank/blob/7d83ef93545788b76d462e5c9c6039c4fbf3e1f3/docs/guide.md#running-on-a-virtual-can-bus).
- Without sudo, `unshare -rn` gives a private network namespace in which the `ip link` commands work. That is how this page's runs were made: the `vcan` module must already be loaded.

## 3b. Operate the crane from a cab in the browser

**What you see.** open-crank's crane, its mechanics computed by the MuJoCo crane of 2a in lockstep, operated by you from a cab page in your browser: two 4-way levers, the hand throttle, and the instruments a cab shows, all read from the bus (engine speed, coolant, oil pressure, the lamps, the load moment limiter's bar and buzzer). Hold boom down to reach the limiter: its pre-warning from 90 %, the cut at 100 %, held until you let go of the lever. open-crank's oracle grades the run while you drive.

**You need** 2a and 2b, side by side (`../open-crank` next to open-crane), `vcan`, a browser and four terminals.

**Steps.** open-crane's [README, "With open-crank: the virtual cab"](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/README.md#with-open-crank-the-virtual-cab), steps 1 to 8. What each part of the page means is in its [docs/cab.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/cab.md).

**Expected.** The 3D view starts still and moves at step 6. The engine starts at 0.5 s, and the page fills in. Ctrl+C in the run's terminal prints one verdict per criterion. Measured, with a script holding boom down through the page's own interface instead of a person: the limiter's utilisation reached 95 %, with its warning on, and the run passed 15 of 15 criteria with 0 late steps.

## 4. The controller on a real board

**What you see.** The reference machine controller on an STM32G431 board, on a real CAN bus, against the simulated engine and machine on your PC.

**You need** a NUCLEO-G431KB, an MCP2562FD transceiver and a CANable 2.0-compatible USB-CAN adapter, wired as in open-crank's [platforms/stm32g4/README.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/platforms/stm32g4/README.md#hardware), and a Debian or Ubuntu PC.

**Steps.**

- **The bench check:** open-crank's [README, "Run the demo on a real board"](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/README.md#run-the-demo-on-a-real-board). `bench.sh` builds the firmware, measures the bus round trip, plays every scenario on the board, and ends with **BENCH OK** and a `report.md`. About 5 minutes, by the repository's figure *(not measured here)*.
- **The crane from the cab, with the board as its controller:** rung 3b with the board in place of `open-crank-mc`, following open-crane's [docs/cab.md, "On the board"](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/cab.md#on-the-board).

**Expected.** On the maintainer's bench, with open-crank v1.3.0 on the board, a 309 s run passed 15 of 15 criteria with no late step, and no movement that the limiter's cut had stopped moved again while its lever was held ([the measurements](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/measurements/2026-12-08-demo-v130-board/README.md)).

**Video.** [A screencast of the recorded run](https://www.youtube.com/watch?v=a6gB-WKpvJY), unlisted. That run passed every criterion but counts as INVALID, because one step was late while the screen was being recorded (same measurements).

## 5. Your firmware as the engine's own ECU

**What you see.** Level 2: the board is now the controller inside the engine. It reads the crankshaft's 60−2 tooth wheel and the camshaft's pulse from the pins, and fires six injectors at the right crank angle. open-tick's bridge on a Tang Nano 20K turns the simulated engine into those signals and captures every injection, one step per millisecond.

**You need** rung 4's bench, a Sipeed Tang Nano 20K, and nine jumper wires with a series resistor each, as in open-crank's [WIRING-L2.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/platforms/stm32g4/WIRING-L2.md). The FPGA tools install into `~/.cache`, without sudo.

**Steps.** open-crank's [README, "Level 2: your firmware as the engine ECU"](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/README.md#level-2-your-firmware-as-the-engine-ecu), "On the pins, with a board". The same section runs Level 2 in memory first, with no hardware.

**Expected.** By the repository's figures *(not measured here)*: the wire check about 15 s, the ECU at fixed speeds about 4 minutes, the closed loop about 4 minutes. On the reference bench, every scenario passed every criterion, and the start of injection landed within 0.03° of its angle ([the measurements](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/docs/measurements/2026-11-28-hil/)).

**Sources:** open-rig [README.md](https://github.com/Open-Heavy-Machinery/open-rig/blob/v0.5/README.md); open-crane [README.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/README.md) and [docs/cab.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/cab.md); open-crank [README.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/README.md); the runs of rungs 1 to 3 made for this page on 2026-12-09.
