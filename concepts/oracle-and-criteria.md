# The oracle: grading firmware by what it does

How do you decide, automatically, whether a controller behaved correctly? open-crank's answer, later moved into open-tick, is an **oracle**: a grader that reads **only what the device under test sends**, and compares it with **criteria written as data**, in time windows measured from the scenario's events.

## Scenarios: what happens, as data

A scenario is a CSV file of time-ordered events:

```csv
time_s,signal,value
0.0,key_on,1
0.5,start,1
3.0,start,0
8.0,hoist_demand_pct,85
25.0,end,0
```

- **Signals** are named by the application. open-crank's include `key_on`, `target_rpm`, `hoist_demand_pct` and `fault_reset`, plus faults such as `fault.engine_tx_lost`, `fault.engine_dtc_red` and the transport faults `fault.link.<name>.drop`, `.delay_ms`, `.jitter_ms`, `.corrupt` and `.bus_off`.
- **A typo fails loudly.** An unknown signal, a bad number, a time that goes backwards or an event after `end` is an error with its line number, because a typo must not silently run a different test.

**Why data, not code.** The first prototype hard-coded the hoist profile in `main.c`. A scenario has to run in CI tests, in the SIL demo and on a board, and if it is code, each place gets its own copy and the copies drift apart. With one file, the closed-loop tests, `bench.sh` on a board and `hilrun.py` on the pins all play the same thing.

## Criteria: what must hold, as data

Next to each scenario sits a criteria file, `<name>.accept.csv`:

```
id,from,until,tolerance_ms,condition,text
H2,hoist_demand_pct=85+100ms,hoist_demand_pct=0-10ms,0,pump_cmd_pct >= 84.6 && pump_cmd_pct <= 85.4,pump follows the hoist lever (85 %) within 100 ms
```

| Field | Meaning |
|---|---|
| `from`, `until` | the window. A reference such as `begin`, `end`, a time, or the **first event** `<signal>=<value>`, plus or minus an offset |
| `tolerance_ms` | how long the condition may be false in a row before the criterion fails |
| `condition` | terms on **observables**, joined by `&&`, optionally `A -> B` (if A then B) |
| `text` | the human sentence. In open-crank, `SR-n: …` when it checks a safety requirement |

H2 reads: from 100 ms after the lever goes to 85 % until 10 ms before it is released, the pump command must stay at 85 ± 0.4 %.

**Observables** are what the oracle can see, decoded from the DUT's frames: `tsc1_speed_control`, `tsc1_speed_rpm`, `pump_cmd_pct`, `tsc1_override`, `tsc1_intact`, `dm1_red_stop`, `dm1_spn`. Each falls back to a **default when no frame has refreshed it for 200 ms**: silence counts as releasing, because that is what the engine and the pump do with a stale command. The DM1 observables hold for 3000 ms instead, three periods of a once-a-second message.

**Reaction times come for free.** When a window starts at an event plus an offset, the report says how long after the event the condition had been holding:

```
PASS  S2  speed control taken within 2 s of start and kept  [2.50 s .. 25.00 s]  reaction: 990 ms after start=1
```

## The principles behind it

These were decided when the acceptance suite was designed (open-crank v0.2.1, 2026-11-22/23), and they are why it can grade **any** controller:

1. **Grade only what the DUT sends.** Only frames from the DUT's source address count, and the engine's frames are never looked at. The oracle does not care whether the controller released because it lost EEC1 or for any other reason; it sees `tsc1_override == 0`.
2. **Criteria are data, not code**, written in terms of bus observables. The same file grades a run in memory, on `vcan` and on the board, and the oracle knows nothing about J1939. That is what let it move into open-tick (v0.2) as a generic grader, with the machine supplying only the observables.
3. **Grade the safe outcome, not the style.** The reference controller ramps its speed request at 500 rpm/s, but no criterion requires a ramp: a controller that jumps straight to the target passes. A fail-silent controller must pass too.
4. **Times come from the scenario's events**, not from the controller's internals.

## Mutants: proving the tests can fail

An oracle that sees nothing passes the reference controller too. To prove that each criterion has teeth, open-crank builds **deliberately broken controllers**, or mutants: one that never releases on a lost EEC1, one that unlatches its fault, one that sends only every 150 ms. Each must fail the suite **by the criteria expected**.

