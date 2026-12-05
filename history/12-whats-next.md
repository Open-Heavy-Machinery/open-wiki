# 12. What comes next *(planned)*

**Before:** [11. A ship's power plant](11-a-ships-power-plant.md). Everything on this page is *(planned)*. It comes only from the repositories' public ROADMAPs, open-crank's at `v0.7.0` and open-tick's at `v0.5.0`, which say what a milestone must prove, not when. None of it is built.

## Where the milestones lead

open-crank's ROADMAP defines **v1.0**: your firmware at Level 1 and at Level 2 in the loop at once, one governing the other over J1939 on CAN. It runs through an embedded control API that open-crank exposes and documents, with open-tick as the runtime. The kinematic views come with it, and the marine plant and its PMS are the proof that the architecture carries to other machines. The milestones before it each add one piece of that.

| Milestone | What it adds | What it proves |
|---|---|---|
| **open-crank v0.8:** Level 1 governs Level 2 | your machine controller sends TSC1 to your engine-ECU firmware, which runs the `d936la6` from the crank and cam signals of open-tick's Tang Nano 20K bridge. Anti-stall in the reference controller, on the engine speed: the pump command's limit falls when speed falls short of the request, under a power cap and a rate limit | that both devices under test work in one loop. Until now each level was tested with the other side simulated. The controller runs on the host as its own process on the CAN bus; the controller on a second board is v1.0's |
| **open-crank v0.9:** the crane's kinematics | a kinematic model of the crane in the C plant (boom, slew, hook), as a load behind the load port, drawn by open-rig beside the cluster and the engine-angle view. No manufacturer meshes | that the machine moves, and that its motion enters the plant through the same load port as the pump, the propeller and the electrical plant |
| **open-crank v1.0:** the embedded control API | everything above together, through an API that open-crank documents. What that API is (today: the `portable/` libraries and `docs/porting.md`) is v1.0's own design | that your firmware runs at both levels at once through a documented interface, not through the project's internals |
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
- v1.0 needs both levels in one loop (v0.8) and the crane's motion (v0.9), and what its API is stays v1.0's own design.

## The open threads

These are documented as known limits, open findings or unverified values in the public CHANGELOGs and documents, not scheduled. From v0.4.0, all still open at v0.7.0:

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
- **J1939-81 values no public source settles:** whether addresses 0–127 may transmit at once, the controller's function code, and a manufacturer code assigned to no one. They are marked unverified in open-crank's [bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/docs/bus-interface.md#address-claiming-j1939-81).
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

## Check yourself

<details markdown="1"><summary>1. What does v0.8 test that no earlier milestone did?</summary>

Both devices under test in one loop. Until v0.7, Level 1 ran against a simulated engine ECU and Level 2 against a simulated controller. In v0.8 your machine controller sends TSC1 to your engine-ECU firmware, which runs the engine from the bridge's crank and cam signals.
</details>

<details markdown="1"><summary>2. Where does the mobile crane's power management go, and why there?</summary>

Into v0.8, as anti-stall in the reference controller. Run in memory on v0.7.0, a hoist lever step at 750 or 1000 rpm with 250–300 bar pulls the engine below 400 rpm within about a second, before the turbocharger builds boost, and the controller stops in FAULT. The sources read (Liebherr's LTM 1130-5.1, O&K's and Sany's patents) limit a crane engine's load at the pump, using the engine speed as an indirect measure of power, and none uses the torque the engine ECU reports. So the controller lowers the pump command's limit when the speed reported in EEC1 falls short of its own request, under a power cap from the full-load curve and a rate limit. It belongs where the two levels meet because that speed now comes from your Level 2 firmware.
</details>

<details markdown="1"><summary>3. Why was the load port written in v0.7 if nothing external uses it until after v1.0?</summary>

The electrical plant was the first load to return a torque to several engines from their states, the shape a co-simulator will have. Writing the contract with three loads behind it, in deterministic C, tested it on real cases. What an external engine would still need is written down as *(planned)*.
</details>

<details markdown="1"><summary>4. What would an FT232H link change, and why is it not done?</summary>

It would remove the BL616's 6 ms forwarding cycle, so most of the dead time, making per-cylinder dynamics faithful. It is new hardware, and the rule is no extra hardware unless a limit justifies it. Mean-speed control, which Level 2 needs, is already faithful.
</details>

<details markdown="1"><summary>5. Which open-tick milestone does open-crank's next one pull?</summary>

None is named. open-tick's ROADMAP lists what each open-crank milestone pulls, and after v0.5 (profiles) only Track R pulls something (the Renode virtual-time driver). open-crank v0.6 and v0.7 needed nothing new from open-tick, and by the pull rule open-tick builds nothing for v0.8 until v0.8 needs it.
</details>

**Sources:** open-crank [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/ROADMAP.md) (v0.7 status, v0.8, v0.9, v1.0, Track R, Beyond 1.0, Backlog), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/CHANGELOG.md) (v0.7.0), [docs/safety.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/docs/safety.md) (known limits), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/ARCHITECTURE.md) §4.6, §7 (D20), §9–§10; open-tick [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/ROADMAP.md) (Track R, "Relation to open-crank's roadmap", "When a sibling starts"), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/CHANGELOG.md) (known limits), [docs/bridge-protocol.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/docs/bridge-protocol.md) ("Still open"); open-crank [#81](https://github.com/Open-Heavy-Machinery/open-crank/pull/81) (ROADMAP v0.8 specified: anti-stall on speed, its sources, the controller on the host); the project's decision log (the v0.7 design: v1.0 and the order to it; the v0.8 design), 2026-12-05.
