# Mona · Speaker frames with printed M4 threads

Use the 3MF files in this folder for the revised cream speaker frames. The older 01 and three-plate projects use smooth holes intended for a tap. Keep the original shell, Pi carrier, spacers and rear cover.

## Start with M4 quick check.3mf

Use the same spool and settings for the test and both frames. The 0.4 mm P2S project uses 0.08 mm layers, four walls and no supports. Keep the posts pointing up at 100% scale. Leave the screw tip room to emerge below the little test strip.

Start the actual M4 screw straight into the raised side of the two-dot hole. Turn it with your fingers, gently. Try three dots if it binds or one if it wobbles. Try the smaller fit too if in doubt. Choose the smallest option that threads smoothly and has no side play. Stop if it needs force or the post starts to whiten. The dots mark fit, not screw count.

| Dots | Fit | Print only this matching pair |
|---|---|---|
| One | Snug | Pair - M4 speaker frame A.3mf |
| Two | Medium | Pair - M4 speaker frame B.3mf |
| Three | Roomy | Pair - M4 speaker frame C.3mf |

The short strip tests thread entry. The optional 00 M4 fit test reproduces the full blind post depth if the short test is inconclusive. It uses the same dot markings. The STL or STEP of each frame contains one part. Each matching 3MF pair already contains both.

## Assembly

Dry-fit each speaker on its frame with its circular faces looking through the opening. Ensure the four mounting tabs rest on the posts. Start all four M4 × 12 mm socket screws through the tabs loosely by hand, then gently snug opposite corners in turn. Use eight screws in total. The design assumes a 2 mm tab and a maximum of 10 mm of screw projecting below the tab. Check that the head bears securely on the tab and the screw does not bottom out. Slide both frames into the original tracks. The M3 back cover and M2.5 Pi mounting screws remain unchanged.

The [M4 coarse profile](https://amesweb.info/Screws/metric-internal-thread-dimensions-chart.aspx) is the starting point for the model. All three holes have right-hand 0.70 mm pitch with intentional extra radial clearance of 0.10, 0.16 or 0.22 mm for the printer. These are test fits for PLA. The digital checks verify the model and sliced pitch. Physical fit and retention still depend on the print and screws.

## Rebuilding

The source in Reference uses Python with build123d 0.14, numpy and trimesh. From Reference, run the following in a fresh output and scratch directory. Slice the resulting STL files separately after any change.

    python3 make_threads.py ../new-parts ../scratch quick sample B A C
