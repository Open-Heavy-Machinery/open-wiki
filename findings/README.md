# Findings

A **finding** is a failure, a known limit or a mistake of the project's own, found while building a milestone. Each one is recorded with:

- what was observed, with its evidence;
- its cause, when known;
- the decision it led to;
- its state.

The point is never to find the same thing twice. The project's documents and pull requests cite them as **F-n**.

This is the public catalogue of the 115 findings recorded from 2026-11-22 to 2026-12-07, one line each. The full log, with local evidence and paths, is kept by the maintainer. The public evidence for the measured ones is in each repository's `docs/measurements/`. The stories behind the most instructive findings are told in [War stories](war-stories.md).

**States:**

- *known limit*: lived with, on purpose;
- *worked around*;
- *fixed*;
- *open*;
- *rule*: it became a working rule.

**"Own"** marks a mistake made while building, as opposed to a property of the hardware or the tools.

## Catalogue

| Id | Date | Where | Finding | Decision | State |
|---|---|---|---|---|---|
| F-1 | 11-26 | open-tick v0.4, spike | The Tang Nano 20K's BL616 USB link loses FPGA → host bytes in sustained full duplex, then hangs until unplugged | a host-initiated ping-pong; never both directions busy | known limit |
| F-2 | 11-26 | open-tick v0.4, spike | The link's round trip is about 6 ms at every baud rate; 3.375 Mbaud does not run | the bridge keeps time; the host sends ahead in batches | known limit |
| F-3 | 11-26 | open-tick v0.3.1, design | open-crank steps every 10 ms, not 1 ms: the step belongs to the application | formats never assume a step; `step_ns` in the metadata | rule |
| F-4 | 11-26 | open-tick v0.3.1 | Links are not at the bus boundary, and not every frame passes through one | the application writes the frame log at its bus boundary; links report through `_ex` functions | fixed (spec corrected before code) |
| F-5 | 11-26 | open-crank, frame logs | The paced loop puts a machine frame on the bus about one step before its `t_s` | documented; `t_s` places frames, `t_bus_s` measures them | known limit |
| F-6 | 11-26 | open-tick v0.3.1 | Own: a commit carried a `Co-Authored-By` trailer against the project's attribution rule | a new PR with the same tree, no history rewritten; trailers compared before each commit | rule |
| F-7 | 11-26 | open-rig v0.3 | Own: a README named the wrong corrupted byte (4 instead of 3) | every public number is read from its source before the commit | fixed |
| F-8 | 11-24 | open-crank v0.2.2 | Own: a commit was pushed to a PR after its merge and never reached `main` | check that a PR is open before every push | rule |
| F-9 | 11-25 | open-crank v0.3.1 | `main`'s CI went red on one late runner step, every criterion passing | an INVALID scenario is rerun once on `vcan`; a FAIL never | worked around |
| F-10 | 11-25 | open-crank v0.3.1 | Before the TSC1 checksum, a corrupted speed request drove the engine to 2194.6 rpm and the controller stayed in RUN | TSC1 counter and checksum required (SR-10, G3) | fixed |
| F-11 | 11-22 | open-crank v0.2 | `mc_step`'s execution time was known only for one build at `-O0` and six scenarios | `bench.sh` reads it over every scenario: 4200 cycles worst | fixed |
| F-12 | before 11-25 | all | clang 14's AddressSanitizer crashes at random on one development PC's kernel | run it with address randomisation off (`setarch -R`); CI sets its own | worked around |
| F-13 | 11-26 | open-tick v0.4, spike 2 | One ping-pong exchange of about 6 ms carries at least 448 B each way; spike 1's 64 B was the limit of echo | the protocol's per-exchange budget | known limit |
| F-14 | 11-26 | open-tick v0.4, spike 2 | The round trip is 0.26–6.2 ms depending on phase: the BL616 forwards on a ~6 ms cycle | exchanges scheduled against the cycle (F-27) | worked around |
| F-15 | 11-26 | open-tick v0.4, spike 2 | Clock mapping p99 45–85 µs from the lowest-delay samples, drift −6 ppm; good samples come irregularly | low-delay filter and drift tracking; the bound measured per run | open (mostly solved by F-27, F-39) |
| F-16 | 11-26 | open-tick v0.4, spike 2 | With every CPU busy, H = 8 ms underruns; H = 16 ms holds | H = 16 by default | rule |
| F-17 | 11-26 | open-tick v0.4, spike 2 | Own: runs read 0 underruns from a counter already saturated at 65 535 | every measured run from a fresh bitstream; no counter trusted near its maximum | rule |
| F-18 | 11-26 | open-tick v0.4, spike 2 | The BL616 prints a text banner on the FPGA's UART after programming | the host drains it; the parser resynchronises | worked around |
| F-19 | 11-26 | open-tick v0.4, spike 2 | yosys removed the setpoint FIFO, whose data reached no output, without a warning | the reply echoes the applied setpoint; resource reports checked | rule |
| F-20 | 11-26 | setup | Own: a board script was run on the PC that has no board, and started installing a toolchain | board scripts run only on the bench PC | rule |
| F-21 | 11-26 | open-tick v0.4, review | The look-ahead is dead time on the DUT → plant path: mean speed faithful, per-cylinder dynamics not | accepted and declared in the fidelity contract; a faster link deferred | known limit |
| F-22 | 11-26 | open-crank v0.4, review | The NUCLEO runs on its HSI: −2658 ppm, so as an ECU it reads 1500 rpm about 4 rpm high | keep the HSI, declare the bias; a crystal deferred | known limit |
| F-23 | 11-26 | open-tick v0.4, spike 2 | Own: a repeated measurement did not record its USB topology; the board was behind a hub | every link measurement records its USB path; the hub made no difference | rule |
| F-24 | 11-26 | open-tick v0.4, spike 2 | Own: two numbers of a write-up did not match their reports, and two results had no script | published numbers come from reports; analyses are scripts | fixed |
| F-25 | 11-26 | open-tick v0.4, spec | Own: the first recommended crank encoding gave only 0.754 rpm per step | a 48-bit accumulator; compute resolution before recommending | fixed |
| F-26 | 11-26 | open-tick v0.4, spec | The spec gave error replies to three message types that have no error field | an exchange reply carries the error; the codec is written with the spec | fixed |
| F-27 | 11-26 | open-tick v0.4, step 3 | The link is asymmetric: only replies wait for a forwarding instant every 5 999.3 µs; the first estimator looked at the wrong direction | the cycle estimated from replies; one exchange per cycle | worked around |
| F-28 | 11-26 | open-tick v0.4, step 3 | Setpoints aimed with the symmetric clock offset arrived three steps late | aimed from the fast direction; the published bound stays symmetric | fixed |
| F-29 | 11-26 | open-tick v0.4, step 3 | Own: the scheduling lead left out the bytes' time on the wire (3.33 µs per byte) | lead = margin + wire time | fixed |
| F-30 | 11-26 | open-tick v0.4, step 3 | Own: the first timing campaign ran while the PC compiled: 17.9 % underruns against 0.047 % | nothing else runs during a timing measurement | rule |
| F-31 | 11-26 | open-tick v0.4, CI | A hash-pinned pip lock does not pin the interpreter; the runner's newer Python had no wheels | Python pinned in CI; the installer checks the range | fixed |
| F-32 | 11-26 | open-tick v0.4, CI | CI's newer clang flags enum-with-double arithmetic the local one does not | CI's compilers are the reference | rule |
| F-33 | 11-26 | open-tick v0.4, step 3 | With every CPU busy, a normal-priority sender wakes about 2 ms late (p99) | H = 16 kept; real-time scheduling deferred | known limit |
| F-34 | 11-26 | open-tick v0.4 | Two surviving mutants: one real (two simulated UARTs share a perfect clock), one equivalent | a skewed-clock test; every survivor classified with its reason | rule |
| F-35 | 11-27 | open-tick v0.4 | Own: a mutation tried by hand on an untracked file was not undone by `git checkout` | never mutate the working tree; mutate a scratch copy | rule |
| F-36 | 11-27 | open-tick v0.4 | Own: a flaky test check, and a surviving mutant showing no test made the bridge apply a wrong setpoint | the check fixed; the fake bridge can apply a wrong setpoint | fixed |
| F-37 | 11-27 | open-tick v0.4 | The CAN send error is not covered by the clock-mapping bound (1.41 ms against 447 µs in CI) | a separate, measured CAN send budget | known limit |
| F-38 | 11-27 | open-tick v0.4 | Own: a PR heading in Spanish, copied from the project's instructions | PR text entirely in English | fixed |
| F-39 | 11-27 | open-tick v0.4, board | REALTIME → MONOTONIC measured 19.3 µs against 10: one interrupted sample sets the run's bound | wide samples retried, then dropped: 1.4 µs quiet, 0.2 µs loaded | fixed |
| F-40 | 11-27 | open-tick v0.4 | A test failed about 1 run in 8: its 2 µs check was tighter than the fit it checked | 20 µs; a mutation count is only as good as the suite's stability | fixed |
| F-41 | 11-27 | open-tick v0.4, board | One CAN frame in 6000 was 2.68 ms late with no late send planned; it recurred | logging each frame's send delay proposed | open |
| F-42 | 11-27 | open-tick, CI | The mutation job took 43 minutes | stop at the first failing test, four shards, skip docs-only PRs | fixed |
| F-43 | 11-27 | process | Own: documents cited a commit that never existed | every SHA is copied from live `git` or `gh` output | rule |
| F-44 | 11-27 | open-crank v0.4, wiring | Own: the full pin table lived only in scratch notes that are emptied; it was recovered from the maintainer's copy | nothing a later step needs stays in scratch notes | rule |
| F-45 | 11-27 | open-tick v0.4, board | Under full load the clock mapping's bound reached 1469 µs against 500 µs; when and why is unknown | reported; logging the bound over time proposed | open |
| F-46 | 11-27 | open-crank v0.4, wiring | Two injector wires were wrong; the software harness check named both by their pulse widths | width signatures in every harness check | fixed |
| F-47 | 11-27 | process | Own: a game was using about 1.5 CPUs before a timing run | check for any CPU user before measuring | rule |
| F-48 | 11-27 | open-tick | Own: a worktree re-used for a new branch; a stale checksum line | a new branch gets a new worktree; evidence hashed last | fixed |
| F-49 | 11-28 | open-crank v0.4 | The NUCLEO's HSI has about 200 ppm of short-term frequency noise | declared as the crank's jitter, 520 ns | known limit |
| F-50 | 11-28 | open-crank v0.4 | Own: "sync within 3 revolutions" was reasoned for the typical case; the worst was 3.4 | the cam remembered while counting; every bound gets a worst-case test | fixed |
| F-51 | 11-28 | open-crank v0.4 | Own: `memcmp` on a struct with padding passed with gcc and clang, failed under the sanitizer | compare field by field; run the sanitizer locally | fixed |
| F-52 | 11-28 | open-crank v0.4 | Graphviz's `.svg` differs between machines (fonts) | CI compares the `.gv` by bytes and the `.svg` by content | worked around |
| F-53 | 11-28 | process | Own: a worktree created inside the maintainer's checkout, from a relative path | absolute paths for worktrees | fixed |
| F-54 | 11-28 | open-crank v0.4 | The ST-LINK's serial port replays output from before it was opened | tools judge only lines inside their run's window | worked around |
| F-55 | 11-28 | open-crank v0.4, closed loop | The DUT-to-plant delay was declared 17.3 ms; the board showed 29–30 ms | (H + 1) × step + 2 × cycle + round trip = 31.2 ms; limits re-derived | fixed |
| F-56 | 11-28 | open-tick v0.4.0 | A 600 µs margin is too little for replies that carry captures | default margin 1200 µs | fixed |
| F-57 | 11-28 | open-tick v0.4.0 | The first exchange after the start gave way to a CAN frame: one underrun per run | the first exchange never gives way | fixed |
| F-58 | 11-28 | open-tick v0.4.0 | The BL616 resets its USB about every 15 minutes of hard runs | the abort's cause recorded, one retry; power management ruled out | open |
| F-59 | 11-28 | open-tick v0.4.0 | About one 1 ms hard run in four ends degraded (3–4 underruns) from a late wake-up | documented; retry once; real-time scheduling or H = 20 proposed | known limit |
| F-60 | 11-28 | open-tick v0.4.0 | Own: the capture lag counted the stop's hold setpoints (44 ms against 30) | measured against the application's steps, with a test and a mutation | fixed |
| F-61 | 11-28 | open-crank v0.4 | The ECU's injections are a constant 265 ns late | none needed: 0.004° against a 0.1° budget | known limit |
| F-62 | 12-01 | open-wiki | Own: the wiki's drafts carried seven claims written from memory or inference, not read from their source; a pass of every figure caught all of them before each commit, so none was published | a numbers pass against the sources before every commit of prose, and the PR lists what it corrected | rule |
| F-63 | 12-03 | open-wiki #4 | Own: a pull request opened as ready, not as a draft | `--draft` on every `gh pr create`, and the draft state read back before anything else | rule |
| F-64 | 12-03 | open-rig v0.4 | Own: two claims written from memory in one session, a count (266 for 367) and what a finding says | F-62's rule covers pull request descriptions and chat reports too: a count is computed before it is written, a finding cited after rereading it | rule |
| F-65 | 12-03 | open-rig v0.4 | Headless Chrome with a virtual-time budget does not run `requestAnimationFrame` reliably, so CI cannot check Play | CI checks the cluster at fixed play heads; Play is checked by hand in real time | known limit |
| F-66 | 12-03 | the maintainer's instructions | Own: an instruction dated by the day it would run, not the day it was written | an instruction carries the date it is written | rule |
| F-67 | 12-03 | open-tick v0.5 | After the flywheel's hard-driver mutations, every later mutation was reported killed by a test none of them touches | a new mutation is checked alone against the test meant to catch it; a fix is proposed | open |
| F-68 | 12-03 | open-tick v0.5 | Real-time tests fail now and then on GitHub's shared runners, in code a change did not touch | re-run the job once and note it; no tag until `main` is green | known limit |
| F-69 | 12-03 | open-tick v0.5.0-beta.1 | Own: the profile compiler refused a C name with a digit before `{NAME}` (`L2_{NAME}`) | fixed in beta.2; a format's tests use its first real consumer's names | fixed |
| F-70 | 12-03 | open-tick v0.5, open-crank v0.5 | Own: YAML's traps in hand-written profiles: `n` read as a boolean, and ` #1.` read as a comment | the strict loader refuses the first; a note with ` #` is quoted, and a compiler warning is proposed | rule |
| F-71 | 12-03 | open-tick v0.5 | The flywheel's duty timeout is tested by no scenario: its toy controller never goes silent | the mutation replaced by one the tests see; a scenario with a silent controller proposed | open |
| F-72 | 12-03 | open-crank #60 | An acceptance mutant's text pattern first matched new code earlier in the file, so the mutant broke the wrong function and survived there | each pattern anchored on text unique to its function, and existing patterns checked when code is added; a check that each matches exactly once proposed | fixed; rule |
| F-73 | 12-03 | open-crank #60 | A controller that lost its own address went silent as specified, but its state read "override rejected": the specification said what it stops sending, not what state it is in | a fault of its own, `OWN_ADDRESS_LOST`, sticky until a restart, never on the bus since the controller is silent | fixed |
| F-74 | 12-03 | open-tick v0.5.0 | A macOS job on `main` never got a runner and was cancelled after 15 minutes, without running a step | as F-68: re-run the job once, note it, and no tag is done until `main` is green | known limit |
| F-75 | 12-03 | open-tick v0.5.0 | Own: after a release merge, the tag command was promised for later instead of given | the full tag command given at once, with the state of `main`'s CI and when to run it | rule |
| F-76 | 12-04 | open-crank v0.6 | Own: three claims about the real engine written from memory while sourcing it (a count of timed channels, electric lube-oil pumps on the class, a range for the light running margin); the numbers pass caught each before its commit | a fact about a real engine is read in a cited source, or written as an assumption or an Estimate with its reason; a search tool's summary is not a source | rule |
| F-77 | 12-04 | open-crank v0.6 | A development PC's cppcheck (2.7) and CI's (2.19) report different MISRA findings, so two pull requests each needed a second CI round | CI's report decides; a new public function in `portable/` will need a documented deviation, asked for in the same round | known limit |
| F-78 | 12-04 | open-crank #66 | Own: functions renamed while a local mutation run was going; four mutants came back STALE | while a mutation run is going, only documents are edited; the new mutants were run again against the final code, all killed | rule |
| F-79 | 12-04 | open-crank #67 | `check_requirements.py` read no machine directory's criteria, and CI's `traces` job compared no machine directory's scenarios | both read every machine's directory (164 criteria cite a requirement, not 93); a check is compared with the CI workflow when it is described | fixed |
| F-80 | 12-04 | open-crank v0.6, sources | The class register refuses automated fetches; the engine maker's documents come compressed or over the fetch limit; an AI search summary offered as a source contradicted itself | a register entry is read by the maintainer; a document is read from the saved file and cited by its number and date; a summary is a lead, never a source | known limit; rule |
| F-81 | 12-04 | organisation profile #13 | Own: a pull request description said a check had been done before it was | a description names only checks already run; a planned one is written as planned | rule |
| F-82 | 12-04 | open-crane, a sandbox then (public since 12-05) | Own: an interactive viewer crashed on the first mouse drag, from a binding whose signature had changed; its self-test never drove the mouse | a self-test of an interactive program drives every input callback once; a binding's signature is checked on the installed version before use | fixed |
| F-83 | 12-04 | open-crane, a sandbox then (public since 12-05) | Own: a stability index jumped from 0.77 to 1.0 when a pad lifted, and its test passed because the load landed, not because the limiter acted | the index is the centre of pressure against the support polygon; a safety test asserts what proves the mechanism acted, and is run once with it off to see it fail | fixed |
| F-84 | 12-04 | open-crank #70 | Own: a ready comment gave a total (35 scenarios) that its own parts did not add up to (31) | the numbers pass covers every text that goes to GitHub, ready comments included; a total is written with its parts | fixed; rule |
| F-85 | 12-04 | open-crank #67–#71 | CI took about 22 min: the `vcan` suite runs in real time, and every mutation ran the tests serially, twice | #71: both jobs in four shards, the tests in parallel; about 6 min, nothing under test changed | fixed |
| F-86 | 12-04 | open-crank #69 | On the board, `vessel`'s reactions read from the controller's DM1 differ from memory by less than 1 s, and two read from the order by 70 ms, all within their criteria | the DM1's: the board starts before the bench, so its once-a-second DM1 falls elsewhere in the second; the 70 ms not traced in v0.6 | known limit; open |
| F-87 | 12-04 | website #20 | Own: a ready comment said 31 links had been checked; the check had passed 30 (27 into open-crank, 3 into open-tick) and skipped the site's own licence | F-84's numbers pass runs on the draft of every comment, before it is posted; a count of checks counts only those that passed, with its parts | rule |
| F-88 | 12-05 | open-crank #74 | Own: the design's generator synchronising coefficient (1.0 pu/rad) was chosen so the integrator's mode was slow, not from the machine; a set alone slipped a pole at 1.95 pu of load | 2.5 pu/rad (Estimate); a model coefficient takes its value from the thing modelled, and the step's stability is then checked by a test | fixed; rule |
| F-89 | 12-05 | open-crank #75 | Own: the design's overload trip (110 % for 10 s) was written without checking the model; one `aux4s` gives at most about 104 % of its generator, so it could never trip | 102 % for 10 s (Estimate); a protection setting is checked against what the model can reach before it is written down | fixed; rule |
| F-90 | 12-05 | open-crank, open-wiki, website | Counts in public text left stale by later PRs: the DBC check's errors (14, 9, 26 where it was 19 or 27), the site's mutations (124 where it was 185), and "no controller runs yet" on `power` | each page PR does a numbers pass against the release (F-62); the last two lines in open-crank #80 | fixed (open-crank #80) |
| F-91 | 12-05 | open-crank #76 | `open-crank-sil` and `open-crank-accept` sent at most 8 frames a step; on `vcan`, `twin` lost its operator frame at each whole second, unseen by any criterion | the runners use the bench's own limit, 32 frames | fixed |
| F-92 | 12-05 | open-crank #76 | open-tick's oracle allows 16 observables per table; `power` needs 15 of its own | an oracle table per machine kind; open-tick unchanged | known limit |
| F-93 | 12-05 | open-crank #76 | Two mutation survivors in the PMS, each a guard hidden by another; one rule could also hold a permitted set forever | a test for the first; the second rule removed and its mutation retargeted; a survivor is read for both a missing test and a needless rule | fixed |
| F-94 | 12-05 | open-crank #76 | `gh pr create --label` adds the label after the `opened` event, so a CI job reading the label from the event did not see it | close and reopen the draft: the `reopened` event carries the label | worked around; rule |
| F-95 | 12-05 | open-crank #77, board | The host's SocketCAN transmit queue (default 10) silently lost 7 of `power`'s 17 frames at each whole second; a scenario still passed | `txqueuelen 64`, and the bench script refuses less than 32; counting failed sends in the runners is accepted, not built | fixed (bench); open |
| F-96 | 12-05 | open-crank #76, #77 | `power`'s reactions that wait for a set to synchronise differ by up to 5.8 s between runs, on `vcan` and on the board, all inside their windows | reported; windows unchanged | open |
| F-97 | 12-05 | open-rig #7 | Own: a PR changed the DBC's message count (13 → 22) and failed CI's page check on it; the local tests in its description had left that check out | before a push, every CI step the change touches is run locally, taken from the workflow | fixed; rule |
| F-98 | 12-05 | open-crank v0.8, design | A hoist lever step at 750 or 1000 rpm with 250–300 bar pulls the engine to 386–399 rpm within 1.1 s, before boost builds, and the reference controller stops in FAULT stall; no scenario had driven a stall | v0.8's anti-stall on speed, a power cap and a rate limit in the reference controller, with lever-step scenarios | fixed (open-crank v0.8.0) |
| F-99 | 12-05 | open-crank v0.8, design | The two engine ECUs report torque differently: the reference ECU sends its governor's fuel % in SPN 512 and 513, the simulated ECU indicated torque over the reference torque, as J1939 defines it | v0.8's law uses speed, not reported torque; written as a limit in v0.8. v1.0 gave the reference ECU J1939's meaning before the API froze: percent of a 1600 Nm reference torque, from a full-load curve and friction | fixed (open-crank #89) |
| F-100 | 12-05 | open-crank v0.8, design | Own: a question to the maintainer gave the next safety requirement's number from memory, "to be checked"; it was already taken | a number in a question is computed before the question is asked | fixed; rule |
| F-101 | 12-05 | open-crank #82 | In the Level 2 loop the reference ECU's governor and the bridge's 30-step delay from the ECU to the plant oscillate at low speed under a heavy pump load, with no controller law: at 750 rpm above about 410 Nm (478–1147 rpm at 633 Nm); stable at 1000 rpm with the full 743 Nm, and in the Level 1 SIL | the controller's work speed, 1000 rpm while the lever asks for flow (the maintainer's choice); the reference ECU unchanged in v0.8 | known limit |
| F-102 | 12-06 | open-crank #86 | At a release of 60 t from 1900 rpm on `crane`, engine A overshoots to 2140–2190 rpm at Level 1, 2277–2280 rpm in the Level 2 loop and 2241–2247 rpm on the board: within 20–53 rpm of the controller's overspeed fault (2300). The pump's 955 Nm goes at once while the governor needs about 1.9 s | written down as a limit in v0.9.0; in v1.0 the pump eases down at 100 %/s at a release, on `crane` only (SR-42): engine A peaked at 1895 rpm on two boards | fixed (open-crank #89) |
| F-103 | 12-06 | open-crank #86 | Own: the crane's branch, inserted into `tools/accept_vcan.sh`, took the power plant's 200 s time limit; CI's `vcan` shard failed on a power scenario interrupted at 120 s. The local check had run only the crane's scenarios | fixed in the same PR; after editing a runner, run it on every machine it serves | fixed (open-crank v0.9.0) |
| F-104 | 12-06 | open-crank #86, the bench | The Tang Nano 20K on a root USB port produced no USB event in the kernel log at all; another cable fixed it | with no USB event, the cable is the first suspect | fixed (cable) |
| F-105 | 12-06 | open-crank v1.0, the bench | With a second NUCLEO-G431KB on the bus, the board tools cannot tell the two boards apart: both are the same part, one flashing tool programs whichever ST-LINK it finds first, and the run tool stops with two serial ports | every tool in `tools/board/` chooses its board by ST-LINK serial and refuses an ambiguous bench; a CTest checks it against a fake sysfs | fixed (open-crank #89) |
| F-106 | 12-06 | open-crank #88 | Own: a commit subject outside the repository's style (`docs:` where the ROADMAP's commits use `docs(roadmap):`); the subject was written before reading the last ones | the last subjects are read before a branch's first commit, not only the trailers | rule |
| F-107 | 12-06 | open-crank v1.0, the bench | The Tang Nano 20K's USB link dropped 319 times in about three hours with the Level 2 harness connected; none with the Tang alone on its port | the harness reseated and checked, the Tang pressed back into the breadboard, the two analog wires removed until their filter is built; the spoiled runs repeated | worked around; cause open |
| F-108 | 12-06 | open-crank v1.0, the bench | At the reconnection the harness was miswired: crank and cam swapped, the injectors shifted by one | `wirecheck.py` after any change to the harness and before any run, as before; eight of eight lines right after two rounds | fixed |
| F-109 | 12-06 | open-crank v1.0, the bench | Own: a diagnosis named F-108's miswiring as the cause of F-107, though the miswiring was made during the diagnosis, after the disconnects began | before a cause is named, check that it existed when the symptom began; faults made by a diagnosis are listed apart | fixed; rule |
| F-110 | 12-06 | open-crank #89 | Own: the run tool programmed the claiming controller for `single`, whose engine ECU does not claim | the controller's firmware is chosen per machine, as `bench.sh` does | fixed (open-crank v1.0.0) |
| F-111 | 12-06 | open-crank #89 | Own: a new public constant, declared and not used, was a MISRA rule 2.5 finding in CI that the development PC's cppcheck did not report (F-77) | a new public macro in `portable/` is used in its unit in the same commit; CI's report decides | fixed; rule |
| F-112 | 12-06 | open-crank #89 | Own: a figure in the pull request's description, a peak at 200 %/s, came from no run | replaced by the sweep's 1972–1992 rpm; every figure is copied from the file that holds it (F-100) | fixed; rule |
| F-113 | 12-06 | open-crank #90 | The release pull request was merged as a draft, before its "ready to merge" comment | for a release, say when CI should finish and post the ready comment as soon as it is green; a merged draft is reported, not rewritten | rule |
| F-114 | 12-07 | open-rig #12 | Own: a pull request's description named a stale public page that does not exist, an open-rig page on the website, written from the other repositories' pattern before the search that should have produced it | a stale-pages section names only pages found by searching the public repositories at their `main`, and never says "if" | fixed; rule |
| F-115 | 12-07 | open-crane | open-crane has no CI, so its first pull request could not meet the "CI green" rule and was merged from draft; the maintainer's end-of-session check did not list the repository | open-crane's CI and installer are a task of their own | open |

## By the numbers

Of the 115:

- **46 are marked as the project's own mistakes**, and a few more (F-4, F-26, F-55, F-73) are errors in a specification or a design;
- most of the rest are the USB link's behaviour, timing on a Linux host that is not real-time, or tools that differ between machines.

**Every own mistake became a rule or a fix**, and many were caught by a check written for the purpose, before anything was published.

**Sources:** the project's findings log, kept by the maintainer (2026-11-22 to 12-07); open-tick [docs/bridge-protocol.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/docs/bridge-protocol.md) ("Measured link"), [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.4.0/CHANGELOG.md); open-crank [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.4.0/CHANGELOG.md), [docs/measurements/](https://github.com/Open-Heavy-Machinery/open-crank/tree/v0.4.0/docs/measurements).