- `tools/accept_mutants.sh` does this in memory, for every scenario. Its first version used `vcan` and took about 13 minutes; in memory it takes a few seconds and is deterministic. A mutant that only MuJoCo's crane can reveal is graded on the scenario it names, with open-crane's crane as the peer: on `main` since open-crank [#104](https://github.com/Open-Heavy-Machinery/open-crank/pull/104), the controller that does not hold the limiter's cut fails `crane_mj/luff_down_held` by H1.
- `tools/mutation_check.sh` does the same for the unit tests: it breaks one behaviour in a scratch copy and requires the tests to notice.
- open-tick has its own: its mutations include the link faults, the bridge codec and the gateware.

**A survivor is either a missing test or an equivalent mutant,** and the project says which, with the reason. One survivor is accepted on purpose: the controller with **no slew** passes every criterion, because no bus requirement asks for a ramp (principle 3).

**Mutants also changed the criteria.** "Released" first meant "TSC1 not in speed-control mode". A mutant that kept sending mode `01` (speed control) with no valid speed survived that, and what a real engine does with such a frame is undefined. So "released" became override mode `00` or silence, which is unambiguous.

## What a run writes

| File | Format (open-tick) | What it holds |
|---|---|---|
| trace, `--trace` | [trace-format.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/trace-format.md) | one row per step: speed, fuel, torques, states. Names carry the unit as a suffix; no quoting, ever |
| verdicts, `--verdicts` | [verdict-format.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/verdict-format.md) | one row per criterion: status, window, event, reaction, first failure. Written from the same oracle state as the report, so the two cannot disagree |
| frame log, `--frames` | [frame-log-format.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/frame-log-format.md) | every CAN frame of the run, with **two times** |

**The frame log's two times** are the subtlest idea here:

- **`t_s`** is logical time: the step in which the frame crossed the machine's side. It is deterministic, and it is the axis of the trace and the verdicts.
- **`t_bus_s`** is a measurement: when the frame was on the bus, by the clock the file names (`sim`, `kernel`, `bridge`…), with that clock's error bound.

A viewer places a frame by `t_s` and shows `t_bus_s` beside it, never the other way round. The rule exists because a paced loop puts the machine's frames on the bus about one step early (F-5), and with the FPGA bridge the two times can be milliseconds apart. Mixing them would move frames around on the axis.

## Check yourself

<details markdown="1"><summary>1. A controller releases the override because of a bug, at exactly the moment EEC1 is lost. Does it pass E2?</summary>

Yes. The oracle grades what the DUT sends, not why. E2 asks for no override and the pump at 0 within 300 ms of losing EEC1, and kept; that is what the bus shows.
</details>

<details markdown="1"><summary>2. Why did "released" change from "not in speed control" to "override mode 00 or silence"?</summary>

A mutant sending speed-control mode with no valid speed survived the first definition, and what a real engine does with that frame is undefined. Mode `00` is unambiguous.
</details>

<details markdown="1"><summary>3. The controller with no speed ramp survives every criterion. Is that a hole in the suite?</summary>

No, it is an accepted survivor. The suite grades the safe outcome, not the style, and no bus requirement asks for a ramp. The ramp itself is checked by the reference's unit tests.
</details>

<details markdown="1"><summary>4. A frame's `t_bus_s` is 9 ms before its `t_s`. Where does open-rig draw it?</summary>

At `t_s`, the logical time, on the same axis as the trace and the verdicts. `t_bus_s − t_s` is shown as a measured latency, never used to move the frame.
</details>

<details markdown="1"><summary>5. Why can the oracle live in open-tick, which knows nothing about J1939?</summary>

Because the criteria speak of observables, not of frames. The application (open-crank's `sim/accept`) decodes its frames into named observables; the oracle evaluates windows and conditions on them.
</details>

**Sources:** open-crank [docs/acceptance.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/docs/acceptance.md), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/ARCHITECTURE.md) §4.6, §4.8, §6; open-tick [criteria-format.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/criteria-format.md), [frame-log-format.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/frame-log-format.md); open-crank #21–#24 (v0.2.1), #26 and open-tick #8 (the oracle moves, v0.2), open-tick #10 (verdicts), #15 (frame logs).
