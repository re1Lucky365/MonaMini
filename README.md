# MonaMini

MonaMini is a tiny Raspberry Pi computer with eight mechanical keys, a voice assistant and stereo speakers. The case, keyboard and screen bezel are 3D printable.

![Mona in cream with a pink bezel and orange flower](<v0/outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Preview/01 Classic Four Mona.png>)

## Choose a build

Each version has its own enclosure, wiring, firmware and software. Use the files from one version together so the parts line up.

| Version | Hardware | Start here |
| --- | --- | --- |
| [v0 · Classic Four](v0/) | Raspberry Pi 5, Pico 2 and 3.5-inch landscape LCD | [Build guide](v0/README.md#build-the-classic-four) · [Parts list](v0/outputs/Mona-BOM.xlsx) |

## Inside v0

- [Enclosure guide](<v0/outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Inset back/README.md>) covers the printable shell, speaker mounts and assembly sequence.
- [Pico 2 firmware](v0/work/pico-mic/README.md) handles the switches, dial, stereo output and microphone over one USB connection.
- [Mona Desk](v0/work/project-desk/README.md) runs the project terminal, music controls, games and voice assistant on the Pi.

Desk uses your own accounts. Read the [local configuration guide](v0/work/project-desk/README.md#local-configuration) before enabling agent access. The included terminal launchers enable automatic approvals.

## Licences

The original hardware uses CERN-OHL-P-2.0, software uses MIT, and documentation and artwork use CC BY 4.0. See the [licence scope](LICENSE), [licence texts](LICENSES/) and [third-party notices](THIRD_PARTY.md).
