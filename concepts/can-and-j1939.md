# CAN and J1939

Level 1 is all about one bus. This page explains enough of CAN and of SAE J1939 to read open-crank's [bus contract](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/bus-interface.md), which remains the reference for every byte.

## CAN in five facts

1. **A shared pair of wires.** Every node on a CAN bus hears every frame. There is no master and no addressing in the hardware: a frame has an **identifier**, and each node decides what to keep.
2. **The identifier is also the priority.** When two nodes start at once, the lower identifier wins arbitration bit by bit, without corrupting anything. J1939 uses this: urgent messages get low priority numbers.
3. **A frame carries up to 8 data bytes** (classical CAN; CAN FD carries up to 64, and open-tick supports it, but J1939 here is classical). Identifiers are 11 bits ("standard") or 29 bits ("extended"); J1939 uses 29.
4. **The hardware checks integrity.** Every frame has a 15-bit CRC, and a node that sees an error destroys the frame for everyone. A node that keeps causing errors goes **bus-off** and stops transmitting. That CRC protects the wire, not the content: a frame can be wrong before it reaches the wire. This is why J1939 adds its own checksum to some messages, as shown below.
5. **The bit rate is fixed per bus.** J1939's physical layer (J1939-11) runs at **250 kbit/s**. Every node must sample each bit at the same point. open-crank's board samples at 87.5 %, the usual choice for J1939, which replaced an 80 % first setting in v0.2.

On Linux, **SocketCAN** makes a CAN interface look like a network socket. `vcan0` is a virtual bus with no wires, and `can0` is a real one through a USB-CAN adapter. open-crank's programs work on both unchanged. This is how the same controller runs in CI and on the bench.

## J1939: a language on top of CAN

SAE J1939 is the standard that trucks, construction machines and many industrial engines use on CAN. It is a paywalled standard: open-crank ships no text from it, and its layouts are "original work from public sources", to be checked against your own copy.

**The 29-bit identifier is split into fields:**

| Field | Meaning | Example: TSC1 from the controller to the engine, `0x0C000027` |
|---|---|---|
| priority (3 bits) | 0 is most urgent | 3 |
| **PGN** (parameter group number) | which message this is | 0 (TSC1) |
| destination (for some PGNs) | who it is for | `0x00`, the engine |
| **SA** (source address) | who sent it | `0x27`, the machine controller |

- A **PGN** names a message type.
- An **SPN** (suspect parameter number) names one quantity inside it. Engine speed, for example, is SPN 190, two bytes at 0.125 rpm per bit in EEC1.
- A one-byte value of `0xFB`–`0xFF`, or a two-byte value above `0xFAFF`, means "error" or "not available", not a number.

**The addresses on open-crank's bus:**

| Node | Address | Sends |
|---|---|---|
| engine (simulated engine ECU) | `0x00` | EEC1 every 10 ms, EFL/P1 every 500 ms, ET1 every 1000 ms, DM1 |
| machine controller (the device under test at Level 1) | `0x27` | TSC1 every 10 ms, OC_PUMP_CMD, its own DM1 |
| bench (the operator panel) | `0xFC` | OC_OPERATOR every 20 ms |
| engine B, on the two-engine machines (v0.5) | `0x01` | the same as the engine; it idles on its own governor, and nothing commands it |
| generator sets 1 to 4, on `power` (v0.7) | `0x00`–`0x03` | the same as the engine, each under the PMS's TSC1 |
| power management system (the device under test on `power`, v0.7) | `0x27` | TSC1 to each set every 20 ms, OC_EP_BREAKER when it has an order, its own DM1 |
| main switchboard, on `power` (v0.7) | `0x50` | OC_EP_STATUS every 100 ms, OC_EP_GEN every 100 ms per generator |

`0x27` was chosen over `0x03`, the first prototype's choice, because `0x03` is the preferred address of a transmission. Choices like this are recorded in open-crank's [ARCHITECTURE.md §4.4](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/ARCHITECTURE.md).

## The messages that matter

**TSC1 (Torque/Speed Control 1, PGN 0): "engine, run at this speed".**

