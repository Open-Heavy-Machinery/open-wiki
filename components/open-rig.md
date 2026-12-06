# open-rig: the viewer

open-rig is a static web page that shows what a run left behind:

- one or two traces on a shared time axis, compared column by column;
- the oracle's verdicts drawn over them;
- the run's CAN frames, decoded with a DBC;
- a cluster: what the cab's instruments would show, read from those frames, at a play head that can replay the run;
- since v0.5, the machine itself at the play head, drawn as a chain of joints from trace columns.

It is plain JavaScript: no build step, no external scripts or fonts, and nothing is uploaded. It is served at [open-heavy-machinery.github.io/open-rig](https://open-heavy-machinery.github.io/open-rig/). Repository: [Open-Heavy-Machinery/open-rig](https://github.com/Open-Heavy-Machinery/open-rig/tree/v0.5).

## A viewer, not a judge

open-rig **draws what the oracle wrote and grades nothing itself.** It depends on open-tick's documented file formats, never on open-tick's code or on any application. It knows nothing about the machine except what the application's layout and DBC tell it. CI checks that its code names no machine.

| It reads | Format owner | What it shows |
|---|---|---|
| a trace (`--trace`) | [open-tick trace format](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/trace-format.md) | panels grouped by the unit at the end of each column's name (`rpm`, `_nm`, `_pct`…), or by a layout |
| a layout (`viewer.json`) | the application: open-crank's [`viewer.json`](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/viewer.json) | which columns go in which panel; since open-rig v0.4, an optional `cluster` block lists the cluster's gauges by SPN |
| a verdict file (`--verdicts`) | [open-tick verdict format](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/verdict-format.md) | each criterion's window shaded green or red, the event (▼), the end of the reaction (●), the first violation (✕) |
| a frame log (`--frames`) | [open-tick frame-log format](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/frame-log-format.md) | a bus panel: one lane per message and sender, lost and corrupted frames marked, gaps longer than twice a message's period |
| a DBC | open-crank's [`open-crank.dbc`](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/open-crank.dbc) | every signal of a chosen frame, with its value and meaning |

**Its J1939 layer** turns on only for a DBC that declares `ProtocolType "J1939"`. It reassembles BAM transfers, reads DM1 lamps and codes, and checks each TSC1's counter and checksum. A DBC cannot describe these, so open-rig implements them itself.

**Frames are placed by `t_s`, the logical time.** `t_bus_s`, the measured bus time, is shown in the frame's table and as an optional latency strip, never used to move a frame (see [The oracle](../concepts/oracle-and-criteria.md)).

## The cluster (v0.4)

The cluster shows what an operator would see in the cab at the **play head**. It reads **the bus only**, the frame log and the DBC, never the trace: it shows what the machine said on the bus. Without a frame log it says "no bus" and shows nothing.

- **Gauges are chosen by SPN**, the J1939 number of a parameter: 190 is engine speed, 110 coolant temperature, 100 oil pressure. The DBC says which signal carries each SPN (a signal attribute `SPN`). The layout's `cluster` block lists the gauges and their scales, because a DBC's ranges are the encoding's, not the machine's: engine speed is encoded up to 8031.875 rpm.
- **A gauge shows the DBC decode of the last frame at or before the play head** that reached its receiver, from one source address. The default is the first address that sends EEC1; a selector appears when several do.
- **Lamps: one row per source address that sends DM1**, from single frames and from BAM transfers: red stop, amber warning, MIL and protect, and the trouble codes. A real cab merges them; open-rig keeps them apart, so you can see who lit what.
- **Stale is shown as stale.** A value whose message has been silent for more than 3 × its `GenMsgCycleTime` keeps its value, greyed, with its age. A lamp from a DM1 that stopped arriving shows as old, not as current.

The play head stays where a click puts it. **Play** moves it at 1×, 2× or 4× real time; you can step one frame or jump to the next DM1 change.

## The kinematic view (v0.5)

The kinematic view draws the machine at the play head, in a side view and a top view. It reads **the trace only**, through a `kinematics` block in the application's layout, and knows joints, not machines:

- **each link is a joint driven by one trace column:** a revolute joint about a vertical axis (a slew) or a horizontal one (a luffing angle), a prismatic joint (a telescopic boom), or a rope with its falls, read from another column;
- **a link can carry an offset** along and above its joint, and **a marker**: a column whose value is shown on the link from a threshold, such as the load moment's utilisation from 90 %;
- **an optional `check`** names the trace's own radius and height columns. The page prints them beside the chain's end, so a layout that disagrees with the plant shows it.

A layout that names a missing column says which, and draws no chain. open-crank v0.9's crane is the first chain: slew, luffing, the boom and the rope, in `viewer-crane.json` ([open-crank #86](https://github.com/Open-Heavy-Machinery/open-crank/pull/86)). A test checks that the hook drawn lands within a pixel of the trace's radius and hook height at every row of the example, and CI still checks that the code names no machine.

## Why it exists

Debugging a failed criterion from a text report means reading "first violation at 8.30 s: tsc1_override = 1" and imagining the plot. open-tick's verdict files (v0.2.1) were pulled by open-crank v0.3's fault scenarios, which fail criteria on purpose, and open-rig v0.2 draws them. The bus view (v0.3) followed for the faults that happen on the bus: a frame dropped, delayed or corrupted, and what the controller did next. The cluster (v0.4) shows the same run as the cab would: whether a lamp was lit, and whether what you see is current. The kinematic view (v0.5) came with open-crank v0.9, the first machine that moves: a criterion about a load moment is easier to read beside the boom it was computed from.

## Using it

Open [open-heavy-machinery.github.io/open-rig](https://open-heavy-machinery.github.io/open-rig/) and choose an example, or your own files. To run it from a clone instead:

```bash
python3 -m http.server 8000      # in a clone of open-rig, then open http://localhost:8000
```

Links can name the files to load, such as `index.html?a=examples/hoist_step.csv&layout=examples/hoist_step.layout.json`, plus `verdicts`, `frames`, `dbc`, `criterion=F1`, `frame=2837` and `head=8.11` (the play head). The examples in `examples/` are real runs of open-crank. Each says which commit made it.

**Tests** run in headless Chrome: the readers of every format and the cluster's model; the cluster against the examples (every gauge against an independent decode of the frame log, and the engine's lamps at frame 2874 of a two-fault run); and page loads of the examples (a failing criterion selected, a corrupted TSC1 decoded, a DM1 over BAM reassembled, with the cluster's lamps at that frame).

## What it is not yet

The first plan described open-rig as a kinematic view of the machine, fed live over a WebSocket. The kinematic view exists since v0.5, but nothing is live: it is a viewer of recorded runs, and its cluster and its joints replay them. It drives nothing. The engine-angle view (crank, cam and the injection pulses over 720°) is *(planned)*. The repository's GitHub description still says the old plan.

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

<details markdown="1"><summary>4. Coolant temperature (ET1) is sent every 1000 ms. The play head is 2.5 s after the last ET1. Is the gauge stale?</summary>

No: it becomes stale after 3 × 1000 ms = 3 s of silence. At 2.5 s it shows its value and its age; after 3 s it keeps the value, greyed, and says how old it is.
</details>

<details markdown="1"><summary>5. Why does the cluster read the frame log and not the trace's `rpm` column?</summary>

Because it shows what the machine said on the bus, as a cab would: a frame lost on the way, or a message that stopped, shows up as an old value. The trace holds the plant's truth, which no cab sees.
</details>

<details markdown="1"><summary>6. A layout's kinematic chain names a column `crane.boom_m` that the trace does not have. What does the view do?</summary>

It says which column is missing and draws no chain. Drawing the other joints would put the hook somewhere the machine never was.
</details>

**Sources:** open-rig [README.md](https://github.com/Open-Heavy-Machinery/open-rig/blob/v0.5/README.md), [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-rig/blob/v0.5/ROADMAP.md) (v0.5), [src/kinematics.js](https://github.com/Open-Heavy-Machinery/open-rig/blob/v0.5/src/kinematics.js); open-rig #8 (the kinematic view specified), #9 (built), #11 (numbered v0.5); open-crank [viewer-crane.json](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.9.0/viewer-crane.json); open-tick [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/ROADMAP.md) (v0.2.1, v0.3.1); open-rig #2 (verdicts), #3 (the bus view), #4 (the DM1 over BAM example), #5 (the cluster); open-crank #56 (the DBC's SPN attributes and the `cluster` block).
