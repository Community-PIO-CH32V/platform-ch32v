# CH32V: development platform for [PlatformIO](https://platformio.org)

[![Build Status](https://github.com/Community-PIO-CH32V/platform-ch32v/workflows/Examples/badge.svg)](https://github.com/Community-PIO-CH32V/platform-ch32v/actions) [![Documentation Status](https://readthedocs.org/projects/pio-ch32v/badge/?version=latest)](https://pio-ch32v.readthedocs.io/en/latest/?badge=latest)

WCH's RISC-V microcontrollers use their own QingKe 32-bit RISC-V cores. They range from the CH32V003 with 2 KB of RAM and 16 KB of flash for a few cents, through the CH32V20x/V30x with USB, CAN, Ethernet and an FPU, to the Bluetooth chips of the CH57x/CH58x/CH59x series and the dual-core CH32H41x. All have a hardware interrupt stack, which shortens interrupt latency. For the available chips, see WCH's [product selector](https://www.wch-ic.com/products/categories/47.html?pid=5).

This repository is a PlatformIO platform, just like [platform-ststm32](https://github.com/platformio/platform-ststm32/): it lets PlatformIO build, upload and debug firmware for these chips, in every IDE PlatformIO supports ([VS Code, CLion, ...](https://docs.platformio.org/en/latest/integration/ide/index.html)).

Note: [WCH](https://www.wch-ic.com) also makes the CH32**F** family with the same peripherals, based on ARM Cortex-M. It is not supported here.

![vscode debugging](docs/debugging_ch32v003.png)

* [Documentation](https://pio-ch32v.readthedocs.io/)
* [Examples](examples/) and more projects in [ch32-pio-projects](https://github.com/Community-PIO-CH32V/ch32-pio-projects)

# Usage

1. [Install PlatformIO](https://platformio.org)
2. Create a PlatformIO project and set the platform option in its [platformio.ini](https://docs.platformio.org/page/projectconf.html) file (see below).
3. On Linux, install the [udev rules](https://pio-ch32v.readthedocs.io/en/latest/getting-started/installation.html) for the WCH-Link(E) and the USB bootloader; on Windows, the USB bootloader needs the WinUSB driver.

The platform is not in the PlatformIO registry; it is installed from this repository.

## Stable version

```ini
[env:stable]
platform = https://github.com/Community-PIO-CH32V/platform-ch32v.git
board = genericCH32V203C8T6
framework = noneos-sdk
```

Or once for all projects, which then use `platform = ch32v`:

```
pio pkg install -g -p https://github.com/Community-PIO-CH32V/platform-ch32v.git
```

## Development version

The `develop` branch is the platform's default branch, so the URLs above already give the newest version. For reproducible builds, pin a commit:

```ini
[env:pinned]
platform = https://github.com/Community-PIO-CH32V/platform-ch32v.git#<commit>
```

## Updating

`pio pkg update -g -p ch32v`, or in VS Code PIO Home > *Platforms* > *Updates*. If an update leaves something broken, see [Updating](https://pio-ch32v.readthedocs.io/en/latest/getting-started/updating.html) for which folders to delete.

# Supported chips

✅ all chips of the series, 🟡 some chips (see below), ❌ not supported. Every chip and board, with its own list of frameworks: [Boards](https://pio-ch32v.readthedocs.io/en/latest/hardware/boards.html).

## CH32 microcontrollers

| Series | Chips | Core | ISA | NoneOS SDK | Arduino | ch32fun | FreeRTOS | LiteOS | RT-Thread | TencentOS | Zephyr |
|---|---|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| **CH32V003** | V003 | QingKe V2A | EC XW | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | 🟡 |
| **CH32V002/V004/V005/V006/V007** | V002, V004, V005, V006, V007 | QingKe V2C | EC Zmmul XW | ✅ | 🟡 | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **CH32M007** | M007 (V007 + motor driver) | QingKe V2C | EC Zmmul XW | ✅ | 🟡 | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **CH32V103** | V103 | QingKe V3A | IMAC | ✅ | 🟡 | ✅ | ✅ | ✅ | ✅ | ✅ | 🟡 |
| **CH32V203** | V203 | QingKe V4B | IMAC XW | ✅ | 🟡 | ✅ | ✅ | ✅ | ✅ | ✅ | 🟡 |
| **CH32V205** | V205, V203CC | QingKe V3B | IMC Zb XW | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **CH32V208** | V208 | QingKe V4C | IMAC XW | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| **CH32V303/V305/V307/V317** | V303, V305, V307, V317 | QingKe V4F | IMAC XW ¹ | ✅ | 🟡 | ✅ | ✅ | ✅ | ✅ | ✅ | 🟡 |
| **CH32V407/V467** | V407, V467 | QingKe V3V | IMAC XW | ✅ | 🟡 | ❌ | ✅ | ✅ | ✅ | ✅ | ❌ |
| **CH32X035** | X033, X035 | QingKe V4C | IMAC XW | ✅ | 🟡 | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| **CH32X305/X315** | X305, X315 | QingKe V3F | IMAC Zb XW ¹ | ✅ | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ | ❌ |
| **CH32L103** | L103, M103 | QingKe V4C | IMAC XW | ✅ | 🟡 | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| **CH32H41x** | H415, H416, H417 | QingKe V3F + V5F | IMAC Zb XW ¹ | ✅ | 🟡 | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ |

## CH5xx and CH6xx (Bluetooth, USB and peripheral controllers)

| Series | Chips | Core | ISA | NoneOS SDK | Arduino | ch32fun | FreeRTOS | LiteOS | RT-Thread | TencentOS | Zephyr |
|---|---|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| **CH56x** | CH565, CH569 | QingKe V3A | IMAC | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **CH57x** | CH571, CH573 | QingKe V3A | IMAC | ✅ | 🟡 | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **CH570/CH572** | CH570, CH572 | QingKe V3C | IMC Zb XW | ✅ | 🟡 | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **CH58x** | CH581, CH582, CH583 | QingKe V4A | IMAC | ✅ | 🟡 | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| **CH584/CH585** | CH584, CH585 | QingKe V3C | IMC Zb XW | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| **CH59x** | CH591, CH592 | QingKe V4C | IMAC | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| **CH641** | CH641 | QingKe V2A | EC Zmmul XW | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **CH643** | CH643 | QingKe V4C | IMAC XW | ✅ | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ | ❌ |

**ISA** is the instruction set the platform compiles for (`-march`, without `rv32`):

- **E**: 16 registers instead of 32, **I**: 32 registers, **M**: multiply/divide, **Zmmul**: multiply only, **A**: atomics, **C**: compressed instructions, **F**: single-precision floating point.
- **Zb**: the bit manipulation extensions Zba, Zbb, Zbc and Zbs.
- **XW**: WCH's extra compressed instructions, known to WCH's GCC only (the [xPack toolchain](https://pio-ch32v.readthedocs.io/en/latest/usage/toolchains.html) leaves them out).
- ¹ The QingKe V4F and V3F (and the CH32H41x's V5F) have a floating-point unit. The boards build without it by default (software floating point); `board_build.floating_point = softfp` or `hard` switches it on, see [Instruction set and floating point](https://pio-ch32v.readthedocs.io/en/latest/usage/building.html#instruction-set-and-floating-point).

🟡 **Arduino**: only the chips the Arduino cores have a variant for ([openwch](https://github.com/openwch/arduino_core_ch32), [ch32-community](https://github.com/ch32-community/arduino_core_ch32), [arduino-wch32v003](https://github.com/AlexanderMandera/arduino-wch32v003), the [UIAPduino HID core](https://github.com/tarosay/arduino_core_ch32), [Deqing Sun's fork](https://github.com/DeqingSun/arduino_core_ch32) for the CH570, CH572 and CH573 (CH582 and CH583 in [our fork](https://github.com/Community-PIO-CH32V/arduino_core_ch32/tree/pio/deqingsun-ch57x)) and the [CH32H41x core](https://github.com/Community-PIO-CH32V/ArduinoCore-CH32H4)); see [Arduino](https://pio-ch32v.readthedocs.io/en/latest/frameworks/arduino.html).

🟡 **Zephyr**: only the chips Zephyr has a board definition for (CH32V003F4P6, V103C8T6, V203C8T6, V303VCT6, V305FBP6, V307VCT6) and the boards built on them; see [Zephyr](https://pio-ch32v.readthedocs.io/en/latest/frameworks/zephyr.html).

**ch32fun** is [CNLohr's ch32fun](https://github.com/cnlohr/ch32fun) (formerly ch32v003fun). **FreeRTOS, (Harmony) LiteOS, RT-Thread and TencentOS** are WCH's ports from the current EVT packages. WCH has no FreeRTOS for the CH32V002/V004/V005/V006/V007 and CH32M007: there it is WCH's CH32X035 port, adapted to their RV32E core.

# Upload and debug tools

| Tool | `upload_protocol` | Upload | Debug | Probe |
|---|---|:-:|:-:|---|
| WCH's OpenOCD | `wch-link` (default) | ✅ | ✅ | WCH-Link(E) |
| [wlink](https://github.com/ch32-rs/wlink) | `wlink` | ✅ | ❌ | WCH-Link(E) |
| [minichlink](https://github.com/cnlohr/ch32fun/tree/master/minichlink) | `minichlink` | ✅ | ✅ | WCH-LinkE, UIAPduino bootloader |
| [wchisp](https://github.com/ch32-rs/wchisp) | `isp` | ✅ | ❌ | none: the chip's USB bootloader |

ST-Link, J-Link and CMSIS-DAP probes cannot talk to WCH's debug interface. See [Uploading](https://pio-ch32v.readthedocs.io/en/latest/usage/uploading.html) and [Debugging](https://pio-ch32v.readthedocs.io/en/latest/usage/debugging.html).

# Development boards

Besides a generic definition for every chip (e.g. `genericCH32V203C8T6`):

- WCH's evaluation boards: CH32V003F4P6-EVT-R0, CH32V203C8T6-EVT-R0, CH32V307 EVT (SCDZ), CH32X035C8T6/F8U6/G8U6-EVT-R0, CH32L103C8T6-EVT-R0, CH32H417QEU6 EVT
- third-party boards: UIAPduino Pro Micro CH32V003, Adafruit QT Py CH32V203, Adafruit Metro CH32V407/V467 (UF2 upload), BitTradeOne Suzuno32RV, USB PDMon (CH32X035)

The full list: [Development Boards](https://pio-ch32v.readthedocs.io/en/latest/hardware/development-boards.html).

# Configuration

The options are described in the [documentation](https://pio-ch32v.readthedocs.io/): [building](https://pio-ch32v.readthedocs.io/en/latest/usage/building.html), [clock](https://pio-ch32v.readthedocs.io/en/latest/usage/clock.html), [memory layout](https://pio-ch32v.readthedocs.io/en/latest/usage/memory.html), [option bytes](https://pio-ch32v.readthedocs.io/en/latest/usage/option-bytes.html), [uploading](https://pio-ch32v.readthedocs.io/en/latest/usage/uploading.html), [debugging](https://pio-ch32v.readthedocs.io/en/latest/usage/debugging.html) and [serial output](https://pio-ch32v.readthedocs.io/en/latest/usage/serial-output.html). The most common ones:

```ini
[env:my_board]
board_build.clock_source = hsi+pll     ; or hse+pll, hsi, hse
board_build.gcc_version = 12           ; WCH's GCC: 15 (default), 12 or 8
board_build.toolchain = xpack          ; WCH's GCC (default) or the open-source xPack GCC
board_build.floating_point = hard      ; soft (default), softfp or hard: chips with an FPU
upload_protocol = wlink                ; wch-link (default), wlink, minichlink or isp
```

## Compiler

WCH's GCC 15 from MounRiver Studio is the default on Windows, Linux x86_64 and Apple Silicon Macs. The open-source [xPack GCC](https://github.com/xpack-dev-tools/riscv-none-elf-gcc-xpack) is the default on Linux ARM64, and on Intel Macs where WCH's GCC 8 (the only WCH toolchain for them) falls short. How the two differ and which one is used where: [Toolchains](https://pio-ch32v.readthedocs.io/en/latest/usage/toolchains.html).

# Troubleshooting

WCH's OpenOCD needs a current firmware on the WCH-Link(E). With an old one, programming fails with errors like

```
Info : WCH-LinkE  mode:RV version 2.9
Error: error writing to flash at address 0x00000000 at offset 0x00000000
embedded:startup.tcl:1162: Error: ** Programming Failed **
```

Update the probe with the WCH-LinkUtility or MounRiver Studio, see [WCH-Link](https://pio-ch32v.readthedocs.io/en/latest/hardware/wch-link.html). More in [Troubleshooting](https://pio-ch32v.readthedocs.io/en/latest/help/troubleshooting.html).

# Media

![platform](docs/platform.png)

![ch32v307 evt board](docs/ch307_evt.jpg)
![ch32v003 evt board](docs/ch32v003_evt.jpg)
![ch32v203 evt board](docs/ch32v203_evt.jpg)
