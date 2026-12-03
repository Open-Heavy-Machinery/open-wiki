# 10. What comes next *(planned)*

**Before:** [9. Two engines and profiles](09-two-engines.md). Everything on this page is *(planned)*. It comes only from the repositories' public ROADMAPs at `v0.5.0`, which say what a milestone must prove, not when. None of it is built.

## The next milestones, and what each one proves

| Milestone | What it adds | What it proves |
|---|---|---|
| **open-crank v0.6:** a marine two-stroke | `9s50me`, the Mitsui MAN B&W 9S50ME class, with a propeller load and an ME-style control interface of its own (not J1939, which is not how that engine is controlled) | that the architecture carries an engine that shares almost nothing with the first. **The plant interface is extracted only then**, from what the two plants actually share, with a written list of what the second plant forced to change |
| **open-crank v0.7:** electrical plant and power management | generator sets and an electrical bus, load sharing through the ECU's droop (present since v0.1), a blackout-and-recovery scenario | that power-management (PMS) firmware can be practised |
| **Track R:** Renode | the board's firmware run in an emulator, in lockstep with the simulation, in CI. open-tick owns the virtual-time driver; open-crank the G4 platform description | firmware in the loop **without a board**. The risk is named: Renode has no STM32G4 platform, and its FDCAN model is only assumed to match |
| **open-robots** | DC motors, encoders, an IMU, on a Raspberry Pi Pico bridge; no J1939 | that open-tick is not a diesel in disguise. Nothing is versioned until it starts |

**Why this order.** Every milestone answers one question the previous ones could not:

- the pull rule keeps open-tick from growing ahead of a real need;
- two engines on one bus (v0.5, done) came before a different engine (v0.6), because generalising the bench is cheaper than generalising the plant;
- an abstraction for "any plant" is deliberately **not** written until the second plant exists. "Any abstraction that cannot carry both is the wrong abstraction, and we would rather find out with a second plant than pretend the first one is general."

## The open threads

These are documented as known limits, open findings or unverified values in the public CHANGELOGs and documents, not scheduled. From v0.4.0, all still open at v0.5.0:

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
- **J1939-81 values no public source settles:** whether addresses 0–127 may transmit at once, the controller's function code, and a manufacturer code assigned to no one. They are marked unverified in open-crank's [bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.5.0/docs/bus-interface.md#address-claiming-j1939-81).
- **Arbitrary-address-capable nodes, two engines at Level 2, and a controller that commands both engines** were left out of v0.5 on purpose.

## Check yourself

<details markdown="1"><summary>1. Why is the generic plant interface extracted in v0.6 and not earlier?</summary>

With one plant, any abstraction is a guess. The project waits for a second, very different plant (a marine two-stroke) and extracts what the two actually share, writing down what the second one forced to change.
</details>

<details markdown="1"><summary>2. What would an FT232H link change, and why is it not done?</summary>

It would remove the BL616's 6 ms forwarding cycle, so most of the dead time, making per-cylinder dynamics faithful. It is new hardware, and the rule is no extra hardware unless a limit justifies it. Mean-speed control, which v0.4 needs, is already faithful.
</details>

<details markdown="1"><summary>3. Which open-tick milestone does open-crank's next one pull?</summary>

None is named. open-tick's ROADMAP lists what each open-crank milestone pulls, and after v0.5 (profiles) only Track R pulls something (the Renode virtual-time driver). By the pull rule, open-tick builds nothing for v0.6 until v0.6 needs it.
</details>

**Sources:** open-crank [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.5.0/ROADMAP.md) (v0.5 status, v0.6–v0.7, Track R, Beyond 1.0), [README.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.5.0/README.md) ("Reference plants"), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.5.0/ARCHITECTURE.md) §9–§10; open-tick [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/ROADMAP.md) (Track R, "Relation to open-crank's roadmap", "When a sibling starts"), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/CHANGELOG.md) (known limits), [docs/bridge-protocol.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/docs/bridge-protocol.md) ("Still open").
