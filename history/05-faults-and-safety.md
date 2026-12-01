# 5. Faults and safety (2026-11-25)

**Covers:** open-tick v0.3, "Transport faults"; open-crank v0.3, "Robustness on the board", released as `v0.3.1`. **Before:** [4. Automation and verdicts](04-automation-and-verdicts.md). **Next:** [6. The bus view](06-the-bus-view.md).

## The problem

Until v0.3 the only faults were blunt ones: "the controller's frames are all lost", "the engine stops transmitting". Real buses fail in subtler ways:

- a frame arrives late;
- frames jitter;
- one frame in three is lost;
- a node goes bus-off;
- a byte is corrupted.

A controller that is robust to the blunt faults may still be fooled by these. And nothing said, in one place, **what "safe" means** for the reference controller, or which test proves each part of it.

v0.3 was split into three steps, as v0.2 had been:

1. transport faults in open-tick, for every application;
2. fault scenarios and numbered safety requirements in open-crank;
3. the board: a watchdog, the engine's diagnostics, and an integrity check on TSC1.

## Step 1: a link stage in open-tick

A **link** sits on the path of frames in one direction ([open-tick #12](https://github.com/Open-Heavy-Machinery/open-tick/pull/12), [link-faults.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/link-faults.md)). Six faults are switched on by scenario signals: `fault.link.<name>.drop`, `.drop_one_in`, `.delay_ms`, `.jitter_ms`, `.corrupt` and `.bus_off`. Jitter comes from a PRNG seeded by the application, so free-run stays byte-identical run to run.

The design was proposed, then approved with **four changes**. Each makes the simulation closer to a real bus:

1. **Names follow the convention:** fault signals start with `fault.`.
2. **`corrupt` takes its byte from the scenario.** The first proposal always flipped the last byte. In TSC1 the last byte *is* the counter and checksum, so flipping it would be caught by a receiver that checks only the counter. That would prove nothing about whether the checksum covers the data.
3. **A frame never overtakes an earlier frame with the same identifier.** The first proposal let jitter reorder anything. On a real CAN bus, one sender's frames with the same id stay in order; only different ids can be reordered by arbitration.
4. **A constant delay is undetectable by arrival time.** The flywheel example showed it: its controller judges freshness by when frames arrive. A 300 ms delay leaves a 300 ms gap at the start. Then frames flow every 10 ms again, and the controller happily drives on 300 ms old data. **Only a counter or a timestamp in the frame can reveal it.** That observation became the argument for TSC1's counter in step 3.

Mutations went from 19 to 27, one per fault plus the order rule and the filter. Tag open-tick **`v0.3.0`**.

## Step 2: fault scenarios and the safe state

open-crank's bench got two links ([#33](https://github.com/Open-Heavy-Machinery/open-crank/pull/33)): `mc` (controller → machine) and `engine` (engine → controller). Four scenarios use them:

| Scenario | Fault | What a controller must do |
|---|---|---|
| `engine_status_delay` | EEC1 arrives 300 ms late | fault and stay faulted (latched) until the reset, even after the frames flow again |
| `engine_status_jitter` | up to 150 ms of jitter, below the 200 ms timeout | **not** fault |
| `speed_command_intermittent` | one in three of the controller's frames lost | **not** fault |
| `mc_bus_off` | the controller's direction goes bus-off | release, as for a lost command |

**Two of them require that the controller does *not* fault.** A controller that faults on every late frame stops the machine for nothing, and operators who keep resetting false faults stop trusting real ones.

**[docs/safety.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/safety.md)** defines the **safe state**: override released and pump at 0. It then gives numbered requirements, **SR-1 to SR-9** at first, each with a sentence, a reason and the tests that check it.

- A criterion that checks one starts its text with `SR-n: `. The prefix was put in the text so that open-tick's criteria format did not have to change.
- `tools/check_requirements.py` fails in CI if a requirement is checked by nothing, or a test cites one that does not exist.

**A limit stated honestly.** No one-line controller mutant can fail "keep control while one frame in three is lost". Losing one frame in three is invisible to a controller sending every 10 ms, because the engine never times out. The mutant for that scenario became "sends only every 150 ms", which the pump criterion kills. The docs say so rather than force a fake kill.

## Step 3: the board, in four pull requests

Each PR was verified on the board with `bench.sh` before the next. For this milestone `portable/` could be touched, on one condition: every PR says in plain text what changed there and why.

- **3a, board references for the new scenarios** ([#34](https://github.com/Open-Heavy-Machinery/open-crank/pull/34)).
- **3b, TSC1's counter and checksum** ([#35](https://github.com/Open-Heavy-Machinery/open-crank/pull/35)).
  - **The finding behind it (F-10):** before the checksum, the new `speed_command_corrupt` scenario drove the engine to **2194.6 rpm against a 2100 rpm target**, and the controller stayed in RUN, unaware.
  - The fix is J1939-71's counter and checksum in TSC1's byte 7. The engine refuses a wrong checksum or a **repeated** counter, but accepts a **jump**, because lost frames make the counter jump.
  - The oracle's `tsc1_intact` requires exactly +1, because it sees every frame the DUT sends.
  - A controller written before v0.3.1 now fails criterion G3. That was intended: the scenario's trace changed on purpose, which is why the `behaviour-change` label exists.
- **3c, the watchdog** ([#36](https://github.com/Open-Heavy-Machinery/open-crank/pull/36)). An independent watchdog (IWDG, 100 ms, below the engine's 200 ms timeout) restarts a hung controller. Then the choice:
  - **Option A**, resume when the engine is confirmed running;
  - **Option B**, start in FAULT and wait for the operator. **B was chosen** (SR-11): a restart caused by a hang is a fault like any other, and resuming on its own would hide it.

  The hang itself exists only in a test build, `oc-stm32g4-demo-hangtest`, triggered by a test-only frame. CI checks that the hang is in that ELF and not in the reference. On the board, an option-A variant fails the criterion: the test bites.
- **3d, the engine's DM1 and limp-home** ([#38](https://github.com/Open-Heavy-Machinery/open-crank/pull/38)):
  - **red stop lamp:** FAULT, and no RUN while it is on (SR-12);
  - **amber lamp:** limp home to 1200 rpm and 50 % pump, smoothly, not latched (SR-13);
  - **two codes at once:** the DM1 travels as a **BAM**, so the controller reassembles it, dropping a piece out of order or later than 750 ms.

**A CI fix on the way** ([#37](https://github.com/Open-Heavy-Machinery/open-crank/pull/37)). `main` went red once because one step on a slow CI runner was late, although every criterion passed (F-9). `accept_vcan.sh` now reruns an INVALID scenario once and never reruns a FAIL. `bench.sh` on a board does not retry.

## Where it ended

Fifteen scenarios and thirteen safety requirements, each traced to its tests, passed on `vcan` and on the board. There is **no open-crank `v0.3.0`**: step 2 was not released on its own, so the milestone shipped as **`v0.3.1`** (2026-11-25), with 52 files of board evidence in its release ([#39](https://github.com/Open-Heavy-Machinery/open-crank/pull/39)).

The controller's **own** DM1 was planned for v0.3.1 but was deferred. Its encoders would have needed MISRA deviations in `portable/`. It came in v0.3.3 (chapter 6).

## Check yourself

<details markdown="1"><summary>1. Why must `corrupt` flip a byte the scenario chooses, not always the last one?</summary>

In TSC1 the last byte holds the counter and checksum. Flipping it would be caught by a counter check alone, so it would not prove that the checksum covers the data bytes.
</details>

<details markdown="1"><summary>2. Why can a constant delay not be detected by when frames arrive?</summary>

After the first gap, frames arrive at their normal rate, just old. Only a counter or a timestamp inside the frame reveals the delay. open-crank's `engine_status_delay` is caught by the 200 ms EEC1 timeout during the initial gap, and the fault must then stay latched.
</details>

<details markdown="1"><summary>3. Why does the engine accept a TSC1 counter that jumps, while the oracle's `tsc1_intact` requires exactly +1?</summary>

The engine sees frames after the bus, where losses make the counter jump. The oracle sees every frame the DUT sent, so any step other than +1 is the DUT's own error.
</details>

<details markdown="1"><summary>4. Why does the controller start in FAULT after a watchdog reset?</summary>

A restart caused by a hang is a fault like any other (SR-7, SR-11). Resuming on its own would hide the hang from the operator, and the same hang could repeat.
</details>

<details markdown="1"><summary>5. Why is there no open-crank v0.3.0?</summary>

Step 2 of the milestone (#33) was not released on its own. The whole milestone shipped as v0.3.1 after the board steps.
</details>

**Sources:** open-tick [docs/link-faults.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/link-faults.md), [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/ROADMAP.md) (v0.3); open-crank [docs/safety.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/safety.md), [docs/acceptance.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/acceptance.md), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/CHANGELOG.md) (v0.3.1); open-tick #12–#13, open-crank #33–#39; the project's decision log and findings F-9, F-10, 2026-11-25.
