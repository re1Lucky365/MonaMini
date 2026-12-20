# Mona • 4-inch bench test

For the [Waveshare RP2350-Touch-LCD-4](https://www.waveshare.com/wiki/RP2350-Touch-LCD-4) only. Check for the **4-inch, 480 × 480, touch** version, SKU 32700. The enclosure and Pi LCD overlay for the old 3.5-inch screen will need changes. Leave that working unit together.

## Build the test locally

This folder contains source only. Follow the [engineering record](#engineering-record) to set up the SDK and vendor files. Build the RAM target, verify its target addresses and use that local file in step 3. The recorded hash identifies the original test build.

## Try it on the bench

1. Disconnect the keypad Pico from the Mac so there is no ambiguity about which device is attached. Leave the green terminal block, battery, external power and any microSD disconnected from the new display. Use a USB-C **data** cable. With the board connected normally, check the factory demo first.
2. Unplug the display. Hold the display’s BOOT button while reconnecting it to the Mac. Release once connected. Confirm that the new boot drive is RP2350 and belongs to the screen. Stop if you cannot identify it.
3. Copy only **Mona-4in-32700-RAM.uf2** onto that drive. It should eject and run the test. All 119 payloads target SRAM. Disconnecting power ends the test. A conventional factory-demo UF2 can overwrite flash, so keep other UF2 files away from this drive.
4. Check for vertical red, green and blue bands with a continuous white edge. Touch should leave yellow dots. Verify all four edges and look for flicker or skipped lines.
5. In Terminal in this folder, run the first command below to list serial devices. Use the port that appears with this board in the second command. Replace the example path. The Mac has the uv Python runner. A Linux host can use Python 3 with pyserial and the correct /dev/ttyACM device.

        uv run --no-project --with pyserial python test_screen.py
        uv run --no-project --with pyserial python test_screen.py /dev/cu.usbmodemEXAMPLE

6. Look for the original pink flower, centred at its original aspect ratio. Tap each corner about a finger-width in from the edge, then the centre. The log should show all five zones. Each mark should appear under the finger. Unplug and reconnect normally to return to the existing flash boot.

## Boundaries

The test implements a USB serial display protocol. It does not mirror HDMI or run a Linux desktop. It does not load Mona's credentials or use the mic. Host frames are little-endian RGB565, sent one checked row at a time. For a production app update only changed rows or draw on the screen's processor. Approval of the test still requires a physical display, touch and power check.

The screen and keyboard are separate USB devices. Test both on the final Linux board and budget for their simultaneous USB power draw. Verify the angled plugs, strain relief and cable path in a fit print before rebuilding the monitor shell. Don't assume a second 5 V feed is needed.

## Engineering record

Built for waveshare_rp2350_touch_lcd_4 with Pico SDK 2.2.0, TinyUSB 86ad6e56c1700e85f1c5678607a762cfe3aa2f47 and picotool 2.2.0. The [SDK SRAM mode](https://github.com/raspberrypi/pico-sdk/blob/2.2.0/src/rp2_common/pico_standard_link/CMakeLists.txt) is selected in CMake. SRAM starts at 0x20000000. Compare with the [RP2350 datasheet](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf). The resulting UF2 SHA-256 is afc0ef682727bf115743da482ffb4a82f462ec04a76099fa61fa584075bcd4b1.

For a rebuild, point PICO_SDK_PATH at the SDK with its TinyUSB submodule, install picotool and configure src with -DWAVE_PATH pointing to the extracted RP2350-Touch-LCD-4 directory in the [vendor demo](https://files.waveshare.com/wiki/RP2350-Touch-LCD-4/RP2350-Touch-LCD-4.zip). The demo ZIP used here had SHA-256 59b6d9eaf8da90daddc9ee86e7e6b83d671b21cfba4de653b440c580814d84a5. Build using CMake and Arm GNU 15.2. Verify the target and all addresses on every rebuild.

Run python3 check_host.py without hardware. This checks the sender against a mock receiver. A separate local C harness also passed two image transfers, a bad row and a bad checksum. These tests do not exercise a USB cable, screen, timings or touch sensor. Review vendor BSP, firmware, artwork and other redistribution rights before shipping or publishing binaries.
