# The bench: the hardware on the desk

Everything in this project runs without hardware first. The bench is where "it builds" becomes "it works": the project's rule is that a build only proves the code links, and **"works" means the board on the bus against the simulator**. This page describes the reference bench and the scripts that drive it.

## Level 1: a board on a CAN bus

| Part | Role |
|---|---|
| **NUCLEO-G431KB** | the device under test: an STM32G431KB (Cortex-M4F, 170 MHz, FDCAN), with an ST-LINK on board for programming |
| **MCP2562FD** transceiver on a breadboard | turns the STM32's logic-level CAN into the bus's differential pair. VDD at 5 V, VIO at 3.3 V |
| **CANable 2.0**-compatible USB-CAN adapter (slcan firmware) | the PC's side of the bus, as `can0` on SocketCAN |
| two 120 Ω terminations | one in the adapter, one at the transceiver |

The bus runs at **250 kbit/s**, sampled at 87.5 %. The board's clock is its internal HSI oscillator (16 MHz, through the PLL to 170 MHz), not a crystal: the crystal's solder bridges are open by default, and the project chose to declare the resulting bias rather than solder (F-22).

**Building the firmware.** There are two paths with the same behaviour:

- **CMake from the repository alone**, the reference for tests and CI. Clock, FDCAN and the linker script are written in the repository. ST's CMSIS, start-up file and HAL are downloaded at pinned versions and never copied in.
- **STM32CubeIDE**, for beginners: only the `USER CODE` zones of a generated project are in the repository, never CubeMX-generated code.

**The bench check, `tools/board/bench.sh`** (about 5 minutes). It answers "is my bench right?":

1. It programs an **echo** firmware and measures the bus round trip: 1000 requests, 0 lost, p99 at most 5 ms.
2. It programs the reference controller and plays all fifteen scenarios, resetting the board before each one.
3. It grades each with the oracle, compares every reaction with the reference bench's within one 10 ms step, and reads the worst `mc_step` time over the debugger without stopping the core (4206 cycles, 24.7 µs, on the reference bench).

**BENCH OK** means your bench behaves like the reference one. `watchdog_check.sh` separately proves that a hung controller is restarted by the watchdog and comes back in FAULT (SR-11), using a test-only build that hangs on command.

**Other machines: `bench.sh --machine`** (v0.5 to v0.7). The same check runs the machines of the table below against the board. Each machine expects its own controller, so the script programs the firmware that machine needs:

| `--machine` | Firmware on the board | What it is | Scenarios |
|---|---|---|---|
| `single` (the default) | `oc-stm32g4-demo` | the reference machine controller (v0.2) | the fifteen in `scenarios/` |
| `twin`, `mixed`, `twin_conflict_a_wins`, `twin_conflict_b_wins` (v0.5) | `oc-stm32g4-demo-claim` | the same controller built with J1939-81: it claims `0x27` and follows its engine by NAME | 4, 3, 1 and 1, in `scenarios/<machine>/` |
| `vessel` (v0.6) | `oc-stm32g4-propulsion` | the reference propulsion controller (`portable/propulsion_ctrl`): it follows the bridge lever and sends OC_ME_TELEGRAPH to the two-stroke engine | 9, in `scenarios/vessel/` |
| `power` (v0.7) | `oc-stm32g4-pms` | the reference power management system (`portable/pms_ctrl`): TSC1 to the four generator sets, two per 10 ms step, and OC_EP_BREAKER to the switchboard | 7, in `scenarios/power/` |

