# 15. MuJoCo and the cab (2026-12-07 to 09)

**Covers:** the coupling with [open-crane](../components/open-crane.md), the family's MuJoCo crane, in two phases: the puppet view (open-crane `v0.1.0`) and the co-simulation (open-tick `v0.6.0`, open-crank `v1.1.0` and `v1.1.1`, open-crane `v0.2.0` and `v0.3.0`). Then the first pieces of the maintainer's demo: free operation (open-crank `v1.2.0`), the virtual cab (open-crane `v0.4.0`), the cut held until the lever returns (open-crank `v1.3.0`) and the cab's patch from the board (open-crane `v0.4.1`). open-rig did not change. **Before:** [14. The embedded control API](14-the-embedded-control-api.md). **Next:** [16. What comes next](16-whats-next.md).

## The problem

At v1.0 the crane moved, but only as open-crank computed it: a kinematic chain with one largest moment and one largest load per boom length, no sway, no deflection, nothing that pushes back. The ROADMAP had always left that to a 3D engine, after v1.0. open-crane was already public since 2026-12-05: the maintainer's own MuJoCo crane, an LTM 1400-6.1-class model driven from the keyboard, with its own load moment limiter. The question was how to put it in front of open-crank's controller without breaking what v1.0 had just frozen. That meant the embedded control API, the bus interface, and every trace byte-identical.

## The design: two phases, the cheaper one first

The coupling was planned on 2026-12-07 in two phases, in open-crank's and open-crane's ROADMAPs:

- **(a) visual only, one way.** open-crane poses its model from open-crank's crane, live from the bus or from a trace. It listens and sends nothing, so it works the same in SIL and on the board. It needs nothing new from open-crank or open-tick, because the crane's messages are part of the stable API since `v1.0.0`.
- **(b) co-simulation.** MuJoCo computes the crane's mechanics and returns them to the plant through the load port that v0.7 wrote down. It gets a design of its own after (a), and the board only if a design shows it fits.

**Why this order.** (a) proves the bus is enough to draw the crane, at no cost to the other repositories. (b) is where the risk is: an engine the family does not write, inside a loop whose determinism every test relies on. A browser view in open-rig and a live bridge from open-tick (Track V) were also on the table. The maintainer deferred them, not dropped them, after (a).

## Phase (a): the puppet view (`v0.1.0`, 12-07)

`ohm_view.py` reads OC_CRANE_SENSORS, OC_CRANE_VALVES and EEC1 and sets the model's slew, luff, telescope and hook. Two cranes of different classes meet in the mapping: open-crank's is LTM 1130-5.1 class, so a boom shorter than 14.8 m is clipped and flagged. On the two-board bench, with open-crank's crane at Level 2, the view followed with a lag p99 of 28.68 and 24.42 ms, at 34.5 and 40.5 frames per second against a minimum of 30. That was the narrow margin, on a laptop's integrated GPU (F-125).

## Phase (b): the peer

**The boundary is the load port's.** The design of 2026-12-07 split the crane where open-crank's plant already ends:

- **open-crank keeps the hydraulics:** the pump, the flow sharing, relief, the stalls and the torque on engine A. Each step it sends, per movement, a speed target and a force limit.
- **MuJoCo keeps the mechanics:** positions, speeds, forces, and the hook's offset from the boom's head, which is the sway.
- **open-tick carries the exchange.** open-tick v0.6 is a lockstep co-simulation link over a local socket. The bench owns time, and the peer reads no clock. A peer that is missing, slow or gone ends the run with a named error, never a guess.

So the controller and its embedded API did not change, and neither did any earlier machine: open-crank `v1.1.0` adds `OC_LOAD_EXTERNAL` and a machine, `crane_mj`, and every earlier trace stayed byte-identical to `v1.0.0`'s.

**A second model, shaped like open-crank's.** The reference controller carries its crane's calibration as a constant fitted to `boom60` (F-127). A plant of another shape would make its limiter read wrong loads. So open-crane v0.2 generates `boom60.xml`, every figure read from open-crank's pinned profile, and leaves the maintainer's `crane.xml` untouched (a test checks its SHA-256).

**Cut 1, in lockstep in SIL** (open-tick `v0.6.0` on 12-07; open-crank `v1.1.0` and open-crane `v0.2.0` on 12-08):

