# 7. The bridge: open-tick v0.4 (2026-11-26 to 28)

**Covers:** open-tick v0.4, "Tang Nano 20K bridge": two spikes, the protocol, the gateware, the hard driver, the fidelity contract, and the release `v0.4.0-beta.1`. **Before:** [6. The bus view](06-the-bus-view.md). **Next:** [8. Level 2](08-level-2.md). The ideas are explained in [The bridge](../concepts/the-bridge.md); this chapter is how they were found.

## The problem

Level 2 needs crank and cam edges with microsecond timing and six injector pulses captured, driven by a plant that steps every 1 ms on a PC. The signal generator had been chosen on day two (a Tang Nano 20K, chapter 1). What nobody knew was **what its USB link could do**, and every later design choice depended on that.

**The rule followed: measure first, then design.** The first two spikes ran with no protocol and no product code, in throwaway scripts.

## Spike 1: the toolchain works, the link does not behave (2026-11-26)

- **An all-open toolchain** from pip, not Gowin's IDE: yosys, nextpnr and Apycula. It built the design with block RAM, reproducibly.
- **The on-board USB link** is a BL616 microcontroller running Sipeed's closed firmware, which pretends to be an FT2232.
  - **Its round trip is about 6 ms at every baud rate** from 115 200 to 3 000 000 (F-2), so the firmware sets it, not the wire.
  - **Sustained traffic both ways loses bytes and then hangs the BL616** until it is unplugged (F-1).
  - A newer firmware was not an option.
- **A rule from the maintainer:** no extra hardware unless a limit justifies it. An FT232H, which would remove the 6 ms, was parked as a deferred improvement.

## The design: the bridge owns time, the host looks ahead

A 6 ms round trip cannot carry a request every 1 ms step. The design that followed:

- **The bridge's 27 MHz oscillator is the run's clock.** The bridge counts steps itself.
- **The host computes the plant H steps ahead** and sends batches of setpoints, each tagged with the step it applies at.
- **Only the host starts an exchange,** and the bridge answers once: a ping-pong, never both directions busy at once.
- **CAN stays on the host** (SocketCAN), with its kernel timestamps mapped onto the bridge's clock. A CAN controller in the FPGA was rejected: new hardware and far more gateware.

**Spike 2 replaced guesses with numbers** (F-13 to F-19):

- one exchange of about 6 ms carries at least **448 B** each way;
- the round trip is **0.26–6.2 ms depending on phase** (F-14);
- the clock mapping from the best samples is good to **45–85 µs** at p99;
- **H = 16 ms held with every CPU busy; H = 8 did not** (F-16).

The maintainer approved four parameters: **H = 16**, 448 B per exchange, the crank speed and analog values **every 1 ms**, and an error bound measured in every run.

**Spike 2 also produced three lessons about measuring:**

- **F-17, the counter that said zero.** The underrun counter read 0, but it was saturated at 65 535 from an earlier run. Now every measured run starts from a freshly loaded bitstream, and no counter difference is trusted near its maximum.
- **F-19, logic deleted in silence.** yosys removed the setpoint FIFO because its data reached no output, without a warning; the counters still "worked" from the pointers alone. The reply now echoes the setpoint the bridge actually applied, and the resource report is compared with the design.
- **F-18, the banner.** The BL616 prints about 200 bytes of text on the UART after every programming, so the parser must expect junk and resynchronise.

## The architecture review: accept the dead time, declare it

Before building, the maintainer asked for a review of the whole Level 2 architecture:

- the NUCLEO as the engine ECU;
- the PC running the plant, the controller and the operator;
- the Tang as the bridge.

Two costs were found and **accepted on purpose**:

1. **Dead time (F-21).** Everything the ECU does reaches the plant up to H plus a round trip later, estimated then at about 22 ms, about 17 ms more than a real engine. **Mean-speed control stays faithful; per-cylinder dynamics do not.** It is declared in the fidelity contract rather than hidden.
2. **The NUCLEO's clock (F-22).** It is the HSI, measured at −2658 ppm from 29 677 TSC1 frames. It is kept and declared, not soldered.

The protocol was **amended before any code**: start and stop states, a 100 ms link timeout that puts the outputs at rest, CAN to the DUT sent on the bridge's clock, and an error reply for a corrupted request (F-26).

## Building it, step by step

