# War stories

The findings that teach the most, told as stories: what was seen, how the cause was found, and what changed because of it. Each is a line in the [catalogue](README.md); the era it belongs to is in the [history](../history/).

## The themes

The 62 findings fall into a handful of themes. Each theme left the project with a habit.

| Theme | Findings | The habit it left |
|---|---|---|
| **A small USB chip sets the architecture** | F-1, F-2, F-13, F-14, F-18, F-27, F-56, F-58 | measure a link before designing on it, and split its delay by direction |
| **Two clocks on one axis** | F-15, F-28, F-37, F-39, F-45 | publish a measured bound per run, never a constant |
| **Timing on a Linux host that is not real-time** | F-16, F-30, F-33, F-41, F-47, F-59 | a quiet machine for measurements; enough look-ahead for a loaded one |
| **Fidelity has a price** | F-3, F-5, F-21, F-55, F-61 | declare what a run cannot reproduce, and correct the declaration when the board disagrees |
| **The reference board's clock** | F-22, F-49 | declare a bias rather than hide it or solder it away |
| **A spec meets the code** | F-4, F-10, F-19, F-25, F-26, F-50 | check a design against the code; compute before recommending; test the worst case |
| **Evidence you can trust** | F-17, F-23, F-24, F-43, F-44, F-48, F-60, F-62 | a number comes from its source, a result from a script, an instrument from a known state |
| **Tests that can fail, and fail for the right reason** | F-9, F-34, F-36, F-40, F-42, F-51 | a survivor is a missing test or an equivalent mutant; a flaky test lies about its kills |
| **Tools differ between machines** | F-12, F-31, F-32, F-52, F-54 | CI is the reference; compare content when bytes cannot match |
| **An agent's own slips** | F-6, F-7, F-8, F-20, F-35, F-38, F-53 | each one became a written rule (see [How it was built](../how-it-was-built.md)) |

## Ten stories

### 1. The link that only waits one way (F-14 → F-27 → F-28 → F-29)

**Seen.** In spike 2 the round trip over the Tang's USB link was "about 6 ms". With one exchange every 10 ms, though, it ranged from **0.26 ms to 6.2 ms**, depending on when the request was sent (F-14). Something inside the BL616 seemed to run on a ~6 ms cycle.

**The wrong turn.** The first estimate of that cycle looked at when *requests* arrived. It found a "period" of about 6 ms, which was in fact the host's own sending rhythm.

**The cause.** Splitting each exchange's delay by direction told the truth (F-27):

- request to bridge (T2 − T1) spread over about **30 µs**;
- bridge to host (T4 − T3) spread over **0–6 ms**, on a grid of **5 999.3 µs**.

Requests arrive at once; only replies wait for the BL616's next forwarding instant.

**What changed.**

- The host now estimates the cycle from reply arrivals and times each request to land just before the instant. The round trip fell to **0.6–0.8 ms**.
- Two more bugs fell out of the fix:
  - setpoints aimed with the usual symmetric clock offset arrived **three steps late**, because half the reply's wait biased it. They are now aimed from the fast direction, T2 + (now − T1) (F-28);
  - the schedule had forgotten that the bytes themselves take time on the wire, 3.33 µs each at 3 Mbaud (F-29).

**The habit:** before modelling a link's delay, split it by direction.

### 2. A firmware, not a wire, decides the architecture (F-1, F-2)

The round trip was about 6 ms at **every** baud rate from 115 200 to 3 000 000. A delay that does not shrink with a faster wire belongs to the firmware, not the wire. And pushing data both ways at once made the BL616 lose bytes and then hang until it was unplugged.

Those two facts produced the whole v0.4 architecture: the bridge keeps time, the host computes ahead, and only the host starts a ping-pong exchange. They also named the one upgrade that would be worth new hardware: a different USB chip, parked until a limit justifies it.

### 3. The delay that was declared too short (F-55)

The design declared that the plant learns of an injection after the look-ahead plus a round trip, **17.3 ms**, and the in-memory model used 17 steps. On the board, captures arrived **29–30 ms** late, and the plant counted the late ones as misfires.

The derivation had missed two waits:

- the plant runs up to one more step ahead at the next exchange;
- a capture waits for the next forwarding cycle *and* the reply that carries it.

With 30 steps, the in-memory loop reproduced the board's `hoist_step` release, **18.33 s against 18.37 s**. The declaration became **(H + 1) × step + 2 × cycle + round trip = 31.2 ms**, and the criteria limits were re-derived from the corrected model.

**The board is the final judge, and a declaration is corrected, not defended.**

### 4. 2194.6 rpm from one corrupted byte (F-10)

A new scenario corrupted one data byte of the controller's speed request on its way to the engine. The CAN CRC was intact, because the corruption happened before it was computed. The engine believed the frame and went to **2194.6 rpm against a 2100 rpm target**, and the controller, which only sees what it sent, stayed in RUN.

