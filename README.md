# Open Heavy Machinery wiki

How the [Open Heavy Machinery](https://open-heavy-machinery.github.io) projects fit together, how they came to be, and why they are the way they are.

The repositories document themselves one at a time: open-crank's [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/ARCHITECTURE.md), open-tick's [VISION.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/VISION.md) and its specifications. This wiki covers what none of them can on its own:

- the system as a whole;
- the ideas you need to read it;
- the story of how it was built: what was tried, what broke and what each failure changed;
- how a maintainer and an AI agent built it together.

**It explains; it does not specify.** Every format, protocol and number has one home, in the repository that owns it, and this wiki links to it there. The links into the repositories name a release (open-crank's `v1.3.0`, open-tick's `v0.6.0`, open-rig's `v0.5` and open-crane's `v0.4.1`, or an earlier one where a page tells what happened then), so they keep pointing at the code a page was written against. Where a page and a repository disagree, the repository is right, and the page has a bug.

**State: written at open-crank v0.4.0 and open-tick v0.4.0 (2026-11-28), brought up to open-crank v0.5.0 and open-tick v0.5.0 (2026-12-03): profiles, two engines and J1939-81 address claiming, to open-crank v0.6.0 (2026-12-04): a marine two-stroke and the plant interface, to open-crank v0.7.0 (2026-12-05): a ship's electrical plant, a power management system and the load port, to open-crank v0.8.0 (2026-12-05): a machine controller governing an engine ECU, both devices under test in one loop, and the reference controller's anti-stall, and to open-crank v0.9.0 and open-rig v0.5 (2026-12-06): a two-engine crane whose four movements share one pump, a load moment limiter, and the machine drawn as a chain of joints, and to open-crank v1.0.0 (2026-12-06): a public API under Semantic Versioning, and both levels on two boards at once, and to open-tick v0.6.0 (2026-12-07): a lockstep co-simulation link, through which a physics engine runs beside the machine, and to open-crank v1.1.0 and v1.1.1 and open-crane v0.2.0 and v0.3.0 (2026-12-08): MuJoCo's crane behind the load port, in lockstep in SIL and against the Level 1 board in real time, and to open-crank v1.2.0 (2026-12-08): free operation, a cab of your own on the bus driving the crane, and to open-crane v0.4.0 (2026-12-08): the virtual cab, a page in the browser on the bus, and to open-crank v1.3.0 (2026-12-08): the load moment limiter's cut held until the lever returns to neutral, and to open-crane v0.4.1 (2026-12-09): the cab after its first runs on the board, with one page in control, bus down and controller lost.** Anything marked *(planned)* does not exist yet.

## Three ways to read it

**A 30-minute tour.** Start with [The big picture](big-picture.md). Then read the two concept pages that everything else leans on: [Time, SIL and HIL](concepts/time-sil-hil.md) and [The oracle](concepts/oracle-and-criteria.md).

**By trying it.** [Demos](demos/): a ladder of demos, from your browser to a board on the bus, each with what you will see and how long it took.

**By component.** You want to change something, or understand one repository:

- [open-crank](components/open-crank.md), the engine;
- [open-tick](components/open-tick.md), the core;
- [open-rig](components/open-rig.md), the viewer;
- [open-crane](components/open-crane.md), the MuJoCo crane;
- [The bench](components/the-bench.md), the hardware on the desk.

**By concept.** Each of these explains one idea from the ground up, with the project's own examples:

| Page | What it explains |
|---|---|
| [CAN and J1939](concepts/can-and-j1939.md) | the bus and the language the engine speaks: PGNs, TSC1, EEC1, DM1, BAM, the checksum, address claiming |
| [Time, SIL and HIL](concepts/time-sil-hil.md) | why simulated time never reads a clock, the four drivers, Level 1 and Level 2 |
| [The oracle](concepts/oracle-and-criteria.md) | scenarios as data, criteria, verdicts, traces and frame logs, and why mutants prove the tests |
| [Engine basics](concepts/engine-basics.md) | the 60−2 wheel, the cam, synchronisation, injection windows, the governor |
| [The bridge](concepts/the-bridge.md) | the Tang Nano 20K, the look-ahead H, clock mapping, the fidelity contract |

**By history.** How it was built, era by era: [History](history/), and the decisions that run through it: [Key decisions](decisions.md).

**By failure.** What broke and what it taught: [Findings](findings/) and [War stories](findings/war-stories.md). How the projects were built with an AI agent, and what kept it honest: [How it was built](how-it-was-built.md).

Unknown words: the [Glossary](glossary.md).

## How every page is built

- It explains one thing, with links to where that thing is specified.
- It ends with **Check yourself**: a few questions, each answer folded under it. If you can answer them without opening the fold, you have the page.
- Last, a **Sources** line names the documents and pull requests the page relies on.

## Checks

`tools/check_wiki.py` runs in CI on every pull request. It checks:

- every relative link and anchor;
- that every link into another repository names a tag, or a full commit SHA when the text it cites is not in a tag yet;
- that no page carries a local path, a machine name or a serial number;
- that every page has its "Check yourself" and "Sources".

A second CI job builds the site the way GitHub Pages does.

```sh
python3 tools/check_wiki.py
```

## Licence

Apache-2.0, as every Open Heavy Machinery repository.
