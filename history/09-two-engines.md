# 9. Two engines and profiles (2026-12-03)

**Covers:** open-tick v0.5 (profiles), open-crank v0.5 (two engines on one machine, J1939-81 address claiming), and the `v0.5.0` releases of both. **Before:** [8. Level 2](08-level-2.md). **Next:** [10. A marine two-stroke](10-a-marine-two-stroke.md). The bus ideas are in [CAN and J1939](../concepts/can-and-j1939.md#address-claiming-who-is-who-on-a-shared-bus).

## The problem

Up to v0.4 the machine was one C constant that pointed at hand-written structs: one `d936la6` engine at `0x00` and one pump. The provenance of every number lived in `docs/parameters.md`, also written by hand, and nothing checked that the two agreed.

open-crank v0.5 asked two questions:

- **Does the bench generalise?** Two engines on one bus, where a fault on one must not affect the other. Generalising the bench comes before generalising the plant (v0.6), because it is cheaper.
- **Who is who on a shared bus?** With two engines, an address alone no longer says which engine a frame came from, or which engine a TSC1 will reach. J1939-81's address claiming answers this, with a 64-bit NAME per node.

open-tick v0.5 was pulled by it: **profiles**, a machine described as a reviewable file of parameters and wiring instead of a C constant.

## The design: one session, before any code

The design was settled with the maintainer in one session, with nothing built. The decisions that shaped it:

| Decision | Why |
|---|---|
| **The pull holds:** open-crank v0.5 pulls open-tick's profiles | the agent pointed out that two copies of `d936la6` are only two pointers to the same constants. Profiles still give what C does not: the machine's wiring (instances, addresses, NAMEs, links) and a provenance that a build can check |
| **Two machines, told apart only by parameters:** `twin` (two `d936la6`) and `mixed` (a `d936la6` and a `d9508a7`, a D9508 A7-class V8) | the maintainer's proposal. It makes the pull real: two *different* engines, with no new equations |
| **The device under test commands engine A only;** engine B runs on its own low-idle governor | engine B is there to prove independence and claiming; a controller that commands both engines is out of v0.5's scope |
| **`mixed` is SIL only** | the Level 2 harness carries one six-cylinder engine. `d9508a7` has no Level 2 section, and the Level 2 runner refuses it |
| **Profiles hold parameters, wiring, provenance and fidelity requirements, never equations** | equations stay in C, where the tests and the trace comparison already guard them |
| **YAML, with PyYAML pinned by SHA-256 and a strict loader** | PyYAML alone accepts duplicate keys silently, and YAML 1.1 reads `no` as a boolean |
| **J1939-81 from public sources only** | SAE J1939-81 is paywalled. Each value cites the Linux kernel's J1939 stack or AgIsoStack++, and what neither settles is marked **unverified**, never filled in from memory |

## Building it: six pull requests and two pre-releases in a day

1. **The profile compiler** ([open-tick #32](https://github.com/Open-Heavy-Machinery/open-tick/pull/32)): `tools/profile/otk_profile.py`, its installer, and its format as a contract ([profile-format.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/docs/profile-format.md), `otk-profile 1`). It generates C initialisers, the machine's fidelity file and the tables of a parameter document. The flywheel example became a profile, with its outputs byte-identical. Tagged **`v0.5.0-beta.1`**, so that open-crank could pin it. The tag came after a release pull request of its own ([#33](https://github.com/Open-Heavy-Machinery/open-tick/pull/33)), because the code's version must match its tag. Every release since has had one.
2. **What open-crank needed that beta.1 lacked** ([open-tick #34](https://github.com/Open-Heavy-Machinery/open-tick/pull/34), **`v0.5.0-beta.2`**):
   - per-point provenance in a curve: `d936la6`'s torque curve is Inherited up to 1900 rpm and an Estimate at 2100 rpm;
   - optional sections, for an engine with no Level 2 section;
   - a C name with a digit before `{NAME}`, such as `L2_{NAME}`, which beta.1 refused (F-69).
3. **open-crank's machine as profiles** ([#57](https://github.com/Open-Heavy-Machinery/open-crank/pull/57)): `d936la6`, the pump `hoist` and the machine `single`. The hand-written structs are gone, and the tables of `docs/parameters.md` are generated and checked. **Every trace, report, verdict file and frame log, at both levels, stayed byte-identical.**
4. **The J1939-81 codec** in `portable/j1939` ([#58](https://github.com/Open-Heavy-Machinery/open-crank/pull/58)): the NAME, Address Claimed, Cannot Claim, the Request, and the arbitration rule. It came with a source for every value in [bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.5.0/docs/bus-interface.md#address-claiming-j1939-81).
5. **Two engines on the bench** ([#59](https://github.com/Open-Heavy-Machinery/open-crank/pull/59)):
   - one bench with N engines, each with its own plant, ECU, link, DM1 and claim;
   - the machines `twin`, `mixed` and `twin_conflict_a_wins`;
   - engine B's signals (`engine2.*`);
   - the oracle's `--engine` and `tsc1_dest`.
6. **The controller claims `0x27` and follows its engine by NAME** ([#60](https://github.com/Open-Heavy-Machinery/open-crank/pull/60)). With it came the machine `twin_conflict_b_wins` and the scenario `twin/mc_address_lost`, then the board run.

**Why one bench with N engines, not two benches?** The engines share the bus, the operator panel and the machine. The claims between them are bus traffic, and two benches would need a bus between them that the in-memory loop does not have.

**Three decisions taken while building:**

- **Every claim waits 250 ms.** The 250 ms wait after a claim is verified, from ISO 11783-5 as quoted by the Linux kernel. Whether addresses 0–127 may start at once is not, so the conservative reading was simulated.
- **The controller's Request goes before its claim**, not after as the design listed them. For 250 ms after a claim only answers may be sent, and a Request is not an answer.
- **`single` does not claim, and neither does the controller there.** A claiming `single` would delay its first frames by 250 ms and change its traces. On the two-engine machines, the controller's first TSC1 now comes 250 ms after its first step.

## What broke

- **A mutation check masked by a real-time test (F-67).** In one local run, after the flywheel's hard-driver mutations, every later mutation was reported killed by a test that none of them touches. Each new mutation was then run alone against the test meant to catch it, and one that nothing caught was replaced. The cause is still open.
- **Real-time tests on GitHub's shared runners (F-68).** Twice a job failed on timing and passed when re-run, in code the change had not touched. The rule: re-run the job once, note it in the pull request, and propose no tag until `main` is green.
- **YAML's traps (F-70).** Both were caught before a commit:
  - `n` is a YAML 1.1 boolean, and the strict loader refused it;
  - in a note, ` #1.` was silently read as a comment. It showed up only in the generated table.
- **A mutant that hit the wrong function.** The acceptance suite's mutant "sends only every 150 ms" was anchored on a line of text. The controller's new claiming code had the same line, so the mutant broke the claim instead and survived. CI's mutation job failed on [#60](https://github.com/Open-Heavy-Machinery/open-crank/pull/60), and the pattern was re-anchored on text unique to the function it means.

## On the board

The NUCLEO-G431KB ran the claiming controller (`oc-stm32g4-demo-claim`) against the two-engine machines simulated on the host ([measurements](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.5.0/docs/measurements/2026-12-03-claim-board/README.md)). Every scenario of `twin` (four), `twin_conflict_a_wins` and `twin_conflict_b_wins` passed every criterion, with 0 late steps. The reference firmware on `single` still matched its reference reactions (BENCH OK).

On the board the controller starts before the bench, so it claims `0x27` before any engine is keyed on. It binds to engine A when engine A claims `0x00`. One reaction differs from the in-memory run because of this: the DM1 of `twin/engine_a_faults` comes after 1020 ms instead of 260 ms, and both are within the criterion's 1.1 s.

## Where it ended

open-tick **`v0.5.0`** and open-crank **`v0.5.0`** were released on 2026-12-03, both marked Latest ([open-tick #35](https://github.com/Open-Heavy-Machinery/open-tick/pull/35), [open-crank #61](https://github.com/Open-Heavy-Machinery/open-crank/pull/61)). All four exit criteria of open-crank v0.5 are met:

1. Both engines run on the same runtime, in memory and on `vcan`, and two runs of each scenario are identical.
2. A fault on one engine does not affect the other.
3. Address claiming has tests: the codec, the engines, the controller, and the conflict scenarios. Each claiming rule has a mutation; 92 mutations in all.
4. The claiming controller passes `twin`'s criteria on the board.

`single`'s fifteen Level 1 traces and the seven Level 2 traces are byte-identical to v0.4.0.

**Left open at the release:**

- **whether a real crane's two engines share one J1939 segment.** Only secondary sources were found: they say that separate networks for the carrier and the superstructure are common on mobile cranes. The bench models one segment either way, because that is what exercises J1939-81;
- **the values no public source settles:** whether addresses 0–127 may transmit at once, the controller's function code, and a manufacturer code assigned to no one. Each is marked unverified in `bus-interface.md`.

## Check yourself

<details markdown="1"><summary>1. Two copies of `d936la6` are two pointers to the same constants. Why build profiles at all?</summary>

For what C does not give: the machine's wiring (instances, addresses, NAMEs, links) in a reviewable file, and a provenance for every value that the build checks. `mixed` made the pull concrete: two different engines, told apart only by parameters.
</details>

<details markdown="1"><summary>2. Engine B claims `0x00` with a lower NAME than engine A's. What does the reference controller do?</summary>

Engine A loses `0x00`, and the controller follows its engine by NAME (engine A's), not by address. Its engine is now unbound, so it sends no TSC1 at all: it never commands engine B. In RUN it goes to FAULT with "engine address lost". This is `twin_conflict_b_wins/engine_b_takes_address`.
</details>

<details markdown="1"><summary>3. Why does the controller not claim on `single`?</summary>

Its 250 ms wait would delay its first frames and change `single`'s traces, and `single`'s engine sends no Address Claimed, so a controller following it by NAME would never find it. It claims only on the two-engine machines.
</details>

<details markdown="1"><summary>4. How was "every trace byte-identical" proved when the machine moved into YAML?</summary>

CI's `traces` job compares every scenario's trace with the base branch, byte for byte. The compiler prints doubles so that they parse to the same bits. The generated fidelity file and the `parameters.md` tables are each checked by a test against their committed copies.
</details>

<details markdown="1"><summary>5. Why is J1939-81's "addresses 0–127 may start at once" not simulated?</summary>

No public source read for v0.5 states it, and the standard is paywalled. The project does not fill a gap from memory, so it is marked unverified, and every claim waits 250 ms, the conservative reading.
</details>

**Sources:** open-crank [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.5.0/CHANGELOG.md) (v0.5.0), [ROADMAP.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.5.0/ROADMAP.md) (v0.5), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.5.0/ARCHITECTURE.md) §4.6, §4.9, [docs/bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.5.0/docs/bus-interface.md) ("Address claiming"), [docs/measurements/2026-12-03-claim-board/](https://github.com/Open-Heavy-Machinery/open-crank/blob/v0.5.0/docs/measurements/2026-12-03-claim-board/README.md); open-tick [CHANGELOG.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/CHANGELOG.md) (0.5.0-beta.1 to 0.5.0), [docs/profile-format.md](https://github.com/Open-Heavy-Machinery/open-tick/blob/v0.5.0/docs/profile-format.md); open-crank #57–#61, open-tick #32–#35; the project's decision log (the v0.5 design) and findings F-67 to F-70, 2026-12-03.