J1939-71 has the answer: a message counter and checksum in TSC1's last byte. With it, the engine refuses the corrupted frame as if it were lost, and the controller releases because the engine stops honouring it. It became safety requirement SR-10 and a criterion in every scenario.

### 5. The counter that said zero (F-17)

Spike 2's buffer test reported **0 underruns**, which looked perfect. But the counter had been saturated at **65 535** by an earlier manual test, so its difference was always zero. Since then, every measured run starts from a freshly loaded bitstream, and no counter's difference is trusted near its maximum.

**An instrument must be shown to start from a known state before its reading means anything.**

### 6. The FIFO that synthesis deleted (F-19)

The gateware's setpoint FIFO was optimised away by yosys **without a warning**, because nothing read its data. The bridge still "worked": its counters moved from the pointers alone. The resource report showed one block RAM where two were expected.

Two habits followed:

- every reply now carries the setpoint the bridge **actually applied**, and the host checks it against what it sent;
- the resource report is compared with the design.

### 7. The quiet run that wasn't (F-30, F-47)

- The first hard-driver campaign gave **17.9 %** underruns where a quiet machine gave **0.047 %**. The PC had been compiling during the run. The data was kept apart with a note and never used.
- Another day, a game was found using about 1.5 CPUs just before a timing run.

**Nothing else runs during a timing measurement, and that is checked, not assumed.**

### 8. One sample in ten thousand owns the bound (F-39)

The error of mapping the kernel's REALTIME clock onto MONOTONIC was budgeted at 10 µs and measured at **19.3 µs**. It was not systematic. About one read in 10 000 is interrupted for 12–20 µs, and a bound defined as a maximum is set by its single worst sample. A sample whose two REALTIME reads are more than 2 µs apart is now read again, then dropped and counted. The error fell to **1.4 µs** quiet and **0.2 µs** loaded.

**A max-based bound needs a rule for outliers, stated in the open.**

### 9. Sixteen milliseconds of insurance (F-16, F-33, F-59)

How far ahead must the host compute?

- With every CPU busy, H = 8 ms ran out of setpoints. With the host rewritten in C, H = 12 held on a quiet machine but gave 1.1 % underruns under load: the Linux scheduler wakes a normal thread about 2 ms late at p99.
- **H = 16** held under load (one underrun in 60 000), and it is the default.
- The cost is dead time, which is why per-cylinder fidelity is out of reach (F-21).
- Even so, about one 1 ms run in four ends `degraded` (F-59). A real-time scheduling policy might fix it; it needs a system limit raised and has not been measured.

### 10. Fake worlds hide real bugs (F-34, F-36)

Mutation testing found what the tests could not:

- **Two simulated UARTs sharing one perfect clock** hid a sampling bug that a real link, with its clock skew, would expose. A test with the sender's clock off by ±3 % killed that mutant.
- **A fake bridge that always applied what it was sent** meant no test ever checked that the host notices a wrong setpoint. The fake learned to apply a wrong one on command.

**A simulation's idealisations are where bugs hide. A surviving mutant is either a missing test or an equivalent mutant, and the project writes down which.**

## Honourable mentions

- **F-25:** the first crank encoding, recommended without doing the arithmetic, resolved only 0.754 rpm. 48 bits fixed it.
- **F-46:** two crossed injector wires were named by their pulse widths before anyone fetched a multimeter.
- **F-50:** "sync within 3 revolutions" was 3.4 in the worst case. A sweep test caught it.

## Check yourself

<details markdown="1"><summary>1. How did splitting the delay by direction change the bridge's design?</summary>

It showed that only replies wait for a forwarding instant (F-27). Requests could then be timed to arrive just before it, cutting the round trip from about 6 ms to under 1 ms, and setpoints were aimed from the fast direction (F-28).
</details>

<details markdown="1"><summary>2. Why did a counter reading of zero underruns mean nothing in spike 2?</summary>

The 16-bit counter was already saturated at 65 535 from an earlier test, so its difference was always zero. Runs now start from a fresh bitstream, and no counter near its maximum is trusted (F-17).
</details>

<details markdown="1"><summary>3. What is the general lesson of F-39?</summary>

A bound defined as a maximum is set by its single worst sample. If rare outliers are not the quantity being bounded, they need an explicit, documented rule (retry, then drop and count).
</details>

<details markdown="1"><summary>4. What did F-55 reveal about the relationship between the model and the board?</summary>

The model's dead time was wrong; the board's measurement corrected it. With the corrected delay, the in-memory model reproduced the board's behaviour to within 40 ms on `hoist_step`'s release, and the declaration and the criteria limits followed the measurement.
</details>

**Sources:** the project's findings log, kept by the maintainer; open-tick [docs/bridge-protocol.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/bridge-protocol.md) ("Measured link", §2, §4.1, §5), [docs/measurements/](https://github.com/Open-Heavy-Machinery/open-tick/tree/v0.4.0/docs/measurements); open-crank [docs/safety.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/safety.md) (SR-10), [docs/parameters.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/parameters.md).