- The controller sends it every 10 ms while it wants control.
- Byte 0 holds the **override control mode**: `00` disabled (the engine governs itself, at low idle), `01` speed control.
- Bytes 1–2 hold the requested speed.
- If no TSC1 arrives for 200 ms, the engine drops the request and returns to idle. This is why, in this project, **silence counts as releasing**.

**EEC1 (Electronic Engine Controller 1, PGN 61444): "here is what I am doing".**

- Engine speed and torque, every 10 ms. The torque fields, SPN 512 (driver's demand) and SPN 513 (actual), are percent of the engine's **reference torque**, not of the fuel: in open-crank, 1600 Nm for the `d936la6`. Both of open-crank's engine ECUs report them that way since v1.0; before it, the reference ECU on the board sent its governor's fuel % there (F-99). Fixing that before the API froze mattered because a field's meaning is part of the contract.
- Byte 5 holds **SPN 1483, the address of whoever controls the engine now**.
- The reference controller checks it: sending TSC1 is not the same as being in control. Frames can be lost, or the engine can refuse. A controller that does not see its own address there within 500 ms faults (safety requirement SR-5).

**ET1 and EFL/P1:** coolant temperature and oil pressure, slower.

**DM1 (Diagnostic Message 1, PGN 65226): "these faults are active".**

- Four lamps (malfunction, **red stop**, **amber warning**, protect) and a list of trouble codes, each an SPN and an **FMI** (failure mode identifier).
- In open-crank, the engine reports low oil pressure (SPN 100, FMI 1) with the red stop lamp, and high coolant temperature (SPN 110, FMI 16) with the amber lamp.
- A controller must release on red and **limp home** on amber: at most 1200 rpm and 50 % pump.
- Since v0.3.3, the controller reports its own fault as a DM1 too. It uses a proprietary SPN, 520192 + the fault number.

**BAM (Broadcast Announce Message): a message longer than 8 bytes.**

- A DM1 with two codes is 10 bytes, so it travels in pieces (J1939-21's transport protocol).
- First a TP.CM frame announces the size and the PGN.
- Then TP.DT frames, 50 ms apart, carry 7 bytes each with a sequence number.
- The receiver reassembles them, and drops the message if a piece is out of order or later than 750 ms.
- A DBC file cannot describe this, which is why open-rig reassembles BAM itself.

**Two messages that are not J1939.** `OC_OPERATOR` (PGN `0xFF20`) and `OC_PUMP_CMD` (`0xFF21`) are open-crank's own, in J1939's proprietary range. The operator's lever and the pump's solenoid are on the bus because a controller on a real board sees nothing else: if operator input came from a command line, the board could never receive it.

**The two-stroke's messages, which are not J1939 either** (open-crank v0.6). The marine two-stroke is not controlled over J1939, and the real engine control system's interface is proprietary. open-crank defines its own: `OC_ME_TELEGRAPH` (PGN `0xFF30`, the remote control's signed order, every 100 ms), `OC_ME_STATUS` (`0xFF31`, the engine's state and alarms) and `OC_ME_BRIDGE` (`0xFF32`, the bridge lever). They use 29-bit identifiers in J1939's format and are documented as open-crank's, not MAN's ([bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/bus-interface.md#the-two-stroke-engines-control-interface-v06)). The telegraph carries a counter and a checksum, as TSC1 does, for the reason in the next section. Staying on CAN keeps `vcan`, the board, the DBC, open-rig and the oracle working unchanged.

**The switchboard's messages** (open-crank v0.7). A power management system commands its generator sets' engines with TSC1, which is J1939. Its orders to the switchboard and the switchboard's state are open-crank's own: `OC_EP_BREAKER` (PGN `0xFF40`, the PMS's breaker, shed and start/stop orders, with a counter and a checksum), `OC_EP_STATUS` (`0xFF41`, the bus frequency, breakers, blackout, shed, overload and load) and `OC_EP_GEN` (`0xFF42`, each generator's power, slip and phase angle). J1939 does define generator-set messages, but the manual read lists most of them without their resolutions, and the standard that gives them is paid for ([bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/bus-interface.md#the-power-management-interface-v07)).

**The crane's messages** (open-crank v0.9). J1939 has no crane levers, spools or load moment limiter, so the crane uses three more messages of open-crank's own: `OC_CRANE_LEVERS` (PGN `0xFF50`, the operator's four lever axes, every 20 ms, from the bench at `0xFC`), `OC_CRANE_VALVES` (`0xFF51`, the controller's four spool commands with the limiter's utilisation and state, every 10 ms, from `0x27`) and `OC_CRANE_SENSORS` (`0xFF52`, the slewing and luffing angles, the boom's length, the rope and the luffing cylinder's pressure, every 20 ms, from the bench). The engines keep J1939: TSC1 to engine A, and both engines claim their addresses, `0x00` and `0x01`, as on `mixed` ([bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/bus-interface.md#the-cranes-interface-v09)).

## The checksum that a corrupted byte taught

The CAN CRC protects the wire, not the content. Before open-crank v0.3.1, a TSC1 whose speed byte was corrupted after the CRC had been computed reached the engine as a valid request. In the scenario built to show it, the engine went to **2194.6 rpm against a 2100 rpm target**, and the controller stayed in RUN, unaware (finding F-10, told in the history pages).

The fix is J1939-71's **message counter and checksum**, in TSC1's last byte:

- the **counter** (SPN 4206) goes up by one on every frame, 15 wrapping to 0;
- the **checksum** (SPN 4207) is `((sum >> 4) + sum) & 0x0F`, over data bytes 0–6, the counter and the four bytes of the identifier.

**The engine refuses a frame with a wrong checksum, or one that repeats the last counter.** A counter that *jumps* is accepted: frames lost on the way make it jump, and losing frames is not corruption. With the checksum, the engine refuses every corrupted TSC1 as if it were lost: in the closed-loop test it stays below 1600 rpm, and the controller faults because the engine stops honouring it (SR-5). Every TSC1 must carry it (SR-10, criterion G3), so a controller written before v0.3.1 fails today's suite.

## Address claiming: who is who on a shared bus

With one engine, an address is enough: `0x00` is the engine. With two engines on one bus (open-crank v0.5), an address no longer says *which* engine sent a frame, or which one a TSC1 will reach. Two nodes may even want the same address. **J1939-81**, network management, settles this. Every node has a **NAME**, and nodes claim addresses by announcing their NAMEs.

**The NAME** is a 64-bit number that describes the node. It is built from fields, low bits first:
- an identity number (a serial number);
- a manufacturer code;
- ECU and function instances;
- the function (0 is an engine);
- the vehicle system;
- the industry group (3 is construction equipment);
- the top bit, set if the node can pick another address by itself.

No two nodes of a machine share a NAME, so the NAME, not the address, says who a node is.

**The messages:**

| Message | What it says | In open-crank |
|---|---|---|
| **Address Claimed** (PGN 60928) | "I, with this NAME, take this address". The data is the NAME | sent by each engine at key-on, and by the claiming controller at its first step (`0x18EEFF27`) |
| **Cannot Claim** | the same PGN, sent from the null address `0xFE`: "I lost, and I have no address" | sent once by a node that loses; then it stays silent |
| **Request** (PGN 59904), for PGN 60928 | "everyone, say who you are" | sent by the controller before its claim; every node answers with Address Claimed |

**The rules:**

1. **The lower NAME wins an address.** When two nodes claim the same address, the one with the higher NAME loses. A node that cannot pick another address sends Cannot Claim and goes silent.
2. **Wait 250 ms after claiming.** A node sends nothing but answers to a Request for 250 ms after its first Address Claimed, so that a contender can still speak up. (Whether some address ranges may start at once is not settled by any public source the project read. open-crank waits on every claim, the conservative reading.)

**How the reference controller uses it** (on the two-engine machines):
- **It knows its engine by NAME, not by address.** Its engine is wherever the last Address Claimed carrying that NAME says.
- **Without its engine, it does nothing to it.** If its engine loses its address, or another NAME claims that address, the engine is unbound. Then the controller sends **no TSC1 at all**, so it can never command the wrong engine, and in RUN it faults ("engine address lost").
- **If another node wins `0x27`,** the controller sends Cannot Claim once and goes silent: no TSC1, no pump command, no DM1. The engine returns to idle through its 200 ms TSC1 timeout. The scenario `twin/mc_address_lost` plays this.

**The values have sources, or say they have none.** SAE J1939-81 is paywalled. open-crank's [bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/bus-interface.md#address-claiming-j1939-81) cites the Linux kernel's J1939 stack and AgIsoStack++ for each layout and value, and marks the rest **unverified**: the controller's function code (30, "management computer #1"), and a manufacturer code (2047) assigned to no one.

## The bus dictionary: a DBC

A **DBC** file is the industry's machine-readable description of a bus: every message, signal, scale and period. open-crank ships [`open-crank.dbc`](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/open-crank.dbc) since v0.3.2.

- **The DBC is a copy, and the contract is still `bus-interface.md`.** CI checks that the two agree: it encodes frames with open-crank's own encoders and decodes them with the DBC (cantools), signal by signal.
- It also checks that 33 deliberate errors in the DBC are caught (at v0.9.0 and v1.0.0; 27 at v0.7.0 and v0.8.0).
- open-rig reads the same DBC to decode a run's frames.

## Check yourself

<details markdown="1"><summary>1. Two nodes start sending at the same instant. What happens?</summary>

Arbitration: the frame with the lower identifier wins, bit by bit, and the other node backs off and retries. Nothing is corrupted. In J1939 the priority field is the top of the identifier, so a lower priority number wins.
</details>

<details markdown="1"><summary>2. The controller sends TSC1 every 10 ms. Is it in control of the engine?</summary>

Not necessarily. The engine might refuse, or the frames might be lost. The controller knows it is in control only when EEC1's SPN 1483 shows its own address (`0x27`). The reference controller faults if that does not happen within 500 ms (SR-5).
</details>

<details markdown="1"><summary>3. Why does the engine accept a TSC1 whose counter jumps from 3 to 6, but refuse one that repeats 3?</summary>

A jump means frames were lost on the way, which the request timeout already handles. A repeat means a frozen sender or a replayed frame, so the content cannot be trusted.
</details>

<details markdown="1"><summary>4. Why is a DM1 with two trouble codes sent as a BAM?</summary>

Two lamps bytes plus two 4-byte codes make 10 bytes, more than a CAN frame's 8. J1939-21's broadcast transport splits it into a TP.CM announcement and TP.DT pieces 50 ms apart.
</details>

<details markdown="1"><summary>5. Why are the operator's lever and the pump command on the bus at all?</summary>

So that a controller on a real board, which sees only the bus, receives its inputs and drives its load exactly as on a laptop. They are open-crank's own messages (`OC_*`), not J1939.
</details>

<details markdown="1"><summary>6. Two engines both want `0x00`. Which one keeps it, and what does the other do?</summary>

The one with the lower NAME. The other, which cannot pick another address, sends Cannot Claim (Address Claimed from `0xFE`) once and stays silent until key-off. In `twin_conflict_a_wins` engine A's NAME is lower; in `twin_conflict_b_wins` engine B's is.
</details>

<details markdown="1"><summary>7. Why does the reference controller follow its engine by NAME rather than by address?</summary>

Because on a shared bus an address can change hands. If it trusted `0x00`, a second engine that won `0x00` would get its TSC1. By NAME it binds only to its own engine, and without it it sends no TSC1 at all.
</details>

**Sources:** open-crank [docs/bus-interface.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/bus-interface.md) (including "Address claiming", "The two-stroke engine's control interface", "The power management interface" and "The crane's interface"), [docs/safety.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/docs/safety.md) (SR-5, SR-10, SR-12, SR-13), [ARCHITECTURE.md](https://github.com/Open-Heavy-Machinery/open-crank/blob/v1.0.0/ARCHITECTURE.md) §4.4; open-crank #35 (TSC1 counter and checksum), #38 (DM1 over BAM), #40 (the DBC), #43 (the controller's DM1), #58 (the J1939-81 codec), #59 and #60 (claiming in the engines and the controller), #86 (the crane's messages, the reference ECU's claim).
