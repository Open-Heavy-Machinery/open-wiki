# open-tick: the core

open-tick is everything a simulated machine needs that is not the machine:

- one clock;
- scenarios and the player that applies them;
- an oracle that grades a device under test;
- traces, verdict files and frame logs;
- transport faults;
- bridges to real hardware, from SocketCAN to an FPGA on the pins;
- a co-simulation link, through which a program it does not write, such as a physics engine, runs beside the machine in lockstep;
- a fidelity contract that says how faithful a run is;
- a profile compiler that turns a machine described in YAML into C.

It was extracted from open-crank v0.1 on 2026-11-19, so that a second machine would not have to write it again. Repository: [Open-Heavy-Machinery/open-tick](https://github.com/Open-Heavy-Machinery/open-tick/tree/v0.6.0).

## Two rules that shape it

**Applications depend on open-tick, never the reverse.** `tools/check_deps.sh` fails on any include of an application header, and `core/` must build on macOS too, where the Linux-only `host/` is left out. "Builds anywhere" is checked, not claimed.

**The pull rule: open-tick builds only what an application's current milestone needs.** Nothing is generalised before a second user needs it. Each open-tick version names the open-crank version that pulled it: the oracle moved in once open-crank's acceptance suite had proven it (v0.2), transport faults came when open-crank v0.3 needed fault scenarios, frame logs when open-rig needed a bus view (v0.3.1), the FPGA bridge for open-crank's Level 2 (v0.4), profiles for open-crank's two-engine machines (v0.5), and the co-simulation link for open-crank v1.1 *(planned)*, whose crane MuJoCo moves (v0.6).

## Layout

| Directory | Holds |
|---|---|
| `core/` | ISO C11 only, no OS: the timebase (`OtkNs`), signal tables, scenarios, the player, CAN frames and queues, the trace writer, the oracle, links and transport faults, frame logs, the bridge protocol's codec, the fidelity checker, the co-simulation codec |
| `host/` | Linux: the pacer and drivers, the SocketCAN bridge, the hard driver (`hard.h`: the serial link, clock mapping, the BL616's cycle) and its step loop (`hard_loop.h`), `otk-hard-probe`; the co-simulation link (`cosim.h`: the peer's process, the socket, the timeouts) and `otk-cosim-probe` |
| `gateware/tang_nano_20k/` | the bridge's Verilog: UART, protocol, setpoint buffer, rotary pattern (DDS), captures, sigma-delta outputs; its testbenches, pin file, `build.sh` and its `fidelity.csv` |
| `tools/profile/` | the profile compiler (`otk_profile.py`, Python), its installer and its CMake functions. Only applications that use profiles need it; `core/` stays C with no new dependency |
| `tools/cosim/` | the co-simulation's reference peer (`otk_cosim.py`): Python's standard library only, so a peer in Python needs nothing installed |
| `examples/flywheel/` | `otk-flywheel`, the smallest machine that uses every module, its machine a profile since v0.5, and since v0.6 able to drive a second flywheel written in Python (`cosim_load.py`) as a co-simulation peer. It has no J1939, and that is the proof that the core is not a diesel in disguise |
| `tests/` | unit tests, a **fake bridge** on a pseudo-terminal (`fake_bridge.c`) that behaves like the BL616 for tests without a board |
| `docs/` | the contracts: trace, criteria, verdict and frame-log formats, link faults, the bridge protocol, the profile format, and the measurements behind every number |

The module-by-module description, with the reason for each choice, is [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/ARCHITECTURE.md) §3. The reasons behind the project are [VISION.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/VISION.md).

## The contracts it owns

Other programs depend on open-tick through files and a protocol, so these are written down as contracts. A reader refuses a version it does not know.

| Contract | Read by |
|---|---|
| [trace format](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/docs/trace-format.md) | open-rig, open-crank's comparison tools, pandas |
| [criteria format](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/docs/criteria-format.md) | every application's acceptance files |
| [verdict format](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/docs/verdict-format.md) | open-rig, `bench.sh` |
| [frame-log format](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/docs/frame-log-format.md) | open-rig |
| [link faults](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/docs/link-faults.md) | scenarios (`fault.link.<name>.*`) |
| [bridge protocol v1 and fidelity contract v1](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/docs/bridge-protocol.md) | the gateware, the hard driver, applications' `fidelity.csv` |
| [profile format](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/docs/profile-format.md) (`otk-profile 1`) | applications' schemas and profiles: open-crank's machines, the flywheel's |
| [co-simulation protocol v1](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/docs/cosim-protocol.md) | a co-simulation peer, such as open-crane's MuJoCo crane (`ohm_cosim.py`, open-crane v0.2) or the flywheel's `cosim_load.py` |

**Link faults in brief.** A named link can drop frames, drop one in N, delay, jitter, corrupt byte N, or go bus-off, all switched by scenario signals. Two rules make them realistic:

- **a corrupted frame keeps its CAN CRC**, so it proves that the application's own checksum covers the data;
- **a frame never overtakes an earlier one with the same identifier**, as on a real CAN bus.

## Where to start reading the code

1. `examples/flywheel/`: a whole machine in one C file of about 1000 lines (999 at v0.6.0), with its profile, scenarios and criteria.
2. `core/include/opentick/timebase.h`, `scenario.h`, `player.h`: time and events.
3. `core/src/oracle.c`: how criteria are evaluated.
4. For the bridge: `docs/bridge-protocol.md`, then `core/include/opentick/bridge.h`, then `host/src/hard_loop.c`, then `gateware/tang_nano_20k/rtl/`.
5. For co-simulation: `docs/cosim-protocol.md`, then `tools/cosim/otk_cosim.py`, then `examples/flywheel/cosim_load.py`, the smallest peer.

## The checks that guard it

- `ctest` with gcc and clang, sanitizers, `core/` on macOS, and the README's commands run verbatim.
- SocketCAN tests on `vcan` in CI, classic and CAN FD.
- **The gateware job:** Icarus Verilog unit and system testbenches. The system one is scripted and judged by the same C codec the host uses. There are 17 gateware mutations, and the bitstream is built twice and must come out identical.
- **Mutations:** `tools/mutation_check.sh`, 90 in CI at v0.4.0, 104 at v0.5.0 and 114 at v0.6.0. They include link faults, the frame-log writer, the bridge codec, the hard driver and loop, the fidelity checker, the profile compiler and the co-simulation link. Four shards run in parallel, each mutation stopping at its first failing test.
- **Profiles:** the compiler's Python tests on Ubuntu and macOS, every field type compiled to C and read back bit for bit, and the strict loader's refusals, each with a test.
- The FPGA toolchain installer, `tools/fpga_toolchain.sh`: everything in `~/.cache`, a venv, no sudo, every file pinned by SHA-256, the Python range checked.
- **Co-simulation:** the C codec and the Python peer read the same golden bytes (`tests/data/cosim/vectors.txt`); a peer that goes silent, exits, sends a NaN or answers the wrong step fails the run with its error's name, each with a test; two co-simulated runs give the same trace byte for byte; the job runs on the oldest and newest Python supported and uploads the measured round trip.

## Releases

| Version | What it added | Pulled by |
|---|---|---|
| v0.1.0 | the extraction: time, scenarios, traces, CAN bridges. open-crank's six scenarios kept byte-identical traces | open-crank v0.1 |
| v0.2.0 | the oracle, moved from open-crank, with identical verdicts | open-crank v0.2.1 |
| v0.2.1 | verdict files, drawn by open-rig v0.2 | open-crank v0.3 |
| v0.3.0 | transport faults | open-crank v0.3 |
| v0.3.1 | frame logs, with two times | open-rig v0.3 |
| v0.4.0-beta.1 | the Tang Nano 20K bridge: protocol, gateware, hard driver, fidelity contract (a pre-release, so that open-crank could pin it) | open-crank v0.4 |
| v0.4.0 | the hard loop's fixes from open-crank's first closed loop on the board; the abort cause | open-crank v0.4.0 |
| v0.5.0-beta.1 | profiles: the YAML-to-C compiler, its installer and format; the flywheel as a profile (a pre-release, so that open-crank could pin it) | open-crank v0.5 |
| v0.5.0-beta.2 | optional sections and refs, per-point provenance in curves, the `L2_{NAME}` fix | open-crank v0.5 |
| v0.5.0 | the same code: open-crank's machines are profiles, so v0.5's criteria are met | open-crank v0.5.0 |
| v0.6.0 | the co-simulation link: protocol v1 over a local socket, the bench's transport, a Python reference peer, the flywheel co-simulated, the round trip measured | open-crank v1.1.0, phase (b) of the coupling with MuJoCo |

## Check yourself

<details markdown="1"><summary>1. What is the pull rule, and what does it protect against?</summary>

open-tick builds only what an application's current milestone needs. It protects against a speculative framework: nothing is generalised before a real user needs it.
</details>

<details markdown="1"><summary>2. How is "applications depend on open-tick, never the reverse" enforced?</summary>

`tools/check_deps.sh` in CI checks every include, and `core/` is built on macOS without the Linux host zone.
</details>

<details markdown="1"><summary>3. Why does a corrupted frame keep its CAN CRC in open-tick's link faults?</summary>

To model corruption that happens before the CRC is computed (a gateway, a sender's memory), which the CAN hardware cannot catch. Only then does the fault prove that the application's own checksum covers the data.
</details>

<details markdown="1"><summary>4. How can the hard driver be tested in CI, where there is no FPGA?</summary>

Against `tests/fake_bridge.c`, a bridge on a pseudo-terminal with a drifting tick, a step engine, a BL616-like reply cycle and switchable faults.
</details>

<details markdown="1"><summary>5. What may a profile hold, and what may it never hold?</summary>

Parameters, wiring, provenance and fidelity requirements. Never equations: they stay in C, where the tests and the byte-for-byte trace comparison guard them.
</details>

<details markdown="1"><summary>6. How can a co-simulation run stay deterministic when the peer is another process?</summary>

The bench owns time: it sends one STEP and waits for its REPLY, so exactly one message is in flight, and the peer reads no clock. The bench reads a clock only to bound how long it waits. With the free-run driver, two runs give the same trace byte for byte, and CI checks it.
</details>

**Sources:** open-tick [README.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/README.md), [VISION.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/VISION.md), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/ARCHITECTURE.md), [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/ROADMAP.md), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/CHANGELOG.md), [docs/link-faults.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/docs/link-faults.md), [docs/profile-format.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/docs/profile-format.md), [docs/cosim-protocol.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/docs/cosim-protocol.md).
