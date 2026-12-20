# Mona · closed sides, inset rear

![Assembled computer](<Preview/01 Closed sides.png>)

For an untextured front and back, use **plate 1** of [the upright project](<Mona - upright - 3mm holes.3mf>) and the separate [04B outside-up daisy cover](<Print/04B Daisies - outside up - 3mm holes.3mf>). Skip plate 2 when printing 04B. Both parts in this folder go together. Use the inset back alongside the closed-side shell. The older flat-backed designs have a different perimeter.

| Plate | Part | Setup |
| --- | --- | --- |
| 1 | Monitor shell | Upright on the foot, 6 mm outside brim, snug supports from the bed, no raft |
| 2 | Daisy cover | Outside face down, no supports. The outer face will pick up the plate texture |

The project uses a P2S, 0.4 mm nozzle, 0.16 mm layers, four walls and cream PLA. Re-slice with your own machine, plate and material profile if any differ. The [separate upright shell project](<Print/02 Mona - upright.3mf>) has the same position as plate 1. Use the 3MF files to retain the print settings. The raw shell STL is face down. The [older face-down project](<Mona - face down on raft - 3mm holes.3mf>) is kept as an alternative. All dimensions are in millimetres.

## Outside-up cover 04B

Print the standalone 04B file as supplied. Only the hidden inside touches the bed. The screw recesses and flowers face up. The two 5.5 mm channels receive the ends of the speaker frames. Straight bridges run across the short dimension. A 0.16 mm profile with seven top layers finishes the exterior in parallel lines at 42 mm/s. No brim, raft or supports are required on this sliced plate. Estimate 2 h 05 min and 41 g of PLA.

Use the same six M3 × 6 screws. The cover has the same exterior and a flatter inside. Dry-fit it before tightening. Modelled clearance is 0.30 mm to the speaker boxes and 0.55 mm to the frame ends. If it rocks, check the speakers are fully seated and the cable is clear before fitting screws. Keep plate 2 as the alternative with extra internal clearance and an outside-down finish.

## Test first

[Small screw and surface sample](<Print/00 Fit - raft and M3 screws.3mf>) · approximately 20 minutes and 4.3 g of PLA on the supplied profile.

1. Let the print cool. Peel the raft away from the edges and inspect the flat underside of the large piece. The sample still uses the original raft. It demonstrates screw fit and the optional face-down finish. In the upright shell, the visible front prints as a vertical wall and the screw holes print horizontally. Check the screws by hand before assembly, as print orientation can affect the fit.
2. Put the thin flat tab on the short round post. Put the thick tab on the tall rectangular post with the screw-head recess facing up. Try an M3 × 6 socket-head screw through each. The tabs reproduce the two seat depths.
3. Check that the screw draws each tab down snugly and holds when gently lifted. Stop if it spins, binds or splits the post. A screw that only grips the loose tab can give a false impression of clamping. The nominal bore equals the screw diameter, so actual grip depends on printed shrinkage, material and extrusion. A loose test calls for a smaller receiving bore before printing the full housing.

## What changed

Only the oblong speaker grilles remain on the sides. A rectangular field of 15 straight cooling slots spans the same 39 mm of depth as each speaker grille. The top access holes are closed and the ceiling cable groove has been removed. The back sits 0.5 mm below the rear rim with 0.4 mm clearance per edge. The optional heart and sunset panels share the same mounting and cable geometry.

## Hardware

| Location | Count | Socket-head screw | Reach into plastic |
| --- | --- | --- | --- |
| Rear cover | 6 | M3 × 6 | 4.5 mm |
| Outer carrier holes into the shell | 4 | M3 × 6 | 3.6 mm |
| Pi through its own PCB into the four carrier posts | 4 | M2.5 × 8 | Keep the original B posts |

Lengths are measured below the head. Use the current monitor shell with all ten M3 screws. The B carrier’s four outer holes, the cover’s six through holes and the ten corresponding shell bores all have the same nominal 3.00 mm diameter. All are smooth, with no modelled threads. Older mounting instructions apply to their own revisions.

An M3 × 5 will reach 3.5 mm into each rear post and can be used for a trial fit of the cover. It reaches only 2.6 mm into the outer carrier posts. Reserve the 6 mm screws for the carrier if mixing lengths. These figures come from CAD and do not establish pull-out strength.

## Fit the cable first

![Lower corner exit on the right when viewed from the rear](<Preview/02 Rear cable.png>)

1. Disconnect power. Fit the keyboard's low-profile USB plug before inserting the Pi carrier. The assembly test allows 8 mm of plug projection past the USB socket. Dry-fit the actual adapter and carrier through the open back together.
2. Orient the flat USB-C elbow so the cable runs across the Pi towards its centre. Connect the lead with the power supply unplugged. The model assumes a 27 × 12 × 7 elbow and a 25 mm rigid plug plus strain relief measured along the cable, with a 13.2 × 8 cross-section.
3. Run the cable above the carrier, down the gap between the speaker boxes and under the speaker on your right when looking into the back. Keep the lead away from the screw tips, cones and fan. The orange line in the CAD shows the intended route. It is a cable reference only.
4. Guide the existing speaker leads in through the underside slot, lower the housing onto the keyboard and fit the latch. Slide the speaker frames along the rails. Hold the cable against the inside of the ceiling above the speaker and guide it into the lower channel as the frames move.
5. Hold the loose panel above the wire, drop its open bottom edge over the cord, then seat the panel straight into the rim. The round seat is 6.4 mm across with a 5.6 mm entry. The plug stays inside during this step. No cut or splice is needed.
6. Confirm the cover rests flat without screw pressure. Then fit six M3 × 6 socket-head screws by hand. The recesses are 6.3 × 3.25, through holes 3.0 and blind bores 3.0 × 12.5. A standard socket-head screw 6 mm long under the head reaches 4.5 mm into its boss. Start straight and stop at light contact. Do not force the screws. Keep the cord free of pinch points. The notch provides clearance only, so avoid pulling on the lead.

![Rear cover removed](<Preview/03 Open back.png>)

The cable model assumes a 4.4 mm flexible jacket. The route was checked with a 4.8 mm cable envelope and a 5.2 mm gauge at the opening. The tightest modelled centreline radius is 14 mm. Check the actual cable diameter, strain relief, adapter orientation and flexibility before printing. If it resists that bend, use a more flexible compatible lead, or change the route. Never force the plug or use the cover to compress a cable.

![Cutaway showing the orange reference cable](<Preview/04 Power route.png>)

## Existing parts

Keep the integrated keyboard, latch, full-post B carrier, screen bezel and two C speaker frames. Use four M2.5 × 8 screws to secure the Pi board to the posts. The four outer holes take **M3 × 6** screws into the shell. Each screw passes through 2.4 mm of carrier and extends 3.6 mm into the shell. Check the fit using the test above. Keep these short, especially at the power corner. The speakers retain their M4 screws. The Pi board's own four post holes are unchanged. The standalone fan, USB devices and loose wiring are not modelled in full. Check clearances and operating temperatures on the assembled machine.

The [STEP assembly](<CAD/Mona - rear power assembly.step>) includes reference objects. Use the printable parts in this folder for production. The mechanical checks are digital. This revision still needs a physical fit test.