- the link's round trip was about 10 µs with the Python peer, about 2 % of MuJoCo's 420 µs step;
- the limiter's load from MuJoCo's luffing force agreed within 0.33 % from 2 to 40 t;
- the bench ran 40 to 52× real time through the link;
- one run's states had the same SHA-256 on the maintainer's machine and on CI's Ubuntu 22.04 and 24.04, all x86_64.

**Cut 2, the board against MuJoCo in real time** (open-crane `v0.3.0`, 12-08). This is open-crank's Level 1 controller board on a real CAN bus at 250 kbit/s, against `open-crank-accept --machine crane_mj` paced at the 10 ms step, without the Tang Nano 20K. All eight `crane_mj` scenarios passed, **101 of 101 criteria**. Each step was late by 0.218 to 0.247 ms at p99 and 2.560 ms at most, and the view drew 115.6 to 133.7 frames per second.

## What broke

- **The actuators.** They are velocity actuators clamped to the force limit, with the stiffest gains that stay stable at MuJoCo's 2 ms step. With gains a hundred times stiffer, a static load diverged within 3 s (F-135). They are a choice for stability, not a hydraulic model. A raise that meets its limit is held by a brake valve up to 1.5 times the limit, an estimate (F-136).
- **A swinging load hides about 2 % from the limiter** (F-138). While the boom luffs down, the hook trails the head, and the luffing cylinder reads under the load. The limiter stopped the boom at 53.3° where the kinematic crane stopped before 54°, and stopping the boom raised the cylinder's reading to 117 to 118 %. The maintainer chose to rewrite the two criteria that assumed the kinematic crane, with their reason, rather than relax them. The controller was not changed.
- **The oracle on a real bus** (F-132). Cut 2's first series failed one criterion, Z6, in four scenarios, by up to 20.8 % in `all_four_heavy`. Z6 compares the controller's utilisation with the oracle's. On a real bus the board's valves can leave before its loop has read the newest sensors, and MuJoCo's utilisation moves up to 50 % in one 20 ms period. Offline, the board matched the last sensors or the ones before within 0.25 % in every frame. The maintainer chose to fix the oracle: open-crank `v1.1.1` compares with the last two OC_CRANE_SENSORS, and the second series passed everything. The first series is kept as evidence.

## The cab: a person at the controls

The demo was designed on 2026-12-08, with the maintainer as the family's first user: the maintainer operates the crane, a real board is its controller on a real bus, MuJoCo is its mechanics, and the load moment limiter stops what is too much. Two pieces had to exist first.

- **Free operation** (open-crank `v1.2.0`). With `--cab <address>` the bench stops sending the levers and the operator's frame, and a node at that address sends them. A person does not follow a script, so the oracle grades only what must hold whatever the operator does: 15 criteria over a 10-minute scenario. Ctrl+C ends the run with its verdicts.
- **The virtual cab** (open-crane `v0.4.0`). `ohm_cab.py` is a node at `0x31`, "Cab Controller - Primary" in J1939's preferred-address table. Every 20 ms it sends the four levers and the operator's frame. Its page, on `localhost`, has the two master switches, the limiter's bar and lamps and the engine's instruments, laid out after real cabs' operating manuals. On `vcan` a lever reached its spool in 9.0 to 9.3 ms on `crane`, and a closed page gave neutral levers in 150 to 169 ms.

**The cut came and went.** On `crane_mj`, luffing down at full lever into the cut, the boom stops abruptly: the luffing cylinder's pressure jumps from about 203 to 252 bar, and the utilisation reaches the message's 125 %. When it falls back below 100 %, the controller leaves its stop, and the held lever takes the boom down again, to the next cut. open-crank's acceptance passed it, because the cut did hold from 100 %. On the kinematic crane there was no spike.

**The demo's cut 1 on the board** (2026-12-08). The maintainer at the cab, open-crank's Level 1 board as the controller on `can0`, and MuJoCo's crane as the peer. Three runs passed 15 of 15 with no late step. With a lever held, the board's limiter went warning, cut, warning, normal, in a cycle of about 8 s. The fourth run was invalid, for a reason on the bench. The Level 2 board had restarted and was sending its engine's frames next to the bench's, so the controller never reached RUN. Then the PC stopped receiving from the adapter. Which of two explanations was the cause was not told apart. The cab, meanwhile, lost its receive thread when the interface went down, and went on serving a page that showed nothing wrong.

