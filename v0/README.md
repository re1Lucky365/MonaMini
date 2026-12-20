# MonaMini v0

[All versions](../README.md)

Mona is a miniature Raspberry Pi computer with a 3.5-inch landscape screen, eight mechanical keys, a volume dial and side-firing stereo speakers. A Pico 2 handles the keys, dial, two amplifiers and a digital mic over one USB data connection.

![Mona in cream with a pink bezel and orange flower](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Preview/01 Classic Four Mona.png>)

## What you can build

- [Enclosure and keyboard](#build-the-classic-four) with printable parts, editable CAD and assembly notes
- [Pico firmware](work/pico-mic/) for the keyboard, dial, stereo speakers and microphone
- [Mona Desk](work/project-desk/README.md) for the Pi display, including the project terminal, voice assistant, music controls and automations

Desk uses your own accounts. Review the [local configuration](work/project-desk/README.md#local-configuration) before enabling agents or voice access. The keypad lock controls the display and input. Keep sensitive data off shared devices.

## Build the Classic Four

Start with the [inset shell guide](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Inset back/README.md>). Pair shell 07 with the four-screw daisy back without a cable notch. Use M3 × 6 screws for both the carrier and the back. Feed the speaker leads through the lower rim one at a time before installing the speakers. The raised speaker mounts leave 5.95 mm underneath for wiring.

[Rear panel](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Inset back/Preview/Inset rear.png>) · [Lower rim](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Inset back/Preview/Lower rim.png>) · [Inside](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Inset back/Preview/Open rear.png>) · [Assembly STEP](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Inset back/CAD/Fit assembly.step>)

| Part | Files to use |
| --- | --- |
| Monitor | [Cream shell 07, front up](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Inset back/07 Mona - inset shell - front up.3mf>) · [Daisy back, outside up](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Outside up/01 Mona - OUTSIDE UP - daisy back - no notch.3mf>) |
| Screen | [Carrier B, LCD 1 mm right](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Flush base/01 Mona - LCD 1 mm right - carrier B.3mf>) · [Pink bezel](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/03 Centred pink frame.3mf>) · [Orange flower](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Print/06 Tangerine flower.3mf>) |
| Controller | [Keyboard shell, inset floor, dial and latch](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Reuse - original case/Keyboard>) · [eight caps](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Reuse - original case/Keycaps>) |
| Mechanical design | [Build instructions and source](work/keyboard-base/bloom-four/) · [CAD](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Inset back/CAD/>) · [Print meshes](<outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Inset back/Print/>) |
| Pico 2 | [Stereo, keypad and microphone firmware](<outputs/Keypad/INMP441/Mona Pico 2 - stereo and INMP441.uf2>) · [source and build steps](work/pico-mic/) · [mic diagram](<outputs/Keypad/Mona - INMP441 wiring.png>) |

**For the cream case, open the 07 3MF as a project in Bambu Studio.** It includes three support blockers that keep the speaker and roof vents clear. The STL contains only the shell. Print with the front facing up and the open back on the plate.

Reuse the pink bezel and the no-notch daisy plate if you already have them. The revised carrier shifts the LCD 1 mm to the right. Check the screen alignment, cable clearance and panel fit before tightening the screws.

Use the 480 × 320 SPI LCD, the Pi 5, eight full-height MX-style switches, one KY-040, two MAX98357A modules, two separate passive speakers and one INMP441. Check your speaker tabs and printed screw fit before final assembly.

## Controls and sound

Physical order, with the screen behind the keyboard. GPIO numbers below refer to the Pico 2. Each switch connects its GPIO to ground when pressed.

| Row | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| Screen side | Back · GP3 | Up · GP2 | Undo · GP1 | Talk · GP0 |
| Front | Left · GP7 | Down · GP6 | Right · GP5 | Send · GP4 |

The keys report USB digits 1 through 8 in row order. The host assigns their actions. The encoder uses GP9, GP10 and GP11 for CLK, DT and push. Speaker mute and microphone capture are independent. For BCLK, LRCLK and DIN respectively, the left amp uses GP12/13/14 and the right uses GP16/17/18. The mic uses GP20/21/22 for SCK, WS and SD. See [the firmware notes](work/pico-mic/README.md) for power, input selection and the USB audio checks.

### Pi software

[Mona Desk](work/project-desk/README.md) runs the project picker, voice input, terminal and keypad controls. See the [quick start](<outputs/Mona Desk/Quick start.md>) for the launcher, apps and volume dial. It defaults to `~/Projects/MonaMini`. Keep your project list and unlock settings in the local configuration directory. **The included agent launchers enable automatic approvals.** Review the permissions and mount settings before starting Desk.

For hardware checks, run one of these utilities at a time.

* [Display](work/mona-lcd/) contains the device tree overlay source and a framebuffer check. The [flower](work/flower/cosmos.rgb565) is 480 × 320 RGB565. The helper looks for an ILI9486 framebuffer.
* [Key tester](work/keypad-lcd/) uses Python evdev and the adjacent art.zip. Run it on the Pi with permission to read the keypad and write the framebuffer.
* [Hold-to-talk](work/talk-dictation/) uses the tester module, Pillow, evdev, Vosk and PipeWire's pw-record. Place vosk-model-small-en-us-0.15 next to talk.py and put the key tester folder on PYTHONPATH. Set MONA_TALK_SOURCE to the Pico input node from the local PipeWire configuration. The fallback targets the earlier USB mic. Use one LCD application at a time. Hold Talk to dictate and tap Undo to remove the last phrase.

The Pico firmware was rebuilt and compared with the included UF2. The latest physical enclosure and the complete Pi-side dictation path using the Pico mic still require hardware checks.

## Parts and experiments

See the [parts workbook](outputs/Mona-BOM.xlsx). The [square Waveshare screen test](<outputs/Mona 4GB pilot/Screen test/START HERE.md>) is a separate bench experiment. The Classic Four housing takes the 3.5-inch display.

The [4 GB PCB feasibility study](<outputs/Mona 4GB PCB/Read first.md>) includes a draft control board for review.

## Project history and privacy

[Work](work/) includes generators, firmware iterations and previous board experiments. [Outputs](outputs/) holds designs, build guides, animations, prints and test parts. [Archive](archive/) preserves distinct earlier kit contents and sanitised provisioning examples. These examples contain placeholders and can modify disks or devices if adapted. Keep them separate from the current Pi build.

Desk starts with an example project and no scheduled jobs. Configure your own projects, schedules, voice permissions and accounts on the device. See the [local configuration guide](work/project-desk/README.md#local-configuration).

This is a source snapshot. Duplicate bundles are unpacked or consolidated. Local credentials, SSH material, board dumps, personal references, raw photos, storage inventories, transient toolchains, vendor images and caches are excluded. Never commit a live device environment or a firmware backup. Review new slicer exports for embedded machine paths and identifiers. The included 3MF projects may contain sliced toolpaths. Open them in your slicer, check the printer and material profiles, and slice again for your machine.

## Reuse

Original hardware designs use CERN-OHL-P-2.0, software uses MIT and original documentation and art use CC BY 4.0. See the [licence scope](../LICENSE), [full texts](../LICENSES/) and [third-party notices](../THIRD_PARTY.md).
