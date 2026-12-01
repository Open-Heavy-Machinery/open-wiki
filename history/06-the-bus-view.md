# 6. The bus view (2026-11-26 and 27)

**Covers:** open-tick v0.3.1, "Frame logs"; open-crank v0.3.2, "Frame logs and the bus dictionary"; open-rig v0.3, "The bus view"; and the controller's own DM1 (open-crank v0.3.3). **Before:** [5. Faults and safety](05-faults-and-safety.md). **Next:** [7. The bridge](07-the-bridge.md).

## The problem

After v0.3, the interesting failures happen **on the bus**:

- a frame dropped, delayed or corrupted by a link;
- a DM1 split into a BAM;
- a TSC1 with a bad checksum.

A trace shows one row per 10 ms step of the machine's state. It shows none of those frames. Debugging a fault scenario meant running `candump` beside it and lining up two clocks by hand.

## Three decisions

1. **The frames come from a frame log that open-tick writes, not from `candump`.** open-tick's links already see every frame at a known simulated time, so the log lines up exactly with the trace and the verdicts. A `candump` capture would bring back the problem of aligning two clocks.
2. **The bus dictionary is a DBC file**, `open-crank.dbc`, with a light J1939 layer in open-rig, switched on by `ProtocolType "J1939"`. DBC is the industry format (cantools, SavvyCAN, Vector), so a student learns something useful elsewhere. DBC cannot describe J1939's transport or DM1's code list, hence the layer. A plain-CAN DBC never switches it on, so open-rig stays generic.
3. **Recorded logs first;** a live view later *(planned)*.

**The maintainer's condition: the log must say exactly which time it holds.** Logical time and the time a frame was seen on a physical bus must never be confused, so that nothing becomes ambiguous once the FPGA joins in v0.4. Hence **two columns**:

- **`t_s`**, logical: always a step boundary, deterministic, the axis of everything;
- **`t_bus_s`**, measured: by a clock the file names (`sim`, `kernel`, `host`, `bridge`, `none`), with that clock's error bound.

`t_s` places a frame on the axis, and `t_bus_s` is shown beside it, never used to move it ([frame-log-format.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/frame-log-format.md)).

## What broke, and was fixed before code

**The specification was wrong about where to write the log (F-4).** It said "at the links, the one place every frame passes". Read against the code, that was false:

- links are queues the application places, with no name or direction;
- open-crank's links sit inside its bench, not at the socket;
- the operator panel's frames and the hang-test frame bypass every link.

**The application now writes the log at its own bus boundary.** The links *report* what they did to each frame through additive functions (`otk_link_push_ex`, `otk_link_pop_ex`), and the old functions behave exactly as before. The spec was corrected, with the maintainer's yes, **before** a line of code. The lesson: **a specification gets checked against the code it will live in.**

**A premise was wrong too (F-3).** The design assumed 1 ms steps. open-crank steps every **10 ms**; 1 ms was only planned for Level 2. The step belongs to the application, so the format stores `step_ns` and assumes nothing.

**The paced loop sends a step early (F-5).** On SocketCAN, the kernel timestamps showed the machine's frames reaching the bus about **one step before** their `t_s` (−9.9 ms at p50). The paced loop computes step k and sends its frames at once, before step k's wall-clock time. It was documented as a known limit, not hidden. It is exactly the effect that, multiplied by H, the bridge later had to undo (chapter 7).

## What was built

- **open-tick v0.3.1** ([#15](https://github.com/Open-Heavy-Machinery/open-tick/pull/15)):
  - the frame-log writer;
  - the links' reports;
  - SocketCAN kernel timestamps, including for **sent** frames, through the socket's own copy (`CAN_RAW_RECV_OWN_MSGS`);
  - mutations on all of it.

  An in-memory delay shows **exactly** as `t_bus_s − t_s`, and two free-run runs give the same file byte for byte.
- **open-crank** ([#40](https://github.com/Open-Heavy-Machinery/open-crank/pull/40), [#41](https://github.com/Open-Heavy-Machinery/open-crank/pull/41)):
  - `--frames` in all four runners;
  - `open-crank.dbc`, checked in CI against the encoders with cantools, including nine deliberate DBC errors that must be caught.
  - **One run gives both files:** a trace from one runner and frames from another describe the same run only if someone checks it.

  Every trace stayed byte-identical. Released as **`v0.3.2`** ([#42](https://github.com/Open-Heavy-Machinery/open-crank/pull/42)) with no new board run: the firmware's sources had no diff since `v0.3.1`, so that run's evidence still stood.
- **open-rig v0.3** ([open-rig #3](https://github.com/Open-Heavy-Machinery/open-rig/pull/3)): the bus panel, the DBC reader and the J1939 layer (BAM reassembly, DM1 lamps and codes, TSC1 integrity). Later, an example in which a two-code DM1 over BAM is reassembled on the page ([open-rig #4](https://github.com/Open-Heavy-Machinery/open-rig/pull/4)).

## The controller's own DM1 (v0.3.3)

Deferred from v0.3.1 (chapter 5), it came on 2026-11-26 ([#43](https://github.com/Open-Heavy-Machinery/open-crank/pull/43)).

- **A MISRA probe settled the scope.** Moved into `portable/` with no caller, the DM1 encoder raised three new findings. Called by `mc_step`, it raised none. So only the encoder moved, and its caller came with it.
- **A re-check against the code changed the approved spec.** The controller keeps **one** fault at a time, so its DM1 has at most one code. It is always one frame and **never needs a BAM**, so the BAM sender stayed with the simulated engine, its only user.
- **What it sends:** red stop lamp in FAULT, and one code, SPN 520192 + the fault number, FMI 31, once a second (SR-14).
- `bench.sh` learned to read the worst `mc_step` time over the debugger **without halting the core** ([#44](https://github.com/Open-Heavy-Machinery/open-crank/pull/44)). It is 4200 cycles, 24.7 µs, on the CMake Debug build.

open-crank **`v0.3.3`** (2026-11-28) shipped this with the Level 2 harness check of chapter 8.

## Check yourself

<details markdown="1"><summary>1. Why does open-tick write the frame log, rather than using `candump`?</summary>

open-tick sees every frame at a known simulated time, so the log lines up exactly with the trace and verdicts. A `candump` capture is on another clock and would need aligning by hand.
</details>

<details markdown="1"><summary>2. The spec said "write the log at the links". Why was that wrong?</summary>

Links are queues the application places inside its bench, with no name or direction, and some frames (the operator panel, the hang test) bypass them. The application writes the log at its own bus boundary, and the links report what they did through additive `_ex` functions.
</details>

<details markdown="1"><summary>3. What did the kernel timestamps reveal about the paced loop?</summary>

The machine's frames reach the bus about one step before their `t_s`, because a step's frames are sent as soon as it is computed (F-5). It is documented as a known limit.
</details>

<details markdown="1"><summary>4. Why does the controller's DM1 never need a BAM?</summary>

The controller keeps one fault at a time, so its DM1 carries at most one code and fits in one 8-byte frame.
</details>

**Sources:** open-tick [docs/frame-log-format.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/frame-log-format.md), [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/ROADMAP.md) (v0.3.1); open-crank [docs/bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/bus-interface.md), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/CHANGELOG.md) (v0.3.2, v0.3.3); open-rig [README.md](https://github.com/Open-Heavy-Machinery/open-rig/blob/v0.3/README.md); open-tick #15–#16, open-crank #40–#44, open-rig #3–#4; the project's decision log and findings F-3, F-4, F-5, 2026-11-26.
