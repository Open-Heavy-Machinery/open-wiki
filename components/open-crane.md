# open-crane: the MuJoCo crane

open-crane is the family's crane in [MuJoCo](https://mujoco.org), a physics engine the project does not write. It began as the maintainer's sandbox: a drivable all-terrain mobile crane of the LTM 1400-6.1 class, with its own load moment indicator and a pick-and-place demo. In the family it has three jobs: one per phase of the coupling with open-crank, and a cab to operate that crane:

- **(a) the puppet view** (v0.1): it shows open-crank's crane moving, live from the CAN bus or from a trace, and computes no physics of its own;
- **(b) the peer** (v0.2 and v0.3): MuJoCo computes the mechanics of open-crank's crane, and open-crank turns them into torque on its engine through the load port;
- **(c) the virtual cab** (v0.4): a person operates open-crank's crane from a page in the browser, through a node of its own on the CAN bus, with the instruments a cab shows.

Repository: [Open-Heavy-Machinery/open-crane](https://github.com/Open-Heavy-Machinery/open-crane/tree/v0.4.1). Its plan, with every exit criterion and what met it, is its [ROADMAP](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/ROADMAP.md).

## Two cranes in one repository

| | The sandbox | The family's crane |
|---|---|---|
| Model | `crane.xml`, from `gen_crane.py` | `boom60.xml`, from `gen_boom60.py` (v0.2) |
| Class | LTM 1400-6.1: boom 14.8 to 70 m, on wheels and outriggers | open-crank's `boom60`, LTM 1130-5.1 class: boom 12.7 to 60 m, luffing 1.2° to 82°, the carrier fixed to the ground |
| Who drives it | the keyboard, through `drive_crane.py` and `crane_core.py`'s ramps and LMI | open-crank: the puppet view poses `crane.xml` from the bus; the peer steps `boom60.xml` from the bench's targets |
| Load moment limiter | its own, in `crane_core.py` | open-crank's controller, on the bus |

**Why a second model.** open-crank's reference controller carries its crane's calibration as a constant fitted to `boom60` (F-127). A plant of another shape in front of it would make its limiter read wrong loads and radii. So phase (b) uses a model shaped like `boom60`, with the sandbox's look: every figure of its shape is read from open-crank's `profiles/cranes/boom60.yml`, copied into `ohm/vendor/` and pinned by SHA-256. Bringing the model to the LTM 1400-6.1's published specifications is v0.5 *(planned)*.

**The maintainer's files stay as they are.** `drive_crane.py`, `crane_core.py`, `gen_crane.py` and `crane.xml` are the sandbox's, and no family milestone changes them: a test checks their SHA-256 against `v0.1.0`. Each change to them needs the maintainer's permission, case by case.

## Layout

| Path | Holds |
|---|---|
| `gen_crane.py`, `crane.xml`, `crane_core.py`, `drive_crane.py`, `test_crane.py` | the sandbox: the generator, the model, the control layer, the viewer and its headless checks |
| `ohm/` | what the family needs: the codec for open-crank's three crane messages (`codec.py`), its crane's figures read from the pinned profile (`boom60.py`), the mapping from its crane to the model (`pose.py`), the sources (`sources.py`: the bus or a trace), the peer's crane (`mj_crane.py`), the state's format (`state.py`), the view (`view.py`), and the cab's core and page (`cab.py`, `cab_page.html`) |
| `ohm/vendor/` | files copied from other repositories, pinned: open-crank's `boom60.yml` and open-tick's `otk_cosim.py` |
| `ohm_view.py` | the view: `--trace`, `--can` (v0.1) or `--state` (v0.2), in a window or headless |
| `ohm_cosim.py`, `gen_boom60.py`, `boom60.xml` | the peer and its model (v0.2) |
| `ohm_cab.py` | the virtual cab: a node on the bus and its page on `localhost` (v0.4) |
| `tools/` | the installer and its lock, the fixtures from open-crank, the board scripts of v0.3 (`board_cosim.sh`, `measure_lateness.py`, `measure_view.py`), and `held_cut.py`, the limiter's held cut measured from a run's candump (v0.4.1) |
| `tests/` | `test_ohm.py` (the puppet view), `test_cosim.py` (the peer), `vcan_check.sh` (live on `vcan`), the cab's: `test_cab.py`, `cab_check.py`, `cab_browser_check.py` and `cab_vcan_check.sh`, and since v0.4.1 `test_held_cut.py` and `view_fps_check.sh` (the view's frame rate when stopped by Ctrl+C) |
| `docs/` | [puppet-view.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/puppet-view.md), [cosim.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/cosim.md), [cab.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/cab.md) and the board evidence in `measurements/` |

