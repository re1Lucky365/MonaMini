# Mona Stereo Keypad and Mic

Raspberry Pi Pico 2 (RP2350) with two separate MAX98357A amplifiers, a KY-040 encoder, eight keys and one INMP441. This is a standalone fork of ../rotary-control. USB presents the same Pico 2 Keypad HID name and a Mona Stereo USB Audio Class 2 device with mono input and stereo output at 48 kHz.

## Wiring

Power down first. Physical numbers refer to the Pico 2. VDD shares the knob’s 3V3(OUT) supply on pin 36. Connect GND to 28 and L/R to a spare ground such as 38. SCK is GP20 on 26, WS is GP21 on 27 and SD is GP22 on 29. The inputs are separate from GP12/13/14 and GP16/17/18 for the two speakers. The local diagram is in outputs/Keypad one level above the INMP441 folder.

The firmware leaves PIO1 stopped until the USB host opens the input stream. Capture uses the left slot, 64 clocks per audio frame, 16-bit mono USB samples, high-pass DC rejection and about 18 dB of fixed digital gain. The knob controls speaker level and speaker mute. Mic capture is independent of that mute. TALK still reports key 4. The host application decides when to listen. The legacy UART link carries key and dial events only. Audio requires USB data.

## Rebuild

Use Pico SDK 2.2.0 with its TinyUSB submodule at 86ad6e56c1700e85f1c5678607a762cfe3aa2f47. This build used Arm GNU Toolchain 15.2, CMake 4.1 and picotool 2.3.1. Set PICO_SDK_PATH and run from this directory.

```sh
cmake -S . -B build -DPICO_BOARD=pico2 -DPICO_NO_PICOTOOL=1 -DMONA_SEPARATE_AMPS=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build -j6
python3 check_build.py build
picotool uf2 convert build/mona_keypad.elf mona-mic.uf2
```

The installed UF2 passed picotool load -v and a second picotool verify. macOS enumerated the same Pico serial, its HID keyboard, and Mona Stereo with 1 input and 2 outputs at 48000 Hz. TALK routing on the Pi still needs an end-to-end test.


## Mac hardware checks

The optional macOS diagnostic uses Homebrew PortAudio and libusb. It opens only the named Mona Stereo USB input, never the system default. It reports levels and the hardware dial state without storing or playing audio. The second argument can be dial to watch just the knob or mic to avoid repeatedly polling USB during the audio stream. The first argument is a duration from 1 to 120 seconds.

```sh
./check_live.sh 15 dial
./check_live.sh 10 mic
```

On 15 December 2026 the Pico reported changes in both directions at 2 dB per step. The first simultaneous 48-second run had two PortAudio overruns. With a larger host buffer and independent knob polling, all 9,000 ten-millisecond blocks in a 90-second run had signal with zero overruns. There were 1,103 full-scale samples out of 4,320,000. Check speaking distance before changing input gain. This tests signal levels only.