**The crane is not one of them.** `crane` (v0.9) and `crane_mj` (v1.1) need the crane's controller build, `oc-stm32g4-demo-crane`, and a plant the script does not start. Up to v1.3.0, `--machine crane` fell through to the claiming controller and failed every crane scenario. Since [open-crank #112](https://github.com/Open-Heavy-Machinery/open-crank/pull/112) (on `main`, not yet in a release) the script refuses both with exit 2, before it builds or programs anything, and names the tools that run them: `tools/board/hilrun.py --mc-board --machine crane` on the two-board bench, and open-crane's `tools/board_cosim.sh` for `crane_mj` ([platforms/stm32g4/README.md at `4c3109c`](https://github.com/Open-Heavy-Machinery/open-crank/blob/4c3109cc97fc6d287a50a43b1a7611b309c91349/platforms/stm32g4/README.md#the-bench-check)).

A few things change with the machine:

- **How the script knows the board is alive** after a reset: TSC1 from the reference controller; the pump command from the claiming one, which it sends 250 ms after its claim even with no engine on the bus; OC_ME_TELEGRAPH from the propulsion controller, every 100 ms from the start; the PMS's TSC1 to set 1, from its first step.
- **The time it reads:** `pc_step` instead of `mc_step` on the vessel, `pms_step` on `power`.
- **On `power`, the bus load and the queues** (v0.7). After each scenario the script reads the PMS firmware's counters: the deepest point of its own transmit queue, frames it dropped, and received frames lost. It also records the bus with `candump -L`, and `tools/board/busload.py` counts every frame bit by bit, stuff bits included. A dropped or lost frame is a problem in the report.
- **The PC's transmit queue** must hold 32 frames or more on `power`, because the bench sends up to 17 frames in one step. Linux's default is 10, and a short queue loses frames before they reach the bus. The script refuses to start and prints the command: `sudo ip link set can0 txqueuelen 64`.
- **The reactions:** the scenarios of the other machines have no reference reactions yet. The report lists their reactions as "no reference", and BENCH OK then rests on the round trip, every criterion and 0 late steps.

**What the board did with them.**

- **The claiming controller** (2026-12-03): every criterion of every scenario of `twin`, `twin_conflict_a_wins`, `twin_conflict_b_wins` and, after the v0.5.0 release, `mixed`, with 0 late steps. Its worst `mc_step` was 4334 cycles (25.5 µs).
- **The propulsion controller** (2026-12-04): BENCH OK, nine of nine scenarios, 42 of 42 criteria, 0 late steps. Its worst `pc_step` was 3148 cycles (18.5 µs). Right after it, `single` with the reference controller was still BENCH OK.
- **The PMS** (2026-12-05): BENCH OK, seven of seven scenarios, 62 of 62 criteria, 0 late steps. Its worst `pms_step` was 14689 cycles (86.4 µs). With every set running the bus carried 666.5 frames/s, 36.9 % of 250 kbit/s. The firmware's queue held at most 3 frames, with 0 dropped and 0 lost. Right after it, `single` was still BENCH OK.

These are observations, not bounds. One difference with memory is worth knowing. On the board, the controller starts at its own reset, before the bench, so its once-a-second DM1 falls at another point of the second than in memory. A reaction read from that DM1 can differ from the in-memory run by less than a second, always within its criterion (F-86). On `power`, the reactions that wait for a set to synchronise vary by seconds between runs, on `vcan` as on the board, so the board is not their cause. The full tables are in open-crank's measurements: [claim-board](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/docs/measurements/2026-12-03-claim-board/README.md), [mixed-board](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/docs/measurements/2026-12-03-mixed-board/README.md), [vessel-board](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/docs/measurements/2026-12-04-vessel-board/README.md), [power-board](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/docs/measurements/2026-12-05-power-board/README.md).

## Level 2: the engine ECU on the pins

The same NUCLEO, now as the engine ECU, wired to a **Sipeed Tang Nano 20K** running open-tick's bridge. The CAN bus stays as above for TSC1 and EEC1.

| Signal | Direction | On the NUCLEO |
|---|---|---|
| crank (60−2) and cam | Tang → NUCLEO | PA0, PA1: TIM2 input capture |
| six injectors | NUCLEO → Tang | PA8, PA9, PA10 (TIM1), PB4, PB5 (TIM3), PB6 (TIM4): one-pulse outputs |
| four analog sensors | Tang → NUCLEO, through a Sallen-Key filter | ADC pins; two wired, none measured; disconnected for v1.0's runs, the filter to be built on a soldered board *(planned)* |
| ground | | a short, direct wire |

Each signal wire has a 220–330 Ω resistor in series. The full pin map, with why each pin was chosen, is [WIRING-L2.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/platforms/stm32g4/WIRING-L2.md), drawn as WireViz diagrams that CI checks against the tables and against open-tick's pin file.

**One wiring mistake, found by software.** The first wiring had two injector wires crossed (F-46). The harness check found them:

- `oc-stm32g4-wirecheck` drives each injector line with its own pulse width, a multiple of 100 µs;
- `wirecheck.py` reads which width arrives on which capture channel.

So a crossed wire is named by its width, and an open one by its silence. It takes about 15 seconds and runs after any change to the harness.

**The Level 2 scripts.** Each loads the bitstream fresh and programs the firmware it needs:

| Script | What it proves | Time |
|---|---|---|
| `wirecheck.py` | every wire, one by one | about 15 s |
| `ecucheck.py` | the ECU at fixed speeds (200–2400 rpm) with no plant: every injection on its cylinder, its start within 0.5° of TDC − 10°, p99 ≤ 0.1°; EEC1 every 10 ms | about 4 min |
| `hilrun.py` | the closed loop: plant on the PC at 1 ms, ECU on the board, every Level 2 scenario judged on its criteria. It retries a run that ended not-ok once. `--mc` runs the reference machine controller as its own process on the bus (v0.8); `--machine crane` adds a second, simulated engine and the crane, and flashes the claiming ECU (v0.9); `--mc-board` runs the controller on a second board (v1.0, below) | about 4 min |

On 2026-11-28 the closed loop passed **29 of 29 criteria**, with the start of injection within 0.0264° (p99) and 0.0301° (max) of its angle ([measurements](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/measurements/2026-11-28-hil/README.md)). One scenario, `crank_tooth_lost`, runs only in memory, because the bridge cannot remove a tooth.

## Two boards on one bench (v1.0)

From v1.0 a **second NUCLEO-G431KB** joins the bus with its own MCP2562FD: the **Level 1 board**, running the reference machine controller (`oc-stm32g4-demo` on `single`, `oc-stm32g4-demo-crane` on `crane`). The first board stays the **Level 2 board**, the engine ECU on the Tang's pins. `hilrun.py --mc-board` programs both and runs the plant on the PC with no controller on the host: each set of criteria grades its own board.

**Two boards of the same part look the same to the tools** (F-105): the flashing tool programmed whichever ST-LINK OpenOCD found first. Every script in `tools/board/` now takes the board's ST-LINK serial (`--serial`, `OC_STLINK_SERIAL`; `hilrun.py --l1-serial` and `--l2-serial`) and refuses to run with two boards connected and none named. A CTest checks that choice against a fake sysfs, so CI covers it without a board.

**The controller's firmware queues its frames.** In crane mode one step returns up to five frames and the G431's FDCAN has three transmit buffers, so every controller build has a 16-frame software queue in front of them. Once a second the board writes a line on the ST-LINK's virtual COM port: frames sent, the queue's high-water mark, drops and `mc_step`'s worst cycles.

On 2026-12-06, 17 Level 2 scenarios on `single` and `crane` passed every criterion with both boards in the loop; the queue's high-water mark was 3 on `single` and 4 on `crane`, with none dropped. `vessel` and `power` passed on the Level 1 board, and so did the watchdog check ([measurements](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/measurements/2026-12-06-v10-two-boards/README.md)). On the way the Tang's USB link failed over and over, until the harness and the Tang were reseated in the breadboard: see [14. The embedded control API](../history/14-the-embedded-control-api.md).

**The Level 1 board shows the limiter** (v1.3). `oc-stm32g4-demo-crane` lights two LEDs, each through 1 kΩ: green on PB4 below 90 %, red on PB6 blinking from 90 % and steady at the cut, in FAULT or with the sensors stale, both off while it waits for its engine. The board alone shows nothing on a video of the demo; the LEDs show that it is the controller. They are on the Level 1 board only. On the Level 2 board the same pins drive injectors 4 and 6.

## What CI can and cannot do

| CI does | Only a bench does |
|---|---|
| build every firmware with the pinned toolchain; check no CubeMX code got in | program a board and run it |
| run every scenario in memory and on `vcan` | measure the USB-CAN round trip, `mc_step` time, the watchdog |
| simulate the gateware and build its bitstream twice | load the bitstream on a Tang and measure the link |
| test the hard driver against a fake bridge | a hard run on the pins; the BL616's real behaviour |

**There is no self-hosted runner with a board** on purpose. A pull request from a fork would run its code on the maintainer's machine. Board evidence is instead recorded by hand: each run's files and their checksums are committed under `docs/measurements/`, or attached to a release.

**Habits the bench taught** (each is a finding in the history):

- record the USB topology of every link measurement (F-23);
- keep the PC quiet during timing runs (F-30, F-47);
- start every measured run from a freshly loaded bitstream (F-17);
- judge only the serial output inside the run's own time window, because the ST-LINK's port replays old lines (F-54);
- with two boards of the same part, name each by its ST-LINK serial (F-105);
- after reseating the harness, run `wirecheck.py` before anything else: on 2026-12-06 it found the crank and cam swapped and the injectors shifted, made during the reconnection itself.

## Check yourself

<details markdown="1"><summary>1. CI is green. Does that mean the firmware works on the board?</summary>

No. CI proves that it builds and that the logic passes in memory and on `vcan`. "Works" means the board on the bus against the simulator, which `bench.sh` (Level 1) or `hilrun.py` (Level 2) shows on a real bench.
</details>

<details markdown="1"><summary>2. How did software find two crossed injector wires?</summary>

The wirecheck firmware gives each injector line its own pulse width, a multiple of 100 µs. `wirecheck.py` reads which width arrives on which capture channel, so a crossed pair shows up as swapped widths.
</details>

<details markdown="1"><summary>3. Why does the project not run its board tests in CI on a self-hosted runner?</summary>

A pull request from a fork would run arbitrary code on the maintainer's machine. Board runs are done by hand and their evidence is committed.
</details>

<details markdown="1"><summary>4. Why does `bench.sh --machine twin` program a different firmware from the default?</summary>

The two-engine machines expect a controller that claims its address and finds its engine by NAME (J1939-81), and the machine `single` expects one that does not claim. So `twin` needs `oc-stm32g4-demo-claim`, and `single` keeps `oc-stm32g4-demo`. The vessel needs a different controller altogether, the propulsion controller.
</details>

<details markdown="1"><summary>5. Two NUCLEO-G431KBs are plugged in and no serial is named. What does `flash.sh` do, and why?</summary>

It refuses to run. Both boards are the same part, so only their ST-LINK serials tell them apart, and before v1.0 the tool programmed whichever one OpenOCD found first: the engine ECU could end up with the controller's firmware. Naming the board, with `--serial` or `OC_STLINK_SERIAL`, is now required whenever the choice is ambiguous (F-105).
</details>

<details markdown="1"><summary>6. Why is the injector output on PA8 and not any free pin?</summary>

It must be a timer channel that can run a one-pulse output started in hardware by the crank edge: PA8 is TIM1_CH1. The choice of each pin is in WIRING-L2.md.
</details>

**Sources:** open-crank [platforms/stm32g4/README.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/platforms/stm32g4/README.md) (and its [v0.6.0 version](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/platforms/stm32g4/README.md), for `flash.sh demo-claim` and `propulsion`, and its [v0.7.0 version](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/platforms/stm32g4/README.md), for `flash.sh pms`, `--machine power` and the transmit queue), [tools/board/bench.sh](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/tools/board/bench.sh) and [bench_report.py](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.6.0/tools/board/bench_report.py) at v0.6.0 ([bench.sh](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/tools/board/bench.sh) and [busload.py](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.7.0/tools/board/busload.py) at v0.7.0), the measurements of 2026-12-03 to 2026-12-05 linked above, [WIRING-L2.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/platforms/stm32g4/WIRING-L2.md), [README.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/README.md) (Level 2); open-crank #28–#30 (board automation), #36 (watchdog), #44 (`mc_step` read), #45–#46 (harness), #54–#55 (ECU, closed loop), #60 and #62 (the claiming controller on the board), #66 and #69 (the propulsion controller, `vessel` on the board), #77 (the PMS on the board); #112 (`bench.sh` refuses the crane); #100 (the limiter's LEDs, [platforms/stm32g4/README.md at v1.3.0](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/platforms/stm32g4/README.md)); #89 (two boards), with [platforms/stm32g4/README.md at v1.0.0](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/platforms/stm32g4/README.md) ("Two boards on one bench"), [docs/porting.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/porting.md) ("The two-board bench") and [docs/measurements/2026-12-06-v10-two-boards/](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/measurements/2026-12-06-v10-two-boards/README.md).
