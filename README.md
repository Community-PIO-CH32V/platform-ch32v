# CH32V: development platform for [PlatformIO](https://platformio.org)

[![Build Status](https://github.com/Community-PIO-CH32V/platform-ch32v/workflows/Examples/badge.svg)](https://github.com/Community-PIO-CH32V/platform-ch32v/actions) [![Documentation Status](https://readthedocs.org/projects/pio-ch32v/badge/?version=latest)](https://pio-ch32v.readthedocs.io/en/latest/?badge=latest)

The CH32V series offers industrial-grade, general-purpose microcontrollers based on a range of QingKe 32-bit RISC-V cores. All devices feature a DMA and a hardware stack area, which greatly improves interrupt latency. The family ranges from ultra-cheap, low-end CH32V003 with 2kB RAM / 16kB flash, up to high speed, ultra-connected CH32V307 with 64kB RAM / 256kB flash, hardware FPU, USB, CAN, Ethernet, etc.. For a list of available devices see the [CH32V product selector](http://www.wch-ic.com/products/categories/47.html?pid=5) page.

Note: [WCH](http://www.wch-ic.com) also offers the CH32**F** family with identical peripherals, which is based on ARM Cortex-M.

This repository is a PlatformIO platform. Just like [platform-ststm32](https://github.com/platformio/platform-ststm32/) etc., it enables the PlatformIO core to work with W.CH CH32V chips. This means in all the IDEs that PlatformIO supports ([VSCode, CLion, etc.](https://docs.platformio.org/en/latest/integration/ide/index.html)), developing and debugging firmwares for CH32V chips is easily possible.

Head over to https://github.com/Community-PIO-CH32V/ch32-pio-projects to see more example projects and detailed starting instructions.

# Documentation

Please visit https://pio-ch32v.readthedocs.io/ for the most recent documention.

**This page is a work in progress at the moment.**

# Important notices

The newest used version of OpenOCD **requires** the firmware of the WCH-Link(E) probe to be the latest (2.10 and 2.11 respectively). Otherwise you **will** be seeing flash programming errors like

```
Info : WCH-LinkE  mode:RV version 2.9 
..
** Programming Started **
Info : device id = 0xabc8abcd
Error: error writing to flash at address 0x00000000 at offset 0x00000000
embedded:startup.tcl:1162: Error: ** Programming Failed **
```

Please update the WCH-Link(E) firmware using
* https://www.wch.cn/downloads/WCH-LinkUtility_ZIP.html (Windows only, Target --> Query Chip Info)
* http://www.mounriver.com/download (MounRiver Studio, Windows and Linux Eclipse GUI)

If you use Mac, the usage of a Linux virtual machine may be required to run these tools.

# Media
![vscode debugging](docs/debugging_ch32v003.png)

![platform](docs/platform.png)


# Support
- chips
    - [x] CH32V003 (QingKe V2A)
    - [x] CH32V103 (QingKe V3A)
    - [x] CH32V203 (QingKe V4B)
    - [x] CH32V208 (QingKe V4C)
    - [x] CH32V303 (QingKe V4F)
    - [x] CH32V305 (QingKe V4F)
    - [x] CH32V307 (QingKe V4F)
    - [x] CH32V407 (QingKe V3V)
    - [x] CH32V467 (QingKe V3V)
    - [x] CH32X035 (QingKe V4C)
    - [x] CH32X315 (QingKe V3F)
    - [x] CH32X305 (QingKe V3F)
    - [x] CH32L103 (QingKe V4C)
    - [x] CH56x (QingKe V3A)
    - [x] CH57x (QingKe V3A)
    - [x] CH58x (QingKe V4A)
    - [x] CH59x (QingKe V4C)
- development boards
    - [x] CH32V003F4P6-EVT-R0 (official by W.CH)
    - [x] CH32V203C8T6-EVT-R0 (official by W.CH)
    - [x] CH32V307 EVT (by SCDZ, close to official W.CH board)
    - [x] CH32X035C8T6-EVT-R0, CH32X035G8U6-EVT-R0, CH32X035F8U6-EVT-R0 (official by W.CH)
    - [x] CH32L103C8T6-EVT-R0 (official by W.CH)
- frameworks
    - [x] None OS ("Simple Peripheral Library" / native SDK)
    - [ ] Arduino
      - [x] for CH32V003 ([thanks to arduino-wch32v003](https://github.com/AlexanderMandera/arduino-wch32v003))
      - [x] for the UIAPduino Pro Micro CH32V003 with WebHID / USB keyboard and mouse (`board_build.core = uiap_hid`, [thanks to tarosay's UIAPduino HID core](https://github.com/tarosay/arduino_core_ch32), see `examples/webhid-arduino-uiapduino`)
      - [x] for CH32V003, CH32V006, CH32V10x, CH32V20x, CH32V30x, CH32V407, CH32X035, CH32L103 ([thanks to openwch/arduino_core_ch32](https://github.com/openwch/arduino_core_ch32/))
      - [ ] for all else
    - [x] ch32fun (formerly ch32v003fun) by CNLohr
    - RTOSes: WCH's ports from the current EVT releases
      - [x] FreeRTOS: CH32V10x, CH32V20x, CH32V30x, CH32V4x7, CH32X035, CH32X3x5, CH32L103, CH643, CH32H41x (both cores), CH58x, CH585, CH59x
      - [x] (Huawei) Harmony LiteOS: CH32V10x, CH32V20x, CH32V30x, CH32V4x7, CH32X035, CH32X3x5, CH32L103, CH643, CH58x, CH585, CH59x
      - [x] RT-Thread: CH32V10x, CH32V20x, CH32V30x, CH32V4x7, CH32X035, CH32X3x5, CH32L103, CH643, CH32H41x (both cores), CH58x, CH585, CH59x
      - [x] TencentOS Lite-M: CH32V10x, CH32V20x, CH32V30x, CH32V4x7, CH32X035, CH32X3x5, CH32L103, CH643
- debuggers (also implicitly uploaders)
    - [x] WCH-Link(E)
    - [ ] ST-Link
    - [ ] J-Link
    - [ ] GDB-UART stub for debug-probe-less debugging?
- uploaders (no debugging)
  - [x] USB ISP bootloader (supported via [wchisp](https://github.com/ch32-rs/wchisp))
# Installation (see [docs](https://pio-ch32v.readthedocs.io/en/latest/installation.html))

1. [Install PlatformIO](https://platformio.org)
2. Install platform-ch32v via [PIO Core CLI](https://docs.platformio.org/en/latest/integration/ide/vscode.html#platformio-core-cli) --> `pio pkg install -g -p https://github.com/Community-PIO-CH32V/platform-ch32v.git`
3. Create PlatformIO project and configure a platform option in [platformio.ini](https://docs.platformio.org/page/projectconf.html) file:
4. For Linux, add PlatformIO per [documentation](https://docs.platformio.org/en/latest/core/installation/udev-rules.html#platformio-udev-rules). Then, add WCH udev rules by appending the following content to `etc/udev/rules.d/99-platformio-udev.rules`.

```
SUBSYSTEM=="usb|tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="8010", GROUP:="plugdev"
SUBSYSTEM=="usb|tty", ATTRS{idVendor}=="4348", ATTRS{idProduct}=="55e0", GROUP:="plugdev"
SUBSYSTEM=="usb|tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="8012", GROUP:="plugdev"
```

**Without these udev rules or the missing group membership of the user in the plugdev group, accessing the WCH-Link(E) via OpenOCD or wchisp will not work!!**

# Updating

In case you are not seeing the latest features (e.g., available frameworks), please make sure that your platform version is up to date by either:
1. [PIO Core CLI](https://docs.platformio.org/en/latest/integration/ide/vscode.html#platformio-core-cli) -> `pio pkg update -g -p "ch32v"`
2. or, simply delete these folders and build your project again
 `C:\Users\<user>\.platformio\platforms\ch32v*`
 `C:\Users\<user>\.platformio\packages\framework-*ch*`
 `C:\Users\<user>\.platformio\.cache`


## Development version

```ini
[env:development]
platform = https://github.com/Community-PIO-CH32V/platform-ch32v.git
board = ...
...
```

# Configuration

The configuration in regards to the builder scripts etc. are still in progress. See the above mentioned projects repository for now.

## Compiler version

The platform uses WCH's GCC 15.2.0 from MounRiver Studio 3.0.0 (tool prefix `riscv32-wch-elf-`) on Windows, Linux x86_64 and Apple Silicon Macs. WCH's GCC 12 and GCC 8 are still available; select one per environment if a project needs it:

```ini
[env:my_board]
board_build.gcc_version = 12  ; 8, 12 or 15
```

Intel Macs use GCC 8, the only WCH toolchain built for them, where it can build the project (see below). With GCC 15, C++ exceptions do not work: WCH built its `libstdc++` without unwind tables, so every `throw` ends in `std::terminate`.

### Open-source toolchain (xPack)

The [xPack GNU RISC-V Embedded GCC](https://github.com/xpack-dev-tools/riscv-none-elf-gcc-xpack) 15.2.0 (upstream GCC, tool prefix `riscv-none-elf-`) can be used instead of WCH's:

```ini
[env:my_board]
board_build.toolchain = xpack  ; wch (default) or xpack
```

It has builds for Windows x64, Linux x86_64 and ARM64, and Intel and Apple Silicon Macs. It is the default:

- on Linux ARM64, which has no WCH toolchain;
- on Intel Macs, where WCH's GCC 8 falls short:
  - chips with instruction set extensions that GCC 8 lacks: the CH32V002/V004/V005/V006/V007, CH32M007 and CH641 (`zmmul`, hardware multiplication), and the CH32H41x, CH32X305/X315, CH32V205 and CH570/572/584/585 (`zba`, `zbb`, `zbc`, `zbs`). GCC 8 would leave these extensions out, e.g. multiply in software;
  - the CH32V407/V467, whose SDK uses vector CSRs that GCC 8's assembler does not know;
  - the Arduino framework, whose cores' linker scripts and flags GCC 8's linker rejects.

  Everything else on Intel Macs (CH32V003, V1/V2/V3, L103, X035, CH56x/57x/58x/59x, ... with the NoneOS SDK, the RTOSes, ch32fun or Zephyr) keeps WCH's GCC 8, which has all their instructions including `xw`.

`board_build.toolchain = wch` or `xpack` always overrides the default, and on Intel Macs `board_build.gcc_version = 8` also selects WCH's GCC 8. It is installed as its own package, `toolchain-riscv-xpack` (xPack's archives, see [toolchain-riscv-xpack](https://github.com/Community-PIO-CH32V/toolchain-riscv-xpack)), next to WCH's `toolchain-riscv`, so projects using either can share one PlatformIO installation. Upstream GCC does not know WCH's extensions, so the platform adapts the build:

- `xw` (WCH's extra compressed instructions) is removed from `-march`, so the code is slightly larger.
- `__attribute__((interrupt("WCH-Interrupt-fast")))` becomes the standard `interrupt` attribute: the handler saves the registers it uses itself, even where the chip's hardware stacking (HPE) already did. This costs up to about 70 bytes and some cycles per handler (an Arduino sketch on a CH32V307 grows by 2 KB), but is correct; upstream GCC would otherwise drop the attribute and the handler would return with `ret` instead of `mret`.
- WCH's `mcpy` instruction (used by the SDK's `__MCPY()`) is emitted as an assembler macro with the same encoding.
- `printf` is newlib's (WCH's toolchain has a smaller one in `libprintf`), and `<stdint.h>` is included in every file, as WCH's `<stdio.h>` effectively does.

# Media Supported Development Boards

![ch32v307 evt board](docs/ch307_evt.jpg)
![ch32v003 evt board](docs/ch32v003_evt.jpg)
![ch32v203 evt board](docs/ch32v203_evt.jpg)
