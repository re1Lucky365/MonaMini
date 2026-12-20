# Mona Classic Four • 4 GB feasibility

**Engineering review only.** The two-layer A0 board connects the eight keys, dial, stereo outputs and microphone to a USB host. The Linux computer supplies the 4 GB RAM. The integrated controls board remains a costing proposal. There is no custom Linux motherboard or production release in this folder.

## Files and checks

- [Preview](<Board preview.svg>) shows the switch side with both layers visible. [KiCad](<Mona A0.kicad_pcb>) contains the editable A0 layout. [Pin map](<Pin map.csv>) uses millimetres from the rear left, viewed through the switch side.
- [Electrical checks](<Electrical checks.txt>) cover explicit copper before filling zones. KiUtils read back 14 footprints, 23 connected nets and 23 vias. This standalone layout still needs schematic capture, independent pin review, zone refill and native KiCad DRC. No Gerbers are supplied.
- [STEP](<Mona A0 fit.step>) contains the shell, board with 107 component holes and simplified envelopes. The STEP passed reimport with 16 valid solids. The floor was checked separately. The corner relief clears a screw boss. The eight switch bodies were checked seated. The carrier and underside module envelopes cleared the shell in 37 vertical samples at 1 mm intervals. Neither insertion with key bodies attached nor a continuous swept volume was tested.

## Before building

1. Confirm the [Pico 2](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf), MX and [amplifier module](https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp/pinouts) drawings against the samples. A0 uses a 1.6 mm PCB, 22 mm pitch, 4 mm stagger and 19.05 mm row spacing. The front right switch overhangs the corner relief and relies on the plate. Check the plate clips and switch pin lengths, PCB support and flex. No mounting screws secure this PCB.
2. Review assembly access. Trial-fit header strips before seating the board on the plate-mounted switches. Keep top-side header ends within the 1 mm allowance. Solder switch pins before fitting underside modules. Allow 5 mm between carrier and module PCBs, components toward the floor and Pico USB toward the dial. Validate low-profile direct speaker leads, cable strain relief, plug bend and field access to BOOTSEL. The STEP omits cables, screw heads, via holes, individual electronic parts and tolerance stack-up. The dial envelope uses the existing mounting position.
3. Check the pin list and firmware together. J1 is a wired KY-040, J2 an INMP441 with L/R grounded. U2 and U3 assume the Adafruit-style header order and valid SD_MODE and gain defaults. Each speaker needs its own two amplifier outputs. Check left and right channel selection under playback.
4. The firmware requests 400 mA over USB. J3 is reserved for a protected, regulated 5 V amplifier branch from the same supply, with shared ground. A0 provides no input protection on J3. Verify the external harness, startup and shutdown sequence, reverse current, thermal margin, speaker load, USB current and rail drop before use.
5. Qualify Linux, USB host audio and HID, SPI display, Wi-Fi, storage, local speech latency and thermals in the closed case. The current LCD overlay is Broadcom-specific. A change of host requires a new mounting and display check. Test a full sample before committing to a batch.

The project sources are in work/mona-pcb. Rebuild the KiCad layout with board.py and check it with verify.py using KiUtils, Shapely 2 and NetworkX. Run fit.py with build123d and preview.py with standard Python.
