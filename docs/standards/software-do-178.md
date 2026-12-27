# Software: what DO-178 asks of RB-01 and RB-02

Source: DO-178B (1992), read 2026-12-24. The projects follow **DO-178C**, the current edition; this
page keeps only what is the same idea in both. The RB-01 plan is roastbeef
`docs/certification/roadmap.md`; the RB-02 plan is a draft in rb-esp, not published yet.

DO-178 does not certify a product. It lists the evidence an authority expects for the software, and
how much depends on what a failure does to the aircraft (level A, catastrophic, to E, no effect).

| Idea | Section in B | RB-01 | RB-02 |
|---|---|---|---|
| Level comes from the safety assessment | 2.2 | FHA exists | **no FHA**: first step |
| Parts of different level must not disturb each other | 2.3.1 | one process holds everything; to be split | one firmware image: everything takes the highest level |
| A monitor can protect a function | 2.3.3 | stale-data flags, sensor quorum | INOP flag |
| What the user may change must not harm | 2.4 | addons and settings: keep addons out of the certified configuration | build options, settings |
| Loading software in the field | 2.5, 7.2.8 | update has a checksum, no signature | same question for the flashing tool |
| Plans before work | 4, 11.1–11.5 | development process and configuration plan exist | none |
| Requirements first, traced to tests | 5.1, 5.5 | `RB-HLR-…` with `Covers:` tags, checked by CI | host tests exist, no requirement IDs |
| Tests from requirements, normal **and** abnormal input | 6.4.2 | growing | parsers partly |
| Every problem recorded and closed | 7.2.3 | GitHub issues | GitHub issues |
| Someone else checks | 8 | one maintainer: **the weak point** | same |
| Credit for hours in service | 12.3.5 | needs controlled versions and recorded problems | same |

## What to do from today, at almost no cost

1. **Service history counts only if it was recorded.** With more than 100 builders we have hours, but
   no credit for them unless we know the version, the hours and the problems of each unit.
   Collect: product, version, hours flown, problems. No registrations.
2. **Second pair of eyes.** Function owners who approve pull requests (`rb-platform`) are the start
   of independence. An AI review helps but is not a person's approval.
3. **Dead and deactivated code.** Code that is compiled in but switched off must be listed and
   shown to stay off. RB-02 has whole directories to look at.
4. **AI-written code** gets no special treatment: same requirement, test and human review. Record in
   the pull request that an agent wrote it.
