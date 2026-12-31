# Certification roadmap for the boards

Status: **first draft, 2026-12-27. Nothing started, nothing here is certified.** Written by engineers, not the opinion of
a DER (FAA) or CVE (EASA). The order and the scope are a proposal until the owner confirms them.

This page holds only what the boards need. The routes, the assurance levels and the software plan are in the
[RB-01 roadmap](https://github.com/xiaprojects/roastbeef/blob/HEAD/docs/certification/roadmap.md), whose Step 8 (hardware
and environment) this page feeds. Engine monitoring is tracked in
[rb-ems-go #25](https://github.com/xiaprojects/rb-ems-go/issues/25). Reading notes: [docs/standards/](../standards/README.md).

## What a board can and cannot claim

- **A board is never certified by itself.** An authority approves equipment in an aircraft, and DO-160 tests the finished
  box. What a board can do is bring evidence: requirements, parts, reviews, test reports.
- These are reference designs. A builder's copy is not the unit that was tested, unless its parts and its build are
  controlled. An approval would cover one named configuration, built by one responsible organisation.
- Everything below assumes the RB-01 hazard assessment holds: supplemental equipment, VFR, the required instruments stay in
  the aircraft ([FHA](https://github.com/xiaprojects/roastbeef/blob/HEAD/docs/certification/fha.md), A1 to A6).

## Where we are

| Item | State on 2026-12-27 |
|---|---|
| RB01HAT Rev 0 | Design data and protoboard layouts. **No board assembled, no bench test** |
| RB01HAT Rev A | Not started. The KiCad concept board is a picture, not a design |
| 14 V supply input | No reference design in this repository |
| Data checks | `make check`: 0 errors, 2 expected warnings. `make rbems`: 0 errors, 5 warnings (updated 2026-12-31) |
| Requirements | R1 to R6 and N1 to N4 exist, mostly not testable as written, not traced |
| Failure analysis, component file, independent review | None |
| Automatic checks on GitHub | None |

## What the RB01HAT feeds

The levels are the RB-01 FHA's preliminary ones, not ours. A board does not choose its own.

| Part of the HAT | Function | FHA row | Level proposed there |
|---|---|---|---|
| U1 ICM-20948 | Attitude, heading | ATT-1 to -3, HDG-2 | D |
| U7 MS4525DO | Indicated airspeed | SPD-4 | D |
| U3 to U6, U9 to U12, U8 | CHT, EGT, oil, battery | EMS-1 | D |
| U2 BME680 | Cabin air | no row | to be assessed |

At level D, AMC 20-152A does not ask for DO-254. It leaves the parts to be managed, and the environment to be tested
([platform assessment](https://github.com/xiaprojects/roastbeef/blob/HEAD/docs/certification/hardware/platform-assessment.md), 2.2).
A higher level would change this whole plan.

## The steps, easiest first

| # | Step | Result | Who | Needs |
|---|---|---|---|---|
| 1 | Control the configuration | checks on every pull request, protected main branch, a tag for each revision | agent, owner | – |
| 2 | Failure analysis of the RB01HAT | `RB-01/rb01hat/docs/09-failure-analysis.md` | agent drafts, owner decides | – |
| 3 | Testable requirements | numbered requirements, each with a method and a trace | agent drafts, owner approves | 2 |
| 4 | Component file | exact part, temperature range, life cycle and second source for each line | agent, owner | – |
| 5 | Assemble Rev 0 and run the bring-up | bench report on the issue | owner | decisions D2, D3 |
| 6 | Choose the platform | HAT on a Pi 5, or a carrier for the Compute Module 5 | owner | 4 |
| 7 | 14 V supply input | a reference design, with its own failure analysis | owner, agent | 6 |
| 8 | Rev A design | schematic, board, and a review by somebody who did not draw it | owner, reviewer | 2, 3, 5, 6 |
| 9 | Checks before the laboratory | interference, cold and heat, supply interruptions, compass distance | owner | 7, 8 |
| 10 | DO-160 tests on the complete box | laboratory report | laboratory | 9, route agreed with a DER or CVE |
| 11 | Data package | drawings, parts, build and test procedure, installation limits | responsible organisation | 10 |

Steps 1 to 4 need no hardware: 1, 2 and 4 can start now, 3 follows 2. If the project stops after them, builders still get a safer board.

## Start here: the first four work packages

Each is one issue and one pull request, under the
[shared process](https://github.com/xiaprojects/rb-platform/blob/main/docs/development-process.md): the issue first, then
the owner's yes, then the work.

### WP1: control the configuration

- A GitHub workflow runs `make check` in `RB-01/rb01hat` and `RB-01/rb01emshat_protoboard` on every pull request.
- It also runs `make docs` and fails if `docs/generated/` differs from what is committed.
- It fails if git tracks a file under a path that must stay out: the commercial folder, `docs/input/`, fabrication outputs.
- The owner protects the main branch and defines the tag names, for example `rb01hat-rev0`.

**Done when** a deliberate pin clash in a test branch makes the check red, and nobody can push to the main branch directly.

### WP2: failure analysis of the RB01HAT

For each part, net and connector: how it fails, what the pilot sees, how it is detected. "Lost and shown as lost" is the aim;
"wrong and looks right" is what we look for. These are known already and go in first:

| Failure | Why it matters | Detected today? |
|---|---|---|
| Open thermocouple on a MAX31856 | No fault line is wired, so only software can see it. rb-ems-go does not switch on the open-circuit test or read the fault register | **No**, see [doc 07](../../RB-01/rb01hat/docs/07-rb-ems-alignment.md) |
| Two chip-selects or two thermocouples swapped | Right temperature, wrong cylinder | No. Only by warming one probe at a time |
| I2C1 stuck | IMU and airspeed sensor share it: attitude and airspeed go together. The FHA rates them one by one | To be checked |
| The Pi's 3V3 lost or low | Every sensor but the ADS1115 goes together | To be checked |
| One MAX31856 holds MISO | Can corrupt the other three channels of its bank | To be checked |
| Translator U14 fails short | 5 V on a Pi input rated for 3.3 V | No |
| ADC input wire broken | Rev 0 has no pull or clamp on the inputs: the reading is undefined | To be checked |

**Done when** every fitted part in `parts.csv` and every connector has a row, and each undetected failure has a requirement or
a written reason to accept it. Results that change a hazard go to the RB-01 FHA as an issue in roastbeef.

### WP3: testable requirements

- Rewrite R1 to R6 and N1 to N4 so that each one can pass or fail, and add those that WP2 produces.
- Give each a method: `test`, `bench`, `analysis` or `review`. Most of what `make check` enforces is already a requirement
  that nobody has written down.
- Proposed form: `RB-HWR-HAT-nnn`, next to roastbeef's `RB-HLR-…`. The owner confirms the name first (D5).

**Done when** each requirement names its method and its evidence, and those without evidence are listed.

### WP4: component file

- For each BOM line: manufacturer, exact part number, rated temperature, life-cycle status, data sheet revision, second source.
- List every part not rated −40 to +85 °C. For breakout modules, say that the seller can change the parts without notice.
- Check the ICM-20948 first: its life-cycle status has not been checked, and decision RA-1 depends on it.

**Done when** no fitted part is described only by a generic name, or the row says why it cannot be better for Rev 0.

## Decisions for the owner

| # | Decision | Proposal | Blocks |
|---|---|---|---|
| D1 | Which box carries the RB01HAT in the first certified configuration, RB-01 or RB-04? Which functions? | RB-01, supplemental, engine data first | 10 |
| D2 | Protoboard variant to build | [`nocut3`](../../RB-01/rb01emshat_protoboard/docs/05-no-cut-v3-mixed-supply.md): no cuts, fewest wires, keeps the 5 V ADC scaling. Only if the airspeed module's I2C lines are measured to stay at 3.3 V | 5 |
| D3 | Oil pressure: A3 on the HAT, or the second ADS1115 at 0x49 that rb-ems-go reads | **decided 2026-12-31: the second ADS1115 at 0x49** (issue #6). Rev 0 uses A1 of the first ADC, in place of rail50. Open: range, output and supply of the generic automotive sender | 5 |
| D4 | HAT on a Pi 5, or a Compute Module 5 carrier for Rev A | decide before drawing Rev A. The Pi 5 is specified from 0 °C and the RB-01 assessment recommends the carrier | 6 to 11 |
| D5 | Requirement names and tag names | as in WP1 and WP3 | 3 |
| D6 | Who reviews what the owner designed? | a second person. An AI review does not count as independent | 8 |
| D7 | Who holds the approval and controls production? | ask the DER or CVE together with the route | 10, 11 |

## DO-160: who answers what

DO-160G is the edition in force. RTCA expects to publish DO-160H in March 2027
([committee plan, September 2026](https://www.rtca.org/wp-content/uploads/2026/09/SC-135-TOR-Approved-2026-09-24.pdf)).
**Do not buy the standard or book a laboratory before asking the DER or CVE which edition applies.** The categories are chosen
then. Our design targets come from the old edition D: [environment-do-160.md](../standards/environment-do-160.md).

| Subject (section) | Decided mostly by | Early check |
|---|---|---|
| Temperature, altitude (4) | computer board, displays, parts | component file, then a cold start in a chamber |
| Temperature change, humidity (5, 6) | box, coating | **not read yet** |
| Shock, vibration (7, 8) | connectors, sockets, modules | **not read yet**. Rev 0's socketed modules are not meant to pass |
| Compass (15) | box, speakers, supply loops | compass and ruler |
| Supply, spikes (16, 17) | the 14 V input, which does not exist yet | bench supply with ramps and cuts |
| Susceptibility (18 to 20) | sensor wires, filters, ground plane | **not read yet** |
| Emissions (21) | layout, cables, displays | [rb-emc-scanner](https://github.com/xiaprojects/rb-emc-scanner), finds problems only |
| Lightning (22) | route and installation | **not read yet** |
| Static (25) | connectors, buttons, screen edge | laboratory |

## Not checked

- The legal routes (NORSEE, CS-STAN) and the current issue of each document, except DO-160. The newest CS-STAN found in a
  search on 2026-12-27 was Issue 4, of 2022.
- Costs and dates. Nobody has asked a laboratory, a DER or a CVE.
- Boards outside the RB01HAT. A new board starts with the checklist in
  [environment-do-160.md](../standards/environment-do-160.md) and its own WP2 to WP4.

## Progress log

- **2026-12-27**: first draft.
