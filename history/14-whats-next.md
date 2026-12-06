# 14. What comes next *(planned)*

**Before:** [13. The crane's kinematics](13-the-cranes-kinematics.md). Everything on this page is *(planned)*. It comes only from the repositories' public ROADMAPs, open-crank's at `v0.9.0` with v1.0 as specified after it in [#88](https://github.com/Open-Heavy-Machinery/open-crank/pull/88), and open-tick's at `v0.5.0`. They say what a milestone must prove, not when. None of it is built.

## Where the milestones lead

open-crank's ROADMAP defines **v1.0**: your firmware at Level 1 and at Level 2 in the loop at once, one governing the other over J1939 on CAN. It runs through an embedded control API that open-crank exposes, documents and keeps stable from 1.0.0, with open-tick as the runtime. The kinematic views come with it, and the marine plant and its PMS are the proof that the architecture carries to other machines. The milestones before it each add one piece of that.

| Milestone | What it adds | What it proves |
|---|---|---|
| **open-crank v1.0:** the embedded control API | everything above together, through an API that open-crank documents and keeps stable. The machine controller runs as firmware on a second board on the bus; v0.8 and v0.9 ran it on the host. On the reference bench that board is a **second NUCLEO-G431KB**, governing the first one's engine ECU through the Tang Nano 20K: the maintainer chose it when the bench was wired, over the NUCLEO-H755ZIT6 that [#84](https://github.com/Open-Heavy-Machinery/open-crank/pull/84) had put first, because it reuses the board platform and tools. The H755 becomes a later v1.x. The API is the codec headers and the call pattern of the reference units (`init`, `handle_frame`, `step`, their frames and default parameters), with a version header, `docs/api.md`, an example built for the Cortex-M4F against the installed headers alone, and a CI check against a snapshot of 1.0.0. Before the contract freezes the bus's meaning, the reference ECU reports torque as J1939 defines it (F-99), and on the crane the pump eases down at a release (F-102) ([#88](https://github.com/Open-Heavy-Machinery/open-crank/pull/88)) | that your firmware runs at both levels at once through a documented interface, not through the project's internals |
| **Track R:** Renode | the board's firmware run in an emulator, in lockstep with the simulation, in CI. open-tick owns the virtual-time driver; open-crank the G4 platform description | firmware in the loop **without a board**. The risk is named: Renode has no STM32G4 platform, and its FDCAN model is only assumed to match |
| **open-robots** | DC motors, encoders, an IMU, on a Raspberry Pi Pico bridge; no J1939 | that open-tick is not a diesel in disguise. Nothing is versioned until it starts |

**Beyond 1.0,** with no dates:

- **coupling with external 3D engines, in two phases:** first visual only, one way; then co-simulation, MuJoCo first, whose physics returns to the plant through the load port (v0.7);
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
- v1.0's API was designed only after both levels and three machines had run through the `portable/` libraries, so the contract names what they actually share. Two known differences go in before it freezes, because changing a meaning after 1.0.0 would be a major version.

## The open threads

These are documented as known limits, open findings or unverified values in the public CHANGELOGs and documents, not scheduled. From v0.4.0, all still open at v0.9.0:

- **The BL616's USB resets** during long hard runs. Cause unknown; a powered hub is the next thing to try.
- **`degraded` runs at 1 ms steps,** from late wake-ups of the sender. A real-time scheduling policy (`SCHED_FIFO`) or H = 20 have been proposed.
- **The clock mapping's bound under full CPU load,** measured once far above the quiet figure.
- **The analog channels:** two wired on the reference bench and none measured. Then coolant and oil pressure from the ADC into the ECU's ET1 and EFL/P1.
- **A tooth fault on the bridge,** so that `crank_tooth_lost` can run on the board.
- **Improvements deferred on purpose,** each needing the maintainer's yes:
  - an FT232H link, which would remove most of the dead time and make per-cylinder dynamics faithful;
  - a crystal on the NUCLEO, which needs soldering.

From v0.5.0:

- **Whether a real crane's two engines share one J1939 segment:** unverified. The bench models one segment either way.
- **J1939-81 values no public source settles:** whether addresses 0–127 may transmit at once, the controller's function code, and a manufacturer code assigned to no one. They are marked unverified in open-crank's [bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/docs/bus-interface.md#address-claiming-j1939-81).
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

- **A limit cycle at low speed in the Level 2 loop** (F-101): the reference ECU's governor and the bridge's 30-step delay oscillate at 750 rpm under the pump's full load. The controller's work speed keeps the lever steps away from it. It stays a limit in v1.0, written in its `docs/api.md`; a governor that knows the delay is left for a v1.x.
- **The power cap never binds on `single`;** only a unit test makes it act.
- **The ECUs' torque reporting differs** (F-99). v1.0 takes the simulated ECU's meaning, J1939's: the reference ECU gets a reference torque and a full-load curve *(planned)*.
- **The controller's timing on the host:** its TSC1 reached the board's bus every 10.00 ms at p50, 12.75 ms at most, on a desktop kernel (12.96 ms at most in v0.9).

From v0.9.0:

- **The overshoot at a release** (F-102): with 60 t released at 1900 rpm, engine A comes within 20–53 rpm of the controller's overspeed fault. The maintainer approved easing the pump down at a release, on `crane` only; it is v1.0's first task, with a target of 2200 rpm at most in memory, in the Level 2 loop and on the board *(planned)*.
- **The power cap does not bind on `crane` either:** the engine's steady full-load torque is above the crane pump's at relief.
- **SR-38, SR-39 and SR-41 are graded at Level 1 only:** Level 2's table of observables has three free slots of open-tick's 16.
- **The crane is coarse on purpose:** one largest moment and one largest load per boom length, and no hook sway, boom deflection, outriggers or tipping model. Those are the 3D engine's, after v1.0.
- **Whether a real crane's two engines share one J1939 segment** is still unverified, as in v0.5.

## Check yourself

<details markdown="1"><summary>1. What does v1.0 add to what v0.8 already ran?</summary>

v0.8 and v0.9 ran both devices under test in one loop, with the controller as a process on the host. v1.0 puts the controller on a second board, so its timing, its CAN path, its watchdog and its port are tested too, and it does so through an API that open-crank documents rather than its internals.
</details>

<details markdown="1"><summary>2. v0.9 is done. What did it leave for v1.0?</summary>

The controller as firmware on a second board, and the API it would run through. v0.9 built the crane's motion and the kinematic view that v1.0's goal names, and it ran the crane's controller on the host, as v0.8 did. Also left: the engine ECUs' different torque reporting (F-99), which v1.0 fixes before the API freezes, the overshoot at a release (F-102), which v1.0 eases on the crane, and the limit cycle at low speed in the Level 2 loop (F-101), which stays a limit.
</details>

<details markdown="1"><summary>3. Why was the load port written in v0.7 if nothing external uses it until after v1.0?</summary>

The electrical plant was the first load to return a torque to several engines from their states, the shape a co-simulator will have. Writing the contract with three loads behind it, in deterministic C, tested it on real cases. What an external engine would still need is written down as *(planned)*.
</details>

<details markdown="1"><summary>4. What would an FT232H link change, and why is it not done?</summary>

It would remove the BL616's 6 ms forwarding cycle, so most of the dead time, making per-cylinder dynamics faithful. It is new hardware, and the rule is no extra hardware unless a limit justifies it. Mean-speed control, which Level 2 needs, is already faithful.
</details>

<details markdown="1"><summary>5. Which open-tick milestone does open-crank's next one pull?</summary>

None is named. open-tick's ROADMAP lists what each open-crank milestone pulls, and after v0.5 (profiles) only Track R pulls something (the Renode virtual-time driver). open-crank v0.6 to v0.9 needed nothing new from open-tick: v0.9's crane table filled the oracle's 16 observables without passing them. By the pull rule open-tick builds nothing for v1.0 until v1.0 needs it.
</details>

**Sources:** open-crank [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/ROADMAP.md) (v0.9 status, v1.0, Track R, Beyond 1.0, Backlog), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/CHANGELOG.md) (v0.7.0, v0.8.0, v0.9.0), [docs/safety.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/docs/safety.md) (known limits), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/ARCHITECTURE.md) §4.6, §7 (D20), §9–§10; open-tick [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/ROADMAP.md) (Track R, "Relation to open-crank's roadmap", "When a sibling starts"), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/CHANGELOG.md) (known limits), [docs/bridge-protocol.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/docs/bridge-protocol.md) ("Still open"); open-crank [#82](https://github.com/Open-Heavy-Machinery/open-crank/pull/82) (v0.8 built; F-101), [#84](https://github.com/Open-Heavy-Machinery/open-crank/pull/84) (v1.0's Level 1 board, after `v0.8.0`), [#88](https://github.com/Open-Heavy-Machinery/open-crank/pull/88) (v1.0 specified: the second G431KB, the API, F-99 and F-102); the project's decision log (the v0.7 design: v1.0 and the order to it), 2026-12-05.
