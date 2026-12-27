# Standards: what we read and what we take from them

Written 2026-12-24. The documents themselves are in `docs/input/`, which is git-ignored because most
are copyrighted. **They must never be committed, and neither may text, tables or figures copied
from them.** These pages hold our design consequences in our own words, with the section to look up.

| Page | For |
|---|---|
| [environment-do-160.md](environment-do-160.md) | Every board and box: supply, spikes, emissions, static, temperature |
| [software-do-178.md](software-do-178.md) | RB-01 and RB-02 certification roadmaps |
| [radio-and-altimetry.md](radio-and-altimetry.md) | rb-vor, the radar altimeter, the barometer |

The plan that uses these pages is [docs/certification/roadmap.md](../certification/roadmap.md).

Nothing here makes a board compliant. Rule 1 of [CLAUDE.md](../../CLAUDE.md) holds: these are
reference designs.

## The documents on the shelf

| Document | Edition here | Current? | Use |
|---|---|---|---|
| RTCA DO-160D / EUROCAE ED-14D | 29 July 1997 | **Superseded by DO-160G.** DO-160H is expected in March 2027: ask which applies | Design targets only |
| RTCA DO-178B | 1 December 1992 | **Superseded by DO-178C (2011)** | Concepts; section numbers partly moved |
| ICAO Annex 10, ILS chapter and Attachment C | older scan, plus 2009 amendment proposals | Superseded | Signal format of ILS |
| FAA TSO-C87 | 1 February 1966 | Superseded | Accuracy a radar altimeter was asked for |
| FAA TSO-C67 | 15 November 1960 | Superseded | History |
| FAA AC 43-2B | 16 October 1980 | Check with the FAA | Calibrating a barometer reference |
| EGPWS MK V / MK VII pilot's guide | 2000 | – | **Marked by the manufacturer as unpublished and proprietary. Not digested. Do not use it for our alerts**; the public basis is in roastbeef `docs/tech-debt/terrain-alerts.md` |
| Micro SAR thesis (BYU, 2002) | – | – | Background for FM/CW radar, not digested |
| TACAN and DME pages, test-set brochures, EUROCAE price list | – | – | Not used |

Before any claim of compliance or a laboratory booking: buy the current edition and check
every number against it.