**The fixes** came from those runs:

- **The cut held** (open-crank `v1.3.0`, 12-08, SR-43). A movement that the limiter stopped stays cut while its lever is held that way, even once the utilisation falls under 100 %. A fresh lever in neutral or the other way releases it. On the board the nine `crane_mj` scenarios passed 113 of 113. With a person operating, a cut spool reopened 10 to 15 times per run without the hold and 0 times with it. `portable/` changed, in `machine_ctrl`, with the maintainer's yes.
- **The cab after the board** (open-crane `v0.4.1`, 12-09):
  - **One page has the controls.** In the demo, a forgotten second tab had posted neutral levers that released the held cut. Now any other page is read-only until it takes the controls.
  - **Bus down.** The page says so, and the cab reopens its socket every 200 ms. On `vcan` its levers were back 201 and 215 ms after the interface.
  - **Controller lost.** After 300 ms without a frame from the controller, the page greys out the limiter's lamps.
  - **"On the board"** in `docs/cab.md`: the steps learned in the demo, before each run.

## Where it ended

By 2026-12-09 open-crank's controller, whose embedded control API has not changed since `v1.0.0`, ran against a physics engine it does not contain, on a real board and bus, with a person driving it from a page. Every earlier trace is still byte-identical.

**Left open:**

- **Level 2 with MuJoCo.** The worst step lateness of cut 2's first series (2.9 ms) is more than a whole step of Level 2's 1 ms hard loop, so a Python peer cannot run in lockstep there. Three things need a design of their own: the step, what the engine's plant sees of a 10 ms crane beside a 1 ms loop, and the peer's share of the budget.
- **The crane is rigid and its carrier fixed:** no deflection, outriggers or tipping. The carrier on its outriggers was deferred by the maintainer, not dropped.
- **Determinism across machines** is measured on x86_64 only.
- **The view's frame rate** was 88 to 100 fps in cut 2's first series and 115 to 134 in its second, on the same display. The difference is not explained.

What the ROADMAPs name next is [chapter 16](16-whats-next.md).

## Check yourself

<details markdown="1"><summary>1. Why did the puppet view come before the co-simulation?</summary>

It needed nothing new from open-crank or open-tick: the crane's bus messages were already part of the stable API, and a view that only listens works the same in SIL and on the board. It proved the bus was enough to draw the crane at no risk to the other repositories. The co-simulation puts an engine the family does not write inside a deterministic loop, so it got a design of its own after.
</details>

<details markdown="1"><summary>2. Where is the crane split between open-crank and MuJoCo, and why there?</summary>

At the load port that v0.7 wrote down. open-crank keeps the hydraulics (the pump, the flow sharing, relief, the torque on engine A) and sends a speed target and a force limit per movement; MuJoCo returns positions, speeds, forces and the sway. The controller, its API and every earlier machine stayed as they were, and every earlier trace byte-identical.
</details>

<details markdown="1"><summary>3. Why does phase (b) use a second model and not the maintainer's crane?</summary>

The reference controller's limiter is calibrated for `boom60` as a constant (F-127). In front of a crane of another shape it would read wrong loads and radii. `boom60.xml` reads every figure of its shape from open-crank's pinned profile, and the maintainer's `crane.xml` stays as it is.
</details>

<details markdown="1"><summary>4. Z6 failed on the board but not in memory. Was the board wrong?</summary>

No. On a real bus the board can send its valves before its loop has read the newest sensors, and with MuJoCo's crane the utilisation moves up to 50 % in one sensor period. Offline, the board matched the last sensors or the ones before within 0.25 % in every frame. The oracle was wrong to compare only with the last ones, and `v1.1.1` fixed it (F-132).
</details>

<details markdown="1"><summary>5. The acceptance passed the cut that came and went. Why was it changed anyway?</summary>

The criteria checked that the cut holds from 100 %, and it did. But with a person holding the lever, the boom luffed down again each time the utilisation fell back, into the next cut: on the board, 10 to 15 reopenings of a cut spool per run. `v1.3.0` holds the cut until the lever returns to neutral (SR-43), and a new scenario, `luff_down_held`, fails a controller without the hold.
</details>

