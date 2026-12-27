# Environment: design targets from DO-160

Source: DO-160D (1997), read from the scan on 2026-12-24. Sections 4, 15, 16, 17, 21 and 25 only.
Tests are run on the **complete box**, not on a board. DO-160G changed several sections, so these
are targets for design, not limits for a test plan.

## Supply input, 14 V aircraft (sections 16 and 17)

RB products are fitted to 14 V aircraft. The standard's 28 V figures are halved for them.

| Condition | Target for a 14 V box | Section |
|---|---|---|
| Normal range | works from 10.0 to 16.1 V | 16.5.4.1 |
| Engine start | 6 V for 7 s: may stop, must recover alone | 16.5.4.3 |
| Slow loss of voltage | to 0 V over 10 min, then recovers | 16.5.4.2 |
| Short interruptions | up to 50 ms (category B), 200 ms (A) | 16.5.2.3 |
| Normal surge | 20 V and 7.5 V, 30 ms each | 16.5.2.4 |
| Regulator failure surge | 30 V for 100 ms, 20 V for 1 s: no damage | 16.5.4.4, B |
| Spike | 600 V open circuit from 50 Ω, about 10 µs (A); twice the line voltage (B) | 17 |

What this means for a design:

- **Never feed a board from the aircraft bus through a USB car adapter and call it done.** Use an input
  stage rated 40 V or more, reverse protection, a transient suppressor that does not conduct at
  20 V for 1 s, and a common-mode filter.
- The converter must start and restart cleanly from a slow ramp. A brown-out is worse than a cut:
  the processor must be held in reset until its supply is good.
- RB01HAT takes 5 V from the Raspberry Pi, so all of this belongs to the RB-01 supply, which has no
  reference design in this repository. **That is the first gap to close.**
- A Raspberry Pi loses its log on a 50 ms cut. Holding 5 V at 5 A for 50 ms needs about 1.25 J, so
  store it at the input voltage or accept a restart and say so in the manual.
- For 28 V aircraft, double the figures: a 40 V converter is then not enough.

## Radio emissions (section 21)

The limits have deep notches where aircraft receivers work. In the 1997 edition, for equipment in
a cabin: about 100–150 MHz, 1020–1100 MHz and 1525–1680 MHz; equipment in view of the antennas also
has one around the glide slope at 320–340 MHz and one just above 5 GHz. In our terms: **VHF radio,
VOR and localizer; 1090 MHz traffic; GPS.** An ultralight's cockpit has no metal skin between
panel and antennas, so design for the stricter case.

- Check clocks and their harmonics against 108–137, 1090 and 1575 MHz at the schematic stage: display
  clocks, SPI and I²C edges, converter frequency and Ethernet.
- Switching converter: a small hot loop, a shielded inductor, a fixed frequency.
- Four layers with an unbroken ground plane under every fast signal. No slots.
- Filter every wire that leaves the box, at the connector. Cables are the antennas.
- Display flat cables and HDMI are the usual suspects: keep them short and shielded.
- Check early with an RTL-SDR: plan in the `rb-emc-scanner` project. It finds problems, it does not prove
  compliance.

## Static electricity (section 25)

One category: 15 kV air discharge, ten pulses of each polarity, on every point a person can touch,
box powered. So: suppressors at each connector and button, touch controllers with a ground path
around the glass, no bare board edges at the panel. The box must keep working, not only survive.

## Magnetic effect (section 15)

The result is the distance at which the box moves a compass by one degree; the best class is less
than 0.3 m. It matters to us twice: for the aircraft's compass, and for our own magnetometers. Keep
speakers, fans, magnetic mounts and high-current loops away, and run supply and return as a
twisted pair. **Measure it for every RB box and put the distance in its installation manual**: it
needs only a compass and a ruler.

## Temperature (section 4)

The mildest cockpit category asks for operation at −15 °C, and −20 °C in an unpressurised
aircraft of the kind our builders fly. It also asks for survival, switched off, from −55 to +85 °C.
Choose parts rated −40 to +85 °C. The Raspberry Pi 5 is specified from 0 °C: see roastbeef
`docs/certification/hardware/platform-assessment.md`.

## Checklist for a new board

- [ ] Supply table above answered line by line, or "fed by …, which does it"
- [ ] Parts rated −40 to +85 °C, exceptions listed
- [ ] Clock and harmonic table against the four bands
- [ ] Suppressor and filter at each connector
- [ ] Unbroken ground plane; converter layout reviewed
- [ ] Connectors that lock; heavy parts fixed for vibration (section 8, **not yet read**)
- [ ] Compass distance measured on the finished box
- [ ] What was not tested is written in the README

Sections still to read: 5 to 8 (temperature change, humidity, shock, vibration), 18 to 20
(susceptibility), 22 (lightning).