- **Step 0–1:** the specification ([bridge-protocol.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/bridge-protocol.md)) and its codec in `core/` ([#19](https://github.com/Open-Heavy-Machinery/open-tick/pull/19)–[#21](https://github.com/Open-Heavy-Machinery/open-tick/pull/21)).
  - **CRC-16/IBM-3740.**
  - **At an underrun, hold the last setpoint** and mark the run degraded.
  - **A 48-bit crank accumulator.** The first recommendation was 32 bits, until the arithmetic showed only 0.754 rpm per step (F-25): compute resolution before recommending.
- **Step 2:** the gateware ([#22](https://github.com/Open-Heavy-Machinery/open-tick/pull/22)), simulated with Icarus Verilog against the **same C codec** the host uses, with mutations, and the bitstream built twice in CI and compared. **It worked on the board the first time**: no timeout in about 10⁶ steps, every applied setpoint as sent.
- **Step 3:** the hard driver's host side in C, on the board ([#23](https://github.com/Open-Heavy-Machinery/open-tick/pull/23)). This is the detective story of the milestone:
  - **The link is asymmetric (F-27).** Splitting the delay by direction showed that requests arrive within about 30 µs, while **replies wait for a forwarding instant every 5 999.3 µs**. The first cycle estimator had looked at the requests, and so had measured the host's own send rhythm.
  - **Scheduled just before that instant,** the round trip fell from about 6 ms to **0.6–0.8 ms**.
  - **Two more bugs fell out:**
    - setpoints aimed with the symmetric clock offset arrived **3 steps late**, so they are now aimed from the fast direction (F-28);
    - the schedule forgot the bytes' own time on the wire, 3.33 µs per byte (F-29).
  - **With the host in C:** H = 12 holds on a quiet host, but under full load the scheduler wakes a normal thread about 2 ms late, so **H stays 16** (F-33).
  - **F-30.** The first timing campaign ran while the PC was compiling: 17.9 % underruns against 0.047 %. It was discarded and kept aside with a note. **Nothing else runs during a timing measurement.**
- **Step 4:** the hard driver in open-tick's step loop, `otk-flywheel --driver hard` ([#24](https://github.com/Open-Heavy-Machinery/open-tick/pull/24)).
  - It was built on a machine with no board, against a **fake bridge** on a pseudo-terminal that mimics the BL616's cycle, then measured on the board.
  - Every hard run writes a **budget file**: each timing quantity, declared against measured.
  - Two 60 s runs, quiet and loaded, both `ok`, with no underrun. Exit criterion 3 was met.
- **CI got faster on the way** ([#25](https://github.com/Open-Heavy-Machinery/open-tick/pull/25)). The mutation job had grown to 43 minutes (F-42). Each mutation now stops at its first failing test, runs in four shards, and is skipped on docs-only PRs: the same 72 kills in 201 s locally.
- **One rare sample owned a whole bound (F-39).** About one read in 10 000 of the kernel's REALTIME clock was interrupted, making that step's error 19.3 µs against a 10 µs budget. Wide samples are now re-read, then dropped: 1.4 µs quiet, 0.2 µs loaded ([#26](https://github.com/Open-Heavy-Machinery/open-tick/pull/26)).
- **Step 5:** the fidelity contract's checker ([#28](https://github.com/Open-Heavy-Machinery/open-tick/pull/28)). Its open rules were asked before building:
  - **match rows by direction and transport;**
  - **refuse when the bridge leaves a required cell empty** ("a run that cannot be shown faithful is not called faithful");
  - **require logic levels to be equal**, because 5 V into a 3.3 V input damages it.

  The Tang's file holds **measured numbers only**. Exit criterion 4 was met.

## Where it ended

Three of open-tick v0.4's four exit criteria were met. The fourth needed open-crank's ECU in the loop. The maintainer's rule changed from "no release for now" to "**a release is fine when its reason is good**": open-crank had to pin the hard driver in a tag. So open-tick shipped **`v0.4.0-beta.1`** as a GitHub pre-release on 2026-11-28 ([#29](https://github.com/Open-Heavy-Machinery/open-tick/pull/29)), with the label carried in its version string. The final `v0.4.0` came after Level 2 closed the loop (chapter 8).

## Check yourself

<details markdown="1"><summary>1. Why were two spikes run before any protocol was written?</summary>

Every design choice depended on what the BL616 link could do, and nobody knew. The spikes showed a 6 ms round trip at any baud, the full-duplex hang, 448 B per exchange and the H needed under load. The protocol was written around those numbers.
</details>

<details markdown="1"><summary>2. What did splitting the delay by direction reveal, and what did it buy?</summary>

That only the replies wait, for a forwarding instant every 5 999.3 µs, while requests arrive at once (F-27). Scheduling requests just before that instant cut the round trip from about 6 ms to 0.6–0.8 ms.
</details>

<details markdown="1"><summary>3. Why is H still 16 when a C host held H = 12?</summary>

Only on a quiet host. With every CPU busy the Linux scheduler wakes the sender about 2 ms late, and H = 12 gave 1.1 % underruns. H = 16 gave one in 60 000. A real-time scheduling policy might allow less; it is deferred.
</details>

<details markdown="1"><summary>4. How did a timing campaign get discarded, and what rule followed?</summary>

It ran while the PC compiled, giving 17.9 % underruns against 0.047 % on a quiet PC (F-30). It was kept aside with a note, and nothing else may run during a timing measurement.
</details>

<details markdown="1"><summary>5. Why was v0.4.0-beta.1 released before v0.4 was done?</summary>

open-crank's Level 2 work had to pin the hard driver at a tag, and three of four exit criteria were met. A pre-release gave it that tag, with its status in the version string.
</details>

**Sources:** open-tick [docs/bridge-protocol.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/bridge-protocol.md) (including "Measured link"), [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/ROADMAP.md) (v0.4), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/CHANGELOG.md), [docs/measurements/](https://github.com/Open-Heavy-Machinery/open-tick/tree/v0.4.0/docs/measurements); open-tick #19–#29; the project's decision log and findings F-1 to F-45, 2026-11-26 to 28.
