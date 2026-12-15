# History

How Open Heavy Machinery was built, from the first sentence to Level 2 on a real board in eleven days, 2026-11-18 to 28, then to two engines on one machine on 2026-12-03, to a marine two-stroke on 2026-12-04, to a ship's power plant on 2026-12-05, to Level 1 governing Level 2 the same day, to a crane that moves on 2026-12-06, to your firmware on two boards at once through a public API the same day, and to MuJoCo's crane in lockstep with the machine and a person at its cab, 2026-12-07 to 09. Each chapter tells one era the same way:

- the problem;
- what was decided, and why;
- what broke;
- where it ended.

The ideas themselves are explained in the [concept pages](../concepts/); here is how they were reached.

| Chapter | Dates | Releases | In one line |
|---|---|---|---|
| [1. Origins](01-origins.md) | 11-18 to 20 | open-crank v0.1, v0.1.1; open-tick v0.1.0 | a prototype's mistakes become the founding rules; everything that is not the engine becomes open-tick |
| [2. A board on the bus](02-board-on-the-bus.md) | 11-21, 22 | open-crank v0.2 | the controller runs unchanged on an STM32; tolerances decided before comparing |
| [3. The oracle](03-the-oracle.md) | 11-22 to 24 | open-crank v0.2.1; open-tick v0.2.0 | grade any controller by its frames alone, and prove the grader has teeth |
| [4. Automation and verdicts](04-automation-and-verdicts.md) | 11-24, 25 | open-crank v0.2.2; open-tick v0.2.1; open-rig v0.2 | one command tests a board; failures are drawn on the plot |
| [5. Faults and safety](05-faults-and-safety.md) | 11-25 | open-tick v0.3.0; open-crank v0.3.1 | realistic transport faults, a written safe state, a checksum that one corrupted byte made necessary |
| [6. The bus view](06-the-bus-view.md) | 11-26, 27 | open-tick v0.3.1; open-crank v0.3.2, v0.3.3; open-rig v0.3 | every frame of a run with two times that are never confused |
| [7. The bridge](07-the-bridge.md) | 11-26 to 28 | open-tick v0.4.0-beta.1 | measure a USB link first, then design around its 6 ms |
| [8. Level 2](08-level-2.md) | 11-27, 28 | open-crank v0.4.0; open-tick v0.4.0 | the NUCLEO as the engine ECU, in a closed loop, 29 of 29 criteria |
| [9. Two engines and profiles](09-two-engines.md) | 12-03 | open-tick v0.5.0-beta.1, beta.2, v0.5.0; open-crank v0.5.0 | the machine becomes a reviewable file; engines and controller find each other by NAME |
| [10. A marine two-stroke](10-a-marine-two-stroke.md) | 12-04 | open-crank v0.6.0 | a ship's engine on its own protocol; the plant interface read from two real plants |
| [11. A ship's power plant](11-a-ships-power-plant.md) | 12-05 | open-crank v0.7.0 | four generator sets on one bus, a PMS as the device under test, the load port written down |
| [12. Level 1 governs Level 2](12-level-1-governs-level-2.md) | 12-05 | open-crank v0.8.0 | a machine controller and an engine ECU as devices under test in one loop, on the board; anti-stall on a lever step |
| [13. The crane's kinematics](13-the-cranes-kinematics.md) | 12-06 | open-crank v0.9.0; open-rig v0.5 | a two-engine crane, four movements on one pump, a load moment limiter; the machine drawn as joints; 40 of 40 on the board |
| [14. The embedded control API](14-the-embedded-control-api.md) | 12-06 | open-crank v1.0.0 | a public API under SemVer, checked against a snapshot; the release eased on the crane; the controller on a second board, every Level 2 scenario passing with both in the loop |
| [15. MuJoCo and the cab](15-mujoco-and-the-cab.md) | 12-07 to 09 | open-crane v0.1.0 to v0.4.1; open-tick v0.6.0; open-crank v1.1.0, v1.1.1, v1.2.0, v1.3.0 | MuJoCo's crane behind the load port, in lockstep and against the board; a person at a virtual cab; the limiter's cut held |
| [16. What comes next](16-whats-next.md) | — | *(planned)* | the H755, the engine-angle view, Renode, Level 2 with MuJoCo |

### Releases since chapter 14

[Chapter 15](15-mujoco-and-the-cab.md) tells how these were built: the coupling with MuJoCo and the maintainer's demo. They are listed here so that the [front page](../README.md) names only each repository's latest release.

| Date | Release | What it added |
|---|---|---|
| 12-07 | open-crane [`v0.1.0`](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.1.0) | the puppet view: open-crank's crane drawn in MuJoCo from the bus or a trace, no physics |
| 12-07 | open-tick [`v0.6.0`](https://github.com/Open-Heavy-Machinery/open-tick/releases/tag/v0.6.0) | a lockstep co-simulation link, through which a physics engine runs beside the machine |
| 12-08 | open-crank [`v1.1.0`](https://github.com/Open-Heavy-Machinery/open-crank/releases/tag/v1.1.0) and [`v1.1.1`](https://github.com/Open-Heavy-Machinery/open-crank/releases/tag/v1.1.1); open-crane [`v0.2.0`](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.2.0) and [`v0.3.0`](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.3.0) | MuJoCo's crane behind the load port, in lockstep in SIL and against the Level 1 board in real time |
| 12-08 | open-crank [`v1.2.0`](https://github.com/Open-Heavy-Machinery/open-crank/releases/tag/v1.2.0) | free operation: a cab of your own on the bus driving the crane |
| 12-08 | open-crane [`v0.4.0`](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.4.0) | the virtual cab, a page in the browser on the bus |
| 12-08 | open-crank [`v1.3.0`](https://github.com/Open-Heavy-Machinery/open-crank/releases/tag/v1.3.0) | the load moment limiter's cut held until the lever returns to neutral |
| 12-09 | open-crane [`v0.4.1`](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.4.1) | the cab after its first runs on the board, with one page in control, bus down and controller lost |

The decisions that run through every chapter, and the ones that were reversed, are collected in [Key decisions](../decisions.md).

## A timeline

```
11-18  open-crank's first sentence; three layers; the decision test; v0.1 tagged
11-19  open-tick extracted (6/6 traces byte-identical); the pull rule; the Tang chosen for v0.4
11-20  MISRA-oriented check, stack usage: v0.1.1; open-rig's first page
11-21  the controller runs unchanged on a NUCLEO-G431KB on a real CAN bus
11-22  round trip measured; tolerances; 3/3 PASS; stack by call graph; v0.2
11-23  the acceptance suite and its mutants; "released" redefined; v0.2.1; the oracle moves: open-tick v0.2.0
11-24  firmware built in CI; bench.sh; v0.2.2; verdict files: open-tick v0.2.1
11-25  link faults (open-tick v0.3.0); SR-1..13; TSC1 checksum; watchdog; DM1 and BAM: v0.3.1
11-26  frame logs and the DBC (open-tick v0.3.1, open-crank v0.3.2, open-rig v0.3);
       Tang spike 1 and 2; the bridge designed; protocol, codec, gateware
11-27  the hard driver on the board; the asymmetric link; the harness wired and checked
11-28  fidelity checker; open-tick v0.4.0-beta.1; open-crank v0.3.3;
       Level 2 designed and built in seven PRs; the closed loop on the board;
       open-tick v0.4.0 and open-crank v0.4.0
12-03  open-rig v0.4, the cluster; the v0.5 design; profiles (open-tick v0.5.0-beta.1, beta.2);
       the machine as profiles, byte-identical; J1939-81; two engines; the controller claims 0x27;
       the claiming controller on the board; open-tick v0.5.0 and open-crank v0.5.0
12-04  the v0.6 design; s50me and the propeller; the engine control system and OC_ME_*;
       the propulsion controller; vessel; the plant interface extracted, byte-identical;
       vessel on the board; open-crank v0.6.0; CI 22 → 6 min
12-05  the v0.7 design and the order to v1.0; four engines and the fallback speed;
       the load port, sim/elec and power; OC_EP_* and the switchboard on the bus;
       the reference PMS; the PMS on the board, 36.9 % bus load; open-crank v0.7.0;
       the v0.8 design; the external-controller mode; anti-stall, F-101 and the work speed;
       Level 1 governs Level 2 on the board, 74 of 74; open-crank v0.8.0
12-06  the v0.9 design; the crane's plant behind the load port; OC_CRANE_*; flow sharing,
       speed with flow and the load moment limiter; the ECU claims; Level 2 with a second engine;
       the kinematic view (open-rig v0.5); the crane on the board, 40 of 40; open-crank v0.9.0;
       the v1.0 design; the release eased (SR-42); EEC1's torque as J1939's; the API and its snapshot;
       a second G431KB, tools by serial; both boards in the loop, 17 of 17; open-crank v1.0.0
12-07  the puppet view (open-crane v0.1.0); phase (b) designed; the lockstep link (open-tick v0.6.0)
12-08  MuJoCo's crane behind the load port, in SIL and against the board
       (open-crank v1.1.0, v1.1.1; open-crane v0.2.0, v0.3.0); free operation (open-crank v1.2.0);
       the virtual cab (open-crane v0.4.0); the demo's cut 1 on the board; the held cut (open-crank v1.3.0)
12-09  the cab after its first runs on the board (open-crane v0.4.1)
```

## Where this story comes from

The public pull requests and the repositories' ROADMAPs, CHANGELOGs and measurements are the primary record, and every chapter links to them. The reasons behind decisions, and the failures in the "What broke" sections, also come from the project's own decision log and findings log, which are kept by the maintainer. Findings are cited as F-n (the public [catalogue](../findings/README.md)), as they are in open-tick's [bridge-protocol.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/bridge-protocol.md).