<details markdown="1"><summary>6. Phase (b) ran the Level 1 board against MuJoCo at 10 ms. Why is Level 2 with MuJoCo a design of its own and not the next run?</summary>

Level 2 steps open-tick's hard loop every 1 ms, and the worst lateness of a 10 ms step on the board was 2.9 ms: a Python peer in lockstep with that loop would miss deadlines. Keeping the crane at 10 ms beside the loop gives up the lockstep and the determinism measured in open-crane v0.2, so what the engine's plant sees of the crane, and the peer's share of the budget, have to be decided first.
</details>

**Sources:** open-crank [ROADMAP.md at `044db1a`](https://github.com/Open-Heavy-Machinery/open-crank/blob/044db1adc314ca38025d6862f8d1ec04db4ef5e3/ROADMAP.md) (Beyond 1.0, the two phases, [#91](https://github.com/Open-Heavy-Machinery/open-crank/pull/91)) and [at `2d29658`](https://github.com/Open-Heavy-Machinery/open-crank/blob/2d29658019ab798585769aa3b61b13cb1ad12c82/ROADMAP.md) (v1.1, [#92](https://github.com/Open-Heavy-Machinery/open-crank/pull/92)); open-crank [CHANGELOG.md at `v1.3.0`](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/CHANGELOG.md) (v1.1.0 to v1.3.0), [docs/acceptance.md at `v1.2.0`](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.2.0/docs/acceptance.md) ("The crane with MuJoCo", "Free operation"), [docs/safety.md at `v1.3.0`](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.3.0/docs/safety.md) (SR-43), and its releases [`v1.1.0`](https://github.com/Open-Heavy-Machinery/open-crank/releases/tag/v1.1.0), [`v1.1.1`](https://github.com/Open-Heavy-Machinery/open-crank/releases/tag/v1.1.1), [`v1.2.0`](https://github.com/Open-Heavy-Machinery/open-crank/releases/tag/v1.2.0) and [`v1.3.0`](https://github.com/Open-Heavy-Machinery/open-crank/releases/tag/v1.3.0); open-tick [ROADMAP.md at `54c2e92`](https://github.com/Open-Heavy-Machinery/open-tick/blob/54c2e92eef3e59deafec278cc82d053b612821d6/ROADMAP.md) (v0.6), [docs/cosim-protocol.md at `v0.6.0`](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.6.0/docs/cosim-protocol.md#measured-round-trip) and its [`v0.6.0` release](https://github.com/Open-Heavy-Machinery/open-tick/releases/tag/v0.6.0); open-crane [ROADMAP.md at `ad0b1db`](https://github.com/Open-Heavy-Machinery/open-crane/blob/ad0b1dbc0d85ae69af7d10793c27d01c7248e2a4/ROADMAP.md) (phase (b), [#5](https://github.com/Open-Heavy-Machinery/open-crane/pull/5)), [docs/cosim.md at `v0.3.0`](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.3.0/docs/cosim.md), [docs/cab.md at `v0.4.1`](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/cab.md), the measurements [2026-12-07-board-view](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.1.0/docs/measurements/2026-12-07-board-view/README.md), [2026-12-08-board-cosim](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.3.0/docs/measurements/2026-12-08-board-cosim/README.md), [2026-12-08-demo-cut1-board](https://github.com/Open-Heavy-Machinery/open-crane/blob/774f079eb1802a2cb972a87ec7706b07efd2ae20/docs/measurements/2026-12-08-demo-cut1-board/README.md) and [2026-12-08-demo-v130-board](https://github.com/Open-Heavy-Machinery/open-crane/blob/v0.4.1/docs/measurements/2026-12-08-demo-v130-board/README.md), and its releases [`v0.1.0`](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.1.0) to [`v0.4.1`](https://github.com/Open-Heavy-Machinery/open-crane/releases/tag/v0.4.1) ([#3](https://github.com/Open-Heavy-Machinery/open-crane/pull/3), [#6](https://github.com/Open-Heavy-Machinery/open-crane/pull/6), [#8](https://github.com/Open-Heavy-Machinery/open-crane/pull/8), [#11](https://github.com/Open-Heavy-Machinery/open-crane/pull/11), [#18](https://github.com/Open-Heavy-Machinery/open-crane/pull/18)); the wiki's [open-crane](../components/open-crane.md) page.
