# open-rig: the viewer

open-rig is a static web page that shows what a run left behind:

- one or two traces on a shared time axis, compared column by column;
- the oracle's verdicts drawn over them;
- the run's CAN frames, decoded with a DBC.

It is plain JavaScript: no build step, no external scripts or fonts, and nothing is uploaded. Repository: [Open-Heavy-Machinery/open-rig](https://github.com/Open-Heavy-Machinery/open-rig/tree/v0.3).

## A viewer, not a judge

open-rig **draws what the oracle wrote and grades nothing itself.** It depends on open-tick's documented file formats, never on open-tick's code or on any application. It knows nothing about the machine except what a layout file tells it.

| It reads | Format owner | What it shows |
|---|---|---|
| a trace (`--trace`) | [open-tick trace format](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/trace-format.md) | panels grouped by the unit at the end of each column's name (`rpm`, `_nm`, `_pct`…), or by a layout |
| a layout (`viewer.json`) | the application: open-crank's [`viewer.json`](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/viewer.json) | which columns go in which panel |
| a verdict file (`--verdicts`) | [open-tick verdict format](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/verdict-format.md) | each criterion's window shaded green or red, the event (▼), the end of the reaction (●), the first violation (✕) |
| a frame log (`--frames`) | [open-tick frame-log format](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/frame-log-format.md) | a bus panel: one lane per message and sender, lost and corrupted frames marked, gaps longer than twice a message's period |
| a DBC | open-crank's [`open-crank.dbc`](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/open-crank.dbc) | every signal of a chosen frame, with its value and meaning |

**Its J1939 layer** turns on only for a DBC that declares `ProtocolType "J1939"`. It reassembles BAM transfers, reads DM1 lamps and codes, and checks each TSC1's counter and checksum. A DBC cannot describe these, so open-rig implements them itself.

**Frames are placed by `t_s`, the logical time.** `t_bus_s`, the measured bus time, is shown in the frame's table and as an optional latency strip, never used to move a frame (see [The oracle](../concepts/oracle-and-criteria.md)).

## Why it exists

Debugging a failed criterion from a text report means reading "first violation at 8.30 s: tsc1_override = 1" and imagining the plot. open-tick's verdict files (v0.2.1) were pulled by open-crank v0.3's fault scenarios, which fail criteria on purpose, and open-rig v0.2 draws them. The bus view (v0.3) followed for the faults that happen on the bus: a frame dropped, delayed or corrupted, and what the controller did next.

## Using it

```bash
python3 -m http.server 8000      # in a clone of open-rig, then open http://localhost:8000
```

Links can name the files to load, such as `index.html?a=examples/hoist_step.csv&layout=examples/hoist_step.layout.json`, plus `verdicts`, `frames`, `dbc`, `criterion=F1` and `frame=2837`. The examples in `examples/` are real runs of open-crank. Each says which commit made it.

**Tests** run in headless Chrome: the readers of every format, and page loads of the examples (a failing criterion selected, a corrupted TSC1 decoded, a DM1 over BAM reassembled).

## What it is not yet

The first plan described open-rig as a kinematic view of the machine, fed live over a WebSocket. That is *(planned)*; today it is a static viewer of recorded runs. The repository's GitHub description still says the old plan.

## Check yourself

<details markdown="1"><summary>1. Can open-rig tell you whether a run passed?</summary>

Only by showing the verdict file the oracle wrote. open-rig grades nothing itself; it draws windows, reactions and violations as written.
</details>

<details markdown="1"><summary>2. Why does open-rig not use open-tick's code?</summary>

It depends only on the documented file formats. Any program that writes those files, in any language, can be viewed, and a format change is a visible contract change.
</details>

<details markdown="1"><summary>3. A DM1 with two codes appears in the frame log as three frames. How does open-rig show one message?</summary>

Its J1939 layer, active for a DBC with `ProtocolType "J1939"`, reassembles the BAM (TP.CM and TP.DT) and decodes the DM1's lamps and codes. A DBC alone cannot describe that transport.
</details>

**Sources:** open-rig [README.md](https://github.com/Open-Heavy-Machinery/open-rig/blob/v0.3/README.md); open-tick [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/ROADMAP.md) (v0.2.1, v0.3.1); open-rig #2 (verdicts), #3 (the bus view), #4 (the DM1 over BAM example).
