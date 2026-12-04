# 11. What comes next *(planned)*

**Before:** [10. A marine two-stroke](10-a-marine-two-stroke.md). Everything on this page is *(planned)*. It comes only from the repositories' public ROADMAPs, open-crank's at `v0.6.0` and open-tick's at `v0.5.0`, which say what a milestone must prove, not when. None of it is built.

## The next milestones, and what each one proves

| Milestone | What it adds | What it proves |
|---|---|---|
| **open-crank v0.7:** electrical plant and power management | generator sets and an electrical bus, load sharing and breaker states, through the ECU's droop (present since v0.1) on the multi-engine bench of v0.5, and one power-management scenario such as a blackout and recovery | that power-management (PMS) firmware can be practised. It is a milestone of its own because an electrical plant is a different physical model from an engine |
| **Track R:** Renode | the board's firmware run in an emulator, in lockstep with the simulation, in CI. open-tick owns the virtual-time driver; open-crank the G4 platform description | firmware in the loop **without a board**. The risk is named: Renode has no STM32G4 platform, and its FDCAN model is only assumed to match |
| **open-robots** | DC motors, encoders, an IMU, on a Raspberry Pi Pico bridge; no J1939 | that open-tick is not a diesel in disguise. Nothing is versioned until it starts |
| **Beyond 1.0** | 3D machines in separate repositories, such as a generic crane in Gazebo or O3DE with ROS 2 | the machines in a 3D world, under one rule: every signal has exactly one owner, simulated or real. No dates |

**Why this order.** Every milestone answers one question the previous ones could not:

- the pull rule keeps open-tick from growing ahead of a real need;
- two engines on one bus (v0.5) came before a different engine (v0.6), because generalising the bench is cheaper than generalising the plant;
- the plant interface was written only once the second plant existed (v0.6), from what the two actually share;
- power management (v0.7) builds on both: several engines on one bench, as generator sets.

## The open threads

These are documented as known limits, open findings or unverified values in the public CHANGELOGs and documents, not scheduled. From v0.4.0, all still open at v0.6.0:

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
- **J1939-81 values no public source settles:** whether addresses 0–127 may transmit at once, the controller's function code, and a manufacturer code assigned to no one. They are marked unverified in open-crank's [bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/docs/bus-interface.md#address-claiming-j1939-81).
- **Arbitrary-address-capable nodes, two engines at Level 2, and a controller that commands both engines** were left out of v0.5 on purpose.

From v0.6.0:

- **No ship speed:** a crash stop sees no hull momentum.
- **The propeller is an Estimate** of the SHUREI II's, and the engine's Mark is not given: no public source read gives either.
- **The two-stroke is Level 1 only.** Its Level 2 would need more timed channels than the bridge's six captures.
- **A controllable-pitch propeller and a shaft generator** are out of v0.6's scope; the shaft generator belongs with v0.7's electrical plant.
- **Two reactions on the board differ from memory by 70 ms** (F-86), within their criteria; why those two was not traced.
- **A contract for engines added from outside the repository** stays deferred: the plant interface is a closed set of kinds (ARCHITECTURE §9).

## Check yourself

<details markdown="1"><summary>1. Why is power management a milestone of its own, and not part of v0.6?</summary>

A power-management system needs an electrical plant: generator sets, a bus, breakers and load sharing. That is a different physical model from an engine, and keeping it separate keeps each milestone finishable.
</details>

<details markdown="1"><summary>2. What would an FT232H link change, and why is it not done?</summary>

It would remove the BL616's 6 ms forwarding cycle, so most of the dead time, making per-cylinder dynamics faithful. It is new hardware, and the rule is no extra hardware unless a limit justifies it. Mean-speed control, which v0.4 needs, is already faithful.
</details>

<details markdown="1"><summary>3. Which open-tick milestone does open-crank's next one pull?</summary>

None is named. open-tick's ROADMAP lists what each open-crank milestone pulls, and after v0.5 (profiles) only Track R pulls something (the Renode virtual-time driver). open-crank v0.6 needed nothing new from open-tick, and by the pull rule open-tick builds nothing for v0.7 until v0.7 needs it.
</details>

<details markdown="1"><summary>4. Someone wants to add a third kind of engine from their own repository. What stands in the way?</summary>

The plant interface is a tag and a union, a closed set of kinds: a third kind changes `engine.h` and `engine.c` in open-crank. A contract for engines from outside the repository is deferred until someone needs one (ARCHITECTURE §9, D20).
</details>

**Sources:** open-crank [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/ROADMAP.md) (v0.6 status, v0.7, Track R, Beyond 1.0), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/CHANGELOG.md) (v0.6.0), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/ARCHITECTURE.md) §7 (D20), §9–§10; open-tick [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/ROADMAP.md) (Track R, "Relation to open-crank's roadmap", "When a sibling starts"), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/CHANGELOG.md) (known limits), [docs/bridge-protocol.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/docs/bridge-protocol.md) ("Still open").
