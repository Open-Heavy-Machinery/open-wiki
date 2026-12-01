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
3. It grades each with the oracle, compares every reaction with the reference bench's within one 10 ms step, and reads the worst `mc_step` time over the debugger without stopping the core (4200 cycles, 24.7 µs, on the reference bench).

**BENCH OK** means your bench behaves like the reference one. `watchdog_check.sh` separately proves that a hung controller is restarted by the watchdog and comes back in FAULT (SR-11), using a test-only build that hangs on command.

## Level 2: the engine ECU on the pins

The same NUCLEO, now as the engine ECU, wired to a **Sipeed Tang Nano 20K** running open-tick's bridge. The CAN bus stays as above for TSC1 and EEC1.

| Signal | Direction | On the NUCLEO |
|---|---|---|
| crank (60−2) and cam | Tang → NUCLEO | PA0, PA1: TIM2 input capture |
| six injectors | NUCLEO → Tang | PA8, PA9, PA10 (TIM1), PB4, PB5 (TIM3), PB6 (TIM4): one-pulse outputs |
| four analog sensors | Tang → NUCLEO, through a Sallen-Key filter | ADC pins; two wired, none measured *(planned)* |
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
| `hilrun.py` | the closed loop: plant on the PC at 1 ms, ECU on the board, every Level 2 scenario judged on its criteria. It retries a run that ended not-ok once | about 4 min |

On 2026-11-28 the closed loop passed **29 of 29 criteria**, with the start of injection within 0.0264° (p99) and 0.0301° (max) of its angle ([measurements](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/measurements/2026-11-28-hil/README.md)). One scenario, `crank_tooth_lost`, runs only in memory, because the bridge cannot remove a tooth.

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
- judge only the serial output inside the run's own time window, because the ST-LINK's port replays old lines (F-54).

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

<details markdown="1"><summary>4. Why is the injector output on PA8 and not any free pin?</summary>

It must be a timer channel that can run a one-pulse output started in hardware by the crank edge: PA8 is TIM1_CH1. The choice of each pin is in WIRING-L2.md.
</details>

**Sources:** open-crank [platforms/stm32g4/README.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/platforms/stm32g4/README.md), [WIRING-L2.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/platforms/stm32g4/WIRING-L2.md), [README.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/README.md) (Level 2); open-crank #28–#30 (board automation), #36 (watchdog), #44 (`mc_step` read), #45–#46 (harness), #54–#55 (ECU, closed loop).
