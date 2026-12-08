# Components

One page per repository, plus one for the hardware. Each says what lives where, which files to read first, and what checks guard it. The detailed module-by-module description stays in each repository's own `ARCHITECTURE.md`.

- [open-crank](open-crank.md): the engine, the reference firmware and the board scripts.
- [open-tick](open-tick.md): the core: time, scenarios, oracle, bridges, gateware.
- [open-rig](open-rig.md): the viewer.
- [open-crane](open-crane.md): the MuJoCo crane: a view of open-crank's crane, then its mechanics as a co-simulation peer, then a cab to operate it.
- [The bench](the-bench.md): the boards, the wires, and what CI can and cannot do.
