# Third-party notices

The licences below apply to the indicated components. Keep these notices when redistributing the corresponding files or firmware.

| Component | Origin and terms |
| --- | --- |
| BOOTSEL routines in the Pico projects, including copies in build kits | Raspberry Pi (Trading) Ltd., 2020. The original [BSD 3-Clause notice](LICENSES/BSD-3-Clause.txt) applies. |
| Pico SDK linked into the firmware | [Raspberry Pi Pico SDK](https://github.com/raspberrypi/pico-sdk) under its [SDK licence](LICENSES/Pico-SDK.txt). The current build uses 2.2.0. |
| USB device stack | [TinyUSB](https://github.com/hathach/tinyusb) under [MIT](LICENSES/TinyUSB.txt). The USB speaker descriptor headers also carry the MIT notice of HiFiPhile, 2023. |
| Experimental UP 7000 LCD kernel module | [GPL-2.0-only](LICENSES/GPL-2.0-only.txt) as indicated by the original source header in [up7000_lcd.c](v0/work/up-display/panel/up7000_lcd.c). No Linux kernel binaries are bundled. |
| XIAO networking experiment | Follows Espressif Systems (Shanghai) CO LTD's [USB NCM example](https://github.com/espressif/esp-idf/tree/master/examples/peripherals/usb/device/tusb_ncm). Its example code is available under Unlicense or [CC0-1.0](LICENSES/CC0-1.0.txt). |
| Speaker geometry | The reference envelope was reconstructed for fit checks using [Waveshare dimensions](https://www.waveshare.com/8ohm-5w-speaker.htm) and [orthographic views](https://marathon-os.com/library/mini-speaker-5w-8ohm-100mmx45mm-681842e72bc75683ff3329f4). The project guides acknowledge [François Stander's model](https://www.printables.com/model/1274311-waveshare-8o-5w-speaker). The original third-party CAD files are excluded. |

The separate [4-inch display experiment](<v0/outputs/Mona 4GB pilot/Screen test/START HERE.md>) uses the Waveshare board support package. The vendor demo is an external build input. The bench test is supplied as source only. Review the vendor terms for linked components before distributing a binary.

The build uses external software including build123d, Blender, Bambu Studio and the Arm toolchain. Slicer presets, application metadata and generated printer instructions retain their applicable upstream terms. Mona's design licence covers the original design content of these project files. The Vosk speech model, proprietary fonts, board images, SDK source trees, vendor manuals and reference photos are excluded. Obtain them separately under their respective terms.

Names of manufacturers identify compatible parts. No endorsement is implied.
