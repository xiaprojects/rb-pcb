# Radio navigation and altimetry

Sources read 2026-12-24: ICAO Annex 10 ILS chapter (old scan), TSO-C87 (1966), AC 43-2B (1980).
Check any number against the current edition before it goes into code.

## Localizer identifier, for rb-vor

Two or three Morse letters, possibly after the letter I, on a 1020 Hz tone (± 50 Hz), at a modulation
depth of 5 to 15 % (Annex 10, 3.1.3.9). So the listening filter must be at least 100 Hz wide,
and the tone is weak beside the navigation tones, which must be filtered out first. It is keyed
slowly, about seven words a minute, at least six times a minute: ten seconds of listening are enough. A station
under test sends no identifier: silence means "do not trust it".
The VOR chapter is **not** in `docs/input/`: its identifier figures still need a source.

## Radar altimeter, for rb-radar-altimeter

TSO-C87 asked, for 95 % of readings, for a better figure on the output that feeds other systems than
on the pilot's display, and for a visible warning when the signal is lost or the reading cannot be
trusted. It had to hold with sideways speed, bank and pitch, not only over a flat runway. For us:

- the 1966 figure for the pilot's display: ±5 ft up to 100 ft, ±5 % up to 500 ft, ±7 % above;
- lost signal is a state of its own, never the last height;
- quote accuracy for low height (below 100 ft) separately, because the callouts live there;
- test at bank and pitch, and over grass, water and crops.

## Barometer reference, for calibrating RB-01 and RB-02

AC 43-2B: the reference must be better than the instrument it checks. An error of 0.02 inHg is
already about 19 ft at sea level, which is too much. Correct for temperature and for the
height difference between the two instruments, and let both settle at the same temperature. A phone
or a weather station is not a reference.