## Phase (a): the puppet view

`ohm_view.py` listens to open-crank's crane on the bus (OC_CRANE_SENSORS every 20 ms, OC_CRANE_VALVES every 10 ms, EEC1), or replays a trace at 1×, and sets the sandbox model's slew, luff, telescope and hook from it. It never steps the physics in this mode, and it sends nothing. The bus is the contract: open-crank's crane messages are part of its stable API since `v1.0.0`, so phase (a) needed nothing new from open-crank or open-tick.

Two cranes of different classes meet in the mapping: every pose of open-crank's crane fits, except a boom shorter than 14.8 m, which is clipped and flagged. The bus does not carry the reeving, so the view is told it (`--reeving`).

What v0.1 measured: replaying a trace, 3600 rows posed within 1e-13° and 1e-13 m of it; live on CI's `vcan`, 1900 of 1900 poses within the messages' resolution; the stale flag 100.3 ms after the last frame. On the board, against open-crank's `crane_l2` with two NUCLEO-G431KBs and the Tang Nano 20K, the lag from a frame's kernel timestamp to its pose was 28.68 and 24.42 ms at p99, at 34.5 and 40.5 frames per second on a laptop's integrated GPU, with 30 as the threshold: the narrow margin (F-125).

## Phase (b): the peer

The machine `crane_mj` (open-crank v1.1) keeps `crane`'s hydraulics, controller and calibration, and hands the joints to `ohm_cosim.py`. The boundary is the load port's (open-crank's [ARCHITECTURE §4.6](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.1.1/ARCHITECTURE.md)):

- **open-crank keeps the hydraulics:** the pump, the flow sharing, relief, the stalls and the torque on engine A. Each step it sends, per movement, a speed target and a force limit, relief times the movement's displacement, so a stall against relief happens in the physics.
- **MuJoCo keeps the mechanics:** it returns positions, speeds and forces, and the hook's offset from the boom's head, which is the sway.
- **open-tick carries the exchange:** its v0.6 lockstep link over a local socket. The bench owns time; the peer does exactly five MuJoCo steps of 2 ms per 10 ms bench step and reads no clock. A peer that is missing, slow or gone ends the run with a named error, never a guess.

The actuators are velocity actuators clamped to the force limit. Their gains are the stiffest that stay stable at 2 ms with these masses: a hundred times stiffer, a static load diverged within 3 s (F-135). They are a choice for stability, not a hydraulic model. A raise that meets its limit is held where it is by a brake valve, up to 1.5 times the limit, an estimate (F-136).

After each step the peer also sends its whole state in one UDP datagram on localhost, outside the lockstep: nothing waits for it. `ohm_view.py --state` draws it, the sway included, which the bus does not carry.

### v0.2: cut 1, in lockstep in SIL

| What | Measured |
|---|---|
| The model against `boom60`'s geometry and masses | every figure within 1e-4 |
| The limiter's load from MuJoCo's luffing force, five poses from 2 to 40 t | worst +0.33 %, the others within 0.05 % (2 % allowed) |
| The hook's swing period after a slew stop, against 2π√(hang/g) | +0.99 % at 10 m, +0.29 % at 25 m (5 % allowed) |
| Real-time factor | 40 to 52× through the link; 30 to 43× through open-crank's whole bench (10× required) |
| Determinism | one run's states have one SHA-256 on the maintainer's machine and on CI's Ubuntu 22.04 and 24.04, all x86_64; open-crank's eight `crane_mj` traces on CI are identical byte for byte to the reference recorded on the maintainer's machine |

Determinism across machines was measured and recorded, not required: ARM and other MuJoCo builds are not measured.

### v0.3: cut 2, the board against MuJoCo in real time

open-crank's Level 1 controller board (`oc-stm32g4-demo-crane`) on a real CAN bus at 250 kbit/s, against `open-crank-accept --machine crane_mj` paced at the 10 ms step, with the peer and the view on the same PC. The Tang Nano 20K and Level 2 are not in it. All eight `crane_mj` scenarios passed: **101 of 101 criteria.**

| Criterion | Threshold | Measured, eight scenarios |
|---|---|---|
| Each step's lateness | p99 below 1 ms, max below 10 ms | p99 0.218 to 0.247 ms, max 0.297 to 2.560 ms |
| The view from `--state` | 30 fps or more, lag p99 below 50 ms | 115.6 to 133.7 fps on a 144 Hz display, lag p99 8.81 to 9.80 ms |

The first series failed one criterion, Z6, in four scenarios. Z6 checks the controller's limiter against the oracle's, and the oracle compared the board's utilisation with sensors the board had not read yet: on a real bus its valves can leave before its loop has read the newest sensors, and with MuJoCo's crane the utilisation moves up to 50 % in one 20 ms sensor period. Offline, the board matched the last sensors or the ones before within 0.25 % in every frame. The maintainer chose to fix the oracle, in open-crank `v1.1.1`, and the second series passed everything (F-132). The first series is kept as evidence ([the evidence](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/measurements/2026-12-08-board-cosim/README.md)).

## What the physics showed

MuJoCo's crane does things the kinematic one could not, and open-crank's acceptance met them (F-138):

- **A swinging load hides about 2 % from the limiter.** While the boom luffs down, the hook trails the head and the luffing cylinder reads under the load, so the limiter stops the boom at 53.3° where the kinematic crane stopped before 54°. Stopping the boom then raises the cylinder's reading to 117 to 118 %.
- **A slack rope keeps a load on the ground** while the limiter stops the hoist at 100 %.

The maintainer chose to rewrite the two criteria that assumed the kinematic crane, with their reason, rather than relax them. The controller is not changed in v1.1.

## The virtual cab (v0.4)

`ohm_cab.py` is a node on the bus at its own source address, `0x31`, "Cab Controller - Primary" in J1939's preferred-address table. Every 20 ms it sends open-crank's OC_CRANE_LEVERS (four axes) and OC_OPERATOR (the hand throttle and the fault reset), as the bench would. It needs open-crank [`v1.2.0`](https://github.com/Open-Heavy-Machinery/open-crank/releases/tag/v1.2.0)'s free operation: run with `--cab 0x31`, open-crank's bench leaves the levers to that address and grades only what must hold whatever the operator does ([docs/acceptance.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.2.0/docs/acceptance.md#free-operation-v12)). It uses no message of its own and nothing from open-crank's `portable/`: any node that speaks the documented messages could do the same.

Its page is served on `localhost` only, with Python's standard library: the state reaches it by Server-Sent Events, and the controls come back by POST.

- **The controls:** two master switches, as sliders and keys, a hand throttle and a fault reset. The layout follows real cabs' operating manuals, which are cited, and no brand's design is copied.
- **The instruments**, read from the bus only:
  - engine speed, coolant and oil pressure;
  - the DM1 lamps;
  - the load, the radius and the boom;
  - the limiter's bar, with its warning, its cut and a buzzer;
  - each message's age, with a stale flag at 100 ms for the fast messages and at three periods for the slow ones.
- **A quiet page:** if the page goes quiet (closed, hidden or frozen), the cab sends neutral levers.
- **One page has the controls** (v0.4.1): any other page opened on the same cab is read-only until it takes them, or until the first has been silent for 2 s. On the board, a forgotten second tab had posted neutral levers that released the held cut.
- **Bus down** (v0.4.1): if the interface goes down or away, the page says so and the cab reopens its socket when it is back. Before, its receive thread died and the page showed nothing wrong.
- **Controller lost** (v0.4.1): after 300 ms without a frame from the controller, the page greys out the limiter's bar and lamps and the controller's fault lamp, which only the controller can tell.

| Criterion | Threshold | Measured on `vcan` |
|---|---|---|
| A lever reaches its spool in the controller's OC_CRANE_VALVES | within 40 ms | 9.0 to 9.3 ms on `crane`, 1.6 to 1.7 ms on `crane_mj` |
| A quiet page gives neutral levers | within 200 ms | 150.2 to 168.9 ms in ten runs |
| Each instrument against the frame it came from | within the message's resolution | every value, 40 random per message, within half its step |
| Luffing down with 20 t, from the cab's own controls | warning at 90 %, cut and buzzer at 100 % | `crane`: 90.0 % and 100.0 %; `crane_mj`: 90.5 % and the cut, the luff spool 0 throughout the stop |

Every run, stopped with Ctrl+C, passed open-crank's 15 criteria.

**What the cab showed with MuJoCo.**
- When the boom stops at the cut, the luffing cylinder's pressure jumps from about 203 to 252 bar, and the utilisation reaches the message's 125 %.
- When it falls back below 100 %, the controller leaves its stop. The lever is still held, so the boom luffs down again, to the next cut: in the `vcan` run the limiter's state changed twice in 2 s.
- open-crank's acceptance passes it, because the cut does hold from 100 %.
- On the kinematic crane the cut holds with no spike.
- open-crane reported it and left the choice to open-crank's controller. open-crank [`v1.3.0`](https://github.com/Open-Heavy-Machinery/open-crank/releases/tag/v1.3.0) now holds the cut until the lever returns to neutral (SR-43), and the cab's check requires the luff spool at 0 while the lever is held ([docs/cab.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/cab.md#what-the-cab-showed)).

The cab is the first piece of the maintainer's demo that open-crane holds. It ran on the board on 2026-12-08, with the maintainer at the cab, open-crank's Level 1 board as the controller and MuJoCo's crane as the peer ([cut 1](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/measurements/2026-12-08-demo-cut1-board/README.md), [again on v1.3.0](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/measurements/2026-12-08-demo-v130-board/README.md)). With one page of the cab, no held cut reopened. What the runs taught became v0.4.1 and the steps "[On the board](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/cab.md#on-the-board)".

## What Level 2 will have to resolve

v0.3 ran at the bench's 10 ms step. Level 2 runs open-tick's hard loop at 1 ms, with the Tang turning the engine ECU, and the worst lateness measured in v0.3 (2.9 ms, in the first series) is more than a whole 1 ms step. So the crane cannot be stepped in lockstep with that loop as it is here. Left for a design session of its own *(planned)*: the step, what the engine's plant sees of a 10 ms crane beside a 1 ms loop once lockstep is given up, and the peer's share of open-tick's budget. See [15. MuJoCo and the cab](../history/15-mujoco-and-the-cab.md) and [16. What comes next](../history/16-whats-next.md).

## The checks that guard it

CI runs on Ubuntu 22.04 and 24.04, on a clean machine:

- **the installer:** everything in `~/.cache/open-crane/`, its own venv, every dependency pinned by SHA-256 and checked against PyPI, CPython 3.10 to 3.12, no sudo; the launcher it prints ignores `PYTHONPATH` (F-121);
- **the sandbox's checks** (`test_crane.py`) and its viewer's self-test under a virtual display;
- **the puppet view:** replay and stale headless, its window with every input callback driven (F-120), its frames with EGL;
- **the peer:** `tests/test_cosim.py`, v0.2's criteria, with tolerances written in the test before measuring;
- **live on `vcan`** against open-crank `v1.0.0`: the view's poses against the trace, and open-crank's traces byte-identical with the view attached. This last check can flake when a paced step wakes late (F-140);
- **the cab** (Ubuntu 24.04): live on `vcan` against open-crank `v1.3.0`, built from its tag, on `crane` and on `crane_mj` with this repository's peer, and its page driven in headless Chrome. Since v0.4.1 also two pages at once, and `vcan0` deleted and set down in the middle of a run. `tests/test_cab.py` and `tests/test_held_cut.py` run on both Ubuntu versions, and the view's frame rate after Ctrl+C in the `vcan` job.

Not in CI: the board runs. Their procedure is `tools/board_cosim.sh`, and their evidence, with every file's md5 and the serials masked, is in `docs/measurements/`.

## Releases

| Version | What it added | With |
|---|---|---|
| [v0.1.0](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.1.0) (2026-12-07) | phase (a): the puppet view, from the bus or a trace; the installer and CI; measured on the two-board bench | open-crank `v1.0.0` |
| [v0.2.0](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.2.0) (2026-12-08) | phase (b), cut 1: `boom60.xml`, the peer `ohm_cosim.py`, the view `--state`; determinism across machines recorded | open-crank [`v1.1.0`](https://github.com/Open-Heavy-Machinery/open-crank/releases/tag/v1.1.0), open-tick `v0.6.0` |
| [v0.3.0](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.3.0) (2026-12-08) | phase (b), cut 2: the Level 1 board against MuJoCo in real time, 101 of 101 criteria; the board scripts | open-crank [`v1.1.1`](https://github.com/Open-Heavy-Machinery/open-crank/releases/tag/v1.1.1) |
| [v0.4.0](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.4.0) (2026-12-08) | the virtual cab: `ohm_cab.py` and its page, at `0x31` on the bus; its checks live on `vcan` in CI | open-crank [`v1.2.0`](https://github.com/Open-Heavy-Machinery/open-crank/releases/tag/v1.2.0) |
| [v0.4.1](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.4.1) (2026-12-09) | a patch from the board: one page has the controls, bus down, controller lost, the view's fps after Ctrl+C, the steps "On the board", `tools/held_cut.py` | open-crank [`v1.3.0`](https://github.com/Open-Heavy-Machinery/open-crank/releases/tag/v1.3.0) |

## Check yourself

<details markdown="1"><summary>1. Why does phase (b) not use the sandbox's LTM 1400-6.1 model?</summary>

open-crank's reference controller carries its crane's calibration as a constant fitted to `boom60` (F-127). In front of a crane of another shape its limiter would read wrong loads and radii. A `boom60`-shaped model, every figure read from open-crank's profile, fits the calibration by construction. Making the calibration configurable would change the controller's portable code, and was left out of phase (b).
</details>

<details markdown="1"><summary>2. Where does the stall against relief happen: in open-crank's C or in MuJoCo?</summary>

In MuJoCo. open-crank sends each movement a force limit, relief times the movement's displacement, and MuJoCo clamps its actuator to it, so a movement that needs more force than relief stops in the physics. A raise that stops there is held by the peer's brake valve, up to 1.5 times the limit, so the force it answers goes above the limit: open-crank sees the pressure above relief, and its hydraulics stall the movement from the next step (F-136).
</details>

<details markdown="1"><summary>3. On the board, Z6 failed in four scenarios. Was the controller wrong?</summary>

No. Offline, the board's utilisation matched the oracle's from the last sensors or the ones before within 0.25 % in every frame. The oracle had paired the board's valves with sensors the board could not have read yet, which only happens on a real bus. In memory the controller reads the sensors in the same step, so it had never shown. open-crank `v1.1.1` fixed the oracle.
</details>

<details markdown="1"><summary>4. The state view shows the hook's sway. Why can the puppet view of v0.1 not show it?</summary>

The puppet view reads only the bus, and no message on the bus carries the hook's offset. The state view reads the peer's whole state, sent over UDP on localhost after each step.
</details>

<details markdown="1"><summary>6. The page that drives the cab is closed while a lever is held. What stops the crane?</summary>

The cab. Its page posts the controls every 50 ms, and after 150 ms without one, the cab sends neutral levers: measured within 200 ms. If `ohm_cab.py` itself stops, nothing is sent, and open-crank's controller counts levers older than 200 ms as 0. The crane never keeps moving on a lever nobody is holding. The same holds if the bus goes down: since v0.4.1 the page says so, and the controller, with no fresh levers, counts them as 0.
</details>

<details markdown="1"><summary>5. Why can MuJoCo's crane not simply be put into Level 2's loop as it is?</summary>

Level 2's hard loop steps every 1 ms, and the worst lateness measured with the peer at 10 ms on the board was 2.9 ms. A Python peer in lockstep with the 1 ms loop would miss deadlines. Running the crane at 10 ms beside it gives up lockstep, and with it the determinism measured in v0.2, so it needs a design of its own.
</details>

**Sources:** open-crane [README.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/README.md), [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/ROADMAP.md) (v0.1 to v0.4, their exit criteria), [docs/puppet-view.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/puppet-view.md), [docs/cosim.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/cosim.md), [docs/cab.md](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/cab.md), [docs/measurements/2026-12-07-board-view/](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/measurements/2026-12-07-board-view/README.md), [docs/measurements/2026-12-08-board-cosim/](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/measurements/2026-12-08-board-cosim/README.md), its [`v0.2.0`](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.2.0) [`v0.3.0`](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.3.0) and [`v0.4.0`](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.4.0) releases ([#6](https://github.com/Open-Heavy-Machinery/open-crane/pull/6), [#8](https://github.com/Open-Heavy-Machinery/open-crane/pull/8), [#11](https://github.com/Open-Heavy-Machinery/open-crane/pull/11)); open-crank [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.1.1/ARCHITECTURE.md) §4.6, [docs/acceptance.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.1.1/docs/acceptance.md) ("The crane with MuJoCo"), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.1.1/CHANGELOG.md) (v1.1.0, v1.1.1); open-crank [docs/acceptance.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.2.0/docs/acceptance.md#free-operation-v12) at `v1.2.0` ("Free operation").
