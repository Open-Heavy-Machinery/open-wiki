# 16. What comes next *(planned)*

**Before:** [15. MuJoCo and the cab](15-mujoco-and-the-cab.md). Everything on this page is *(planned)*. What was built after v1.0, the coupling with MuJoCo and the demo's first pieces, is told in chapter 15. It comes only from the repositories' public ROADMAPs, open-crank's at `v1.0.0`, open-tick's at `v0.5.0` and open-rig's at `v0.5`; for open-robots, its own at `v0.1.0`; for "Beyond 1.0", open-crank's at `044db1a` and open-crane's at `v0.1.0`; for what is left of the coupling, open-crane's ROADMAP at `v0.4.0` and its measurements at `v0.3.0`. They say what a milestone must prove, not when. None of it is built.

## Where the milestones lead

open-crank **v1.0** is done (chapter 14): your firmware at Level 1 and at Level 2 in the loop at once, one governing the other over J1939 on CAN, through an embedded control API that open-crank keeps stable from 1.0.0. What the ROADMAPs name after it:

| Milestone | What it adds | What it proves |
|---|---|---|
| **open-crank v1.x:** the NUCLEO-H755ZIT6 | the controller on the Cortex-M7, with the M4 asleep. Its port needs the board's direct SMPS supply configured by the firmware, or the board locks up; FDCAN1 on PD0 and PD1; and the no-`double` check kept on a Cortex-M4F build, because the M7's FPU does double precision in hardware | that the API carries to a second microcontroller family, not only to a second board of the same part |
| **open-rig: the engine-angle view** *(not numbered)* | crank, cam and the six injection pulses over 720°, for an ECU at Level 1 or Level 2. First to decide: in which file the Level 2 captures reach open-rig. The family's v1.0 shows the machine's views together, and this one is still missing | what an ECU at Level 2 does within one engine cycle, drawn from the run |
| **Track R:** Renode | the board's firmware run in an emulator, in lockstep with the simulation, in CI. open-tick owns the virtual-time driver; open-crank the G4 platform description | firmware in the loop **without a board**. The risk is named: Renode has no STM32G4 platform, and its FDCAN model is only assumed to match |
| **open-robots, after [`v0.1.0`](https://github.com/Open-Heavy-Machinery/open-robots/releases/tag/v0.1.0)** (2026-12-25, a mecanum base in MuJoCo commanded over CAN) | sensors first, then Gazebo, and later motors on PWM and direction with encoders, on a Raspberry Pi Pico or the FPGA ([its ROADMAP](https://github.com/Open-Heavy-Machinery/open-robots/blob/v0.1.0/ROADMAP.md)) | that a controller can be tested against a device that is wrong, late or silent. That open-tick is not a diesel in disguise, `v0.1.0` already showed: it needed no change there |

**Beyond 1.0,** with no dates:

- **coupling with external 3D engines,** in [open-crane](https://github.com/Open-Heavy-Machinery/open-crane), the family's MuJoCo crane. Its two phases, the puppet view and the co-simulation on the Level 1 board, are done, and so are the demo's first pieces, the cab and free operation ([chapter 15](15-mujoco-and-the-cab.md)). What is left:
  - **Level 2 with MuJoCo, a design of its own:** the board as the engine ECU, in the Tang Nano 20K's 1 ms hard loop, with the crane in MuJoCo. The co-simulation left three questions for it: **the step**, since the worst lateness measured (2.9 ms) is more than a 1 ms step, so a Python peer cannot run in lockstep inside that loop; **decoupling**, since a 10 ms crane beside the 1 ms loop gives up lockstep and its determinism, so what the engine's plant sees of the crane, and when, must be stated; and **the budget**, the peer's share of open-tick's and its `degraded` behaviour. Nothing decides them yet;
  - **the LTM 1400-6.1's published specifications,** as open-crane v0.5;
  - **deferred, not dropped** (the maintainer): a browser view with primitive shapes in open-rig, and a live bridge from open-tick, both after (a) (2026-12-07); the carrier on its outriggers, with contact and tipping, possible after open-crane v0.3;
- **simulated engines whose signals the bridge reproduces and reconfigures,** from the machine's profile;
- **3D machines in separate repositories,** such as a generic crane in Gazebo or O3DE with ROS 2;
- **telematics,** a device under test that listens to the bus and reports, in the backlog.

All of it under one rule: every signal has exactly one owner, simulated or real.

**Why this order.** Every milestone answers one question the previous ones could not:

- the pull rule keeps open-tick from growing ahead of a real need;
- two engines on one bus (v0.5) came before a different engine (v0.6), because generalising the bench is cheaper than generalising the plant;
- the plant interface was written only once the second plant existed (v0.6), from what the two actually share;
- the load port was written with the first load on several engines (v0.7), before anything external has to meet it;
- both levels went into one loop (v0.8) with the controller on the host first, so the governing logic was proven before a second board adds its own timing and port;
- the crane's motion (v0.9) came before v1.0, so the kinematic views v1.0 promises exist, and the controller met several movements on one pump before it goes to a board;
- v1.0's API was designed only after both levels and three machines had run through the `portable/` libraries, so the contract names what they actually share. Two known differences went in before it froze (F-99, F-102), because changing a meaning after 1.0.0 would be a major version;
- the second board was a second G431KB, not the H755, so v1.0's work went into the API and the two-board loop; a new microcontroller family comes after the contract, and tests it.

## The open threads

These are documented as known limits, open findings or unverified values in the public CHANGELOGs and documents, not scheduled. From v0.4.0, all still open at v1.0.0:

- **The BL616's USB resets** during long hard runs. Cause unknown; a powered hub is the next thing to try. During v1.0's board runs the Tang's link failed 319 times in about three hours, and held after the harness and the Tang were reseated; which contact it was is not known either.
- **`degraded` runs at 1 ms steps,** from late wake-ups of the sender. A real-time scheduling policy (`SCHED_FIFO`) or H = 20 have been proposed.
- **The clock mapping's bound under full CPU load,** measured once far above the quiet figure.
- **The analog channels:** two wired on the reference bench and none measured; their filter on the breadboard was disconnected for v1.0's runs and waits to be built and checked on a soldered board. Then coolant and oil pressure from the ADC into the ECU's ET1 and EFL/P1.
- **A tooth fault on the bridge,** so that `crank_tooth_lost` can run on the board.
- **Improvements deferred on purpose,** each needing the maintainer's yes:
  - an FT232H link, which would remove most of the dead time and make per-cylinder dynamics faithful;
  - a crystal on the NUCLEO, which needs soldering.

From v0.5.0:

- **Whether a real crane's two engines share one J1939 segment:** unverified. The bench models one segment either way.
- **J1939-81 values no public source settles:** whether addresses 0–127 may transmit at once, the controller's function code, and a manufacturer code assigned to no one. They are marked unverified in open-crank's [bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/bus-interface.md#address-claiming-j1939-81).
- **Arbitrary-address-capable nodes, two engines at Level 2, and a controller that commands both engines** were left out of v0.5 on purpose.

From v0.6.0:

- **No ship speed:** a crash stop sees no hull momentum.
- **The propeller is an Estimate** of the SHUREI II's, and the engine's Mark is not given: no public source read gives either.
- **The two-stroke is Level 1 only.** Its Level 2 would need more timed channels than the bridge's six captures.
- **A controllable-pitch propeller** is out of scope.
- **Two reactions on the board differ from memory by 70 ms** (F-86), within their criteria; why those two was not traced.
- **A contract for engines added from outside the repository** stays deferred: the plant interface is a closed set of kinds (ARCHITECTURE §9).

From v0.7.0:

- **Active power only:** the voltage regulators are ideal, and reactive power is out.
- **One bus:** no bus-tie, no shore connection, no emergency generator.
- **A shaft generator** is a milestone of its own, later: it would put the two-stroke and four-stroke kinds on one machine.
- **No protection for a set that cannot hold the bus:** a set stalled by an overload keeps its breaker closed.
- **A FAILED set stays out of service** until the PMS restarts: there is no reset for it on the bus.
- **The sets' and the PMS's figures** are Estimates and Choices: no source read gives a PMS's numbers or the ship's bus frequency.
- **The synchronising reactions vary** by seconds between runs, in memory and on the board alike; why was not traced.

From v0.8.0:

- **A limit cycle at low speed in the Level 2 loop** (F-101): the reference ECU's governor and the bridge's 30-step delay oscillate at 750 rpm under the pump's full load. The controller's work speed keeps the lever steps away from it. It stayed a limit in v1.0, written in its `docs/api.md`; a governor that knows the delay is left for a v1.x.
- **The power cap never binds on `single`;** only a unit test makes it act.
- **The controller's timing:** from the host its TSC1 reached the board's bus every 10.00 ms at p50, 12.75 ms at most, on a desktop kernel (12.96 ms at most in v0.9). From the Level 1 board in v1.0 the p99 was about 0.3 ms higher (10.30–10.54 ms) and the worst 12.72 ms; why, not measured apart.

From v0.9.0:

- **The power cap does not bind on `crane` either:** the engine's steady full-load torque is above the crane pump's at relief.
- **SR-38, SR-39 and SR-41 are graded at Level 1 only:** Level 2's table of observables has three free slots of open-tick's 16.
- **The crane is coarse on purpose:** one largest moment and one largest load per boom length, and no hook sway, boom deflection, outriggers or tipping model. Those are the 3D engine's, after v1.0.
- **Whether a real crane's two engines share one J1939 segment** is still unverified, as in v0.5.

From v1.0.0:

- **The STM32CubeIDE variant of the controller** has neither the transmit queue nor the serial lines, as it has no watchdog.
- **SR-41 is bounded in time:** a spool may exceed its lever for 1.1 s after a release, while it eases down (Z3).

From v1.1.0 and open-crane v0.2.0 and v0.3.0:

- **A swinging load hides about 2 % from the limiter** that reads the luffing cylinder, and stopping the boom raises its reading to 117–118 % (F-138). Recorded for SR-38; the controller is not changed in v1.1.
- **The MuJoCo crane is rigid and its carrier fixed:** no deflection, outriggers or tipping. Its actuators' gains are a choice for stability at 2 ms, not a hydraulic model, and its brake valve's 1.5 is an estimate.
- **Determinism across machines** is measured on x86_64 only.
- **The view's frame rate** on the same display was 88 to 100 fps in v0.3's first series and 115 to 134 in its second; the difference is not explained.

## Check yourself

<details markdown="1"><summary>1. v1.0 is done. Why is the H755 a v1.x and not part of it?</summary>

The maintainer chose a second G431KB for v1.0's Level 1 board when the bench was wired, because it reuses the board platform and tools: v1.0's work went into the API and the two-board loop rather than a port. The H755 is a different microcontroller family, with its own supply and pins, so it tests the API from outside the first board's platform, after the contract exists.
</details>

<details markdown="1"><summary>2. Which known limits did v1.0 close, and which did it leave?</summary>

It closed the engine ECUs' different torque reporting (F-99), the overshoot at a release (F-102) and the bench's two identical boards (F-105). It left the limit cycle at low speed in the Level 2 loop (F-101), written in `docs/api.md`, the CubeIDE variant without the queue, the analog filter not yet built, and the cause of the Tang's disconnects.
</details>

<details markdown="1"><summary>3. Why was the load port written in v0.7 if nothing external uses it until after v1.0?</summary>

The electrical plant was the first load to return a torque to several engines from their states, the shape a co-simulator will have. Writing the contract with three loads behind it, in deterministic C, tested it on real cases. What an external engine would still need is written down as *(planned)*.
</details>

<details markdown="1"><summary>4. What would an FT232H link change, and why is it not done?</summary>

It would remove the BL616's 6 ms forwarding cycle, so most of the dead time, making per-cylinder dynamics faithful. It is new hardware, and the rule is no extra hardware unless a limit justifies it. Mean-speed control, which Level 2 needs, is already faithful.
</details>

<details markdown="1"><summary>5. Did open-crank v1.0 pull anything from open-tick?</summary>

No. open-tick's ROADMAP lists what each open-crank milestone pulls, and after v0.5 (profiles) only Track R pulled something (the Renode virtual-time driver) until phase (b)'s design, in which open-crank v1.1 pulls v0.6, the lockstep co-simulation link (released as `v0.6.0`). v1.0 was built on open-tick v0.5.0 unchanged: its new criteria read engine speed, which both oracle tables already observe, so the 16 observables per table did not bind.
</details>

**Sources:** open-crank [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/ROADMAP.md) (v1.0 status and "Not in scope", Track R, Backlog) and [at `044db1a`](https://github.com/Open-Heavy-Machinery/open-crank/blob/044db1adc314ca38025d6862f8d1ec04db4ef5e3/ROADMAP.md) (Beyond 1.0, [#91](https://github.com/Open-Heavy-Machinery/open-crank/pull/91)); open-crane [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.1.0/ROADMAP.md) (v0.1); phase (b): open-crank [ROADMAP.md at `2d29658`](https://github.com/Open-Heavy-Machinery/open-crank/blob/2d29658019ab798585769aa3b61b13cb1ad12c82/ROADMAP.md) (v1.1, [#92](https://github.com/Open-Heavy-Machinery/open-crank/pull/92)), open-tick [ROADMAP.md at `54c2e92`](https://github.com/Open-Heavy-Machinery/open-tick/blob/54c2e92eef3e59deafec278cc82d053b612821d6/ROADMAP.md) (v0.6, [#36](https://github.com/Open-Heavy-Machinery/open-tick/pull/36)) and open-crane [ROADMAP.md at `ad0b1db`](https://github.com/Open-Heavy-Machinery/open-crane/blob/ad0b1dbc0d85ae69af7d10793c27d01c7248e2a4/ROADMAP.md) (phase (b), v0.2 to v0.4, [#5](https://github.com/Open-Heavy-Machinery/open-crane/pull/5)); open-tick its [`v0.6.0` release](https://github.com/Open-Heavy-Machinery/open-tick/releases/tag/v0.6.0) ([#37](https://github.com/Open-Heavy-Machinery/open-tick/pull/37), [#38](https://github.com/Open-Heavy-Machinery/open-tick/pull/38)); open-crane its [`v0.1.0` release](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.1.0) and [docs/measurements/2026-12-07-board-view/](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.1.0/docs/measurements/2026-12-07-board-view/README.md); phase (b) done: open-crane [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.3.0/ROADMAP.md) (v0.2, v0.3), [docs/cosim.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.3.0/docs/cosim.md) (limits), [docs/measurements/2026-12-08-board-cosim/](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.3.0/docs/measurements/2026-12-08-board-cosim/README.md) ("What Level 2 will have to resolve"), its `v0.2.0` and `v0.3.0` releases; open-crank [CHANGELOG.md at `v1.1.1`](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.1.1/CHANGELOG.md) (v1.1.0, v1.1.1); free operation: open-crank [ROADMAP.md at `v1.2.0`](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.2.0/ROADMAP.md) (v1.2) and its `v1.2.0` release; the virtual cab: open-crane [ROADMAP.md at `v0.4.0`](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.0/ROADMAP.md) (v0.4, v0.5), [docs/cab.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.0/docs/cab.md) and its `v0.4.0` release and [docs/acceptance.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.1.1/docs/acceptance.md) ("The crane with MuJoCo"); [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/CHANGELOG.md) (v0.7.0 to v1.0.0), [docs/safety.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/safety.md) (known limits), [docs/api.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/api.md), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/ARCHITECTURE.md) §4.6, §7 (D20, D21), §9–§10, [docs/measurements/2026-12-06-v10-two-boards/](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/measurements/2026-12-06-v10-two-boards/README.md); open-tick [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/ROADMAP.md) (Track R, "Relation to open-crank's roadmap", "When a sibling starts"), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/CHANGELOG.md) (known limits), [docs/bridge-protocol.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/docs/bridge-protocol.md) ("Still open"); open-rig [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-rig/blob/v0.5/ROADMAP.md) ("Toward the family's v1.0"); open-crank [#82](https://github.com/Open-Heavy-Machinery/open-crank/pull/82) (v0.8 built; F-101), [#88](https://github.com/Open-Heavy-Machinery/open-crank/pull/88) (v1.0 specified), [#89](https://github.com/Open-Heavy-Machinery/open-crank/pull/89) (v1.0 built); the project's decision log (the v1.0 design), 2026-12-06.
