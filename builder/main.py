# Copyright 2014-present PlatformIO <contact@platformio.org>
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import sys
import os
import shlex
import struct
from typing import List

from platformio import util
from SCons.Script import (
    ARGUMENTS,
    COMMAND_LINE_TARGETS,
    AlwaysBuild,
    Builder,
    Default,
    DefaultEnvironment,
)

env = DefaultEnvironment()
platform = env.PioPlatform()
board_config = env.BoardConfig()
chip_name = str(board_config.get("build.mcu", "")).lower()

# board_build.floating_point: soft (no FPU instructions), softfp (FPU
# instructions, floats still passed in integer registers: links with
# soft-float libraries such as WCH's precompiled BLE and network libraries)
# or hard (FPU instructions, ilp32f: floats passed in FPU registers). The
# board's build.march/mabi are the soft-float pair; chips with an FPU list
# the hard-float pair in build.fpu (from gen_boarddefs.py), and a board can
# default to another mode with build.floating_point. This sets build.march
# and build.mabi before the toolchain is chosen and before any framework or
# Arduino core reads them. The RTOS packages save the FPU registers on a task
# switch whenever the compiler targets the FPU (__riscv_flen).
floating_point = str(board_config.get("build.floating_point", "soft")).strip().lower()
if floating_point not in ("soft", "softfp", "hard"):
    sys.stderr.write(
        "Error: board_build.floating_point = %s: use soft, softfp or hard.\n" % floating_point)
    env.Exit(1)
if floating_point != "soft":
    fpu = board_config.get("build.fpu", {})
    if not fpu:
        sys.stderr.write(
            "Error: board_build.floating_point = %s, but %s has no FPU.\n"
            % (floating_point, chip_name.upper()))
        env.Exit(1)
    if "zephyr" in env.get("PIOFRAMEWORK", []):
        sys.stderr.write(
            "Error: board_build.floating_point does not apply to Zephyr; set "
            "CONFIG_FPU=y in the project's prj.conf.\n")
        env.Exit(1)
    board_config.update("build.march", fpu["march"])
    if floating_point == "hard":
        board_config.update("build.mabi", fpu["mabi"])

# board_build.memory_split = 256+64: the chip's flash/RAM split, flash + RAM in
# KB. Sets upload.maximum_size and maximum_ram_size, which the linker scripts,
# the size check and the upload (_check_memory_split) use, before any framework
# reads them. The project's own board_upload.maximum_size wins, to also use the
# slower code flash behind the split.
memory_split = board_config.get("build.memory_split", "")
if memory_split:
    try:
        split_flash, split_ram = platform.requested_memory_split(
            memory_split, platform.memory_splits(board_config),
            env.GetProjectOption("board_upload.maximum_size", None),
            env.GetProjectOption("board_upload.maximum_ram_size", None),
            board_config.get("upload.code_flash_size", None),
            int(str(board_config.get("upload.offset_address", "0")), 0) & 0x00FFFFFF)
    except ValueError as exc:
        sys.stderr.write("Error: %s.\n" % exc)
        env.Exit(1)
    board_config.update("upload.maximum_size", split_flash)
    board_config.update("upload.maximum_ram_size", split_ram)

# The toolchain's executables are named after its GCC version. The package
# version encodes it in the second field: 1.80300.x is GCC 8.3, 1.120200.x
# GCC 12.2, 1.150200.x GCC 15.2.
toolchain = platform.selected_toolchain(
    util.get_systype(), board_config.get("build.toolchain", ""),
    board_config.get("build.march", ""), board_config.get("build.gcc_version", ""),
    board_config.get("build.mcu", ""), env.get("PIOFRAMEWORK", []))
toolchain_package = "toolchain-riscv-xpack" if toolchain == "xpack" else "toolchain-riscv"
gcc_major = int(platform.get_package_version(toolchain_package).split(".")[1]) // 10000
if toolchain == "xpack":
    # upstream GCC (xPack), see platform.py
    compiler_triple = "riscv-none-elf"
elif gcc_major >= 15:
    compiler_triple = "riscv32-wch-elf"
elif gcc_major >= 12:
    compiler_triple = "riscv-wch-elf"
else:
    compiler_triple = "riscv-none-embed"
env.Replace(
    GCC_MAJOR=gcc_major,
    WCH_TOOLCHAIN=toolchain == "wch",
    AR="%s-gcc-ar" % compiler_triple,
    AS="%s-as" % compiler_triple,
    CC="%s-gcc" % compiler_triple,
    GDB="%s-gdb" % compiler_triple,
    CXX="%s-g++" % compiler_triple,
    OBJDUMP="%s-objdump" % compiler_triple,
    OBJCOPY="%s-objcopy" % compiler_triple,
    # gcc-ranlib loads the LTO plugin; plain ranlib would rewrite the index
    # of an archive of LTO objects without their symbols
    RANLIB="%s-gcc-ranlib" % compiler_triple,
    SIZETOOL="%s-size" % compiler_triple,
    ARFLAGS=["rc"],
    SIZEPROGREGEXP=r"^(?:\.text|\.data|\.rodata|\.text.align|\.init|\.loadcodelalign|\.highcode|\.loadcode|\.vector)\s+(\d+).*",
    SIZEDATAREGEXP=r"^(?:\.data|\.bss|\.noinit|\.loadcode|\.highcode|\.stack)\s+(\d+).*",
    SIZECHECKCMD="$SIZETOOL -A -d $SOURCES",
    SIZEPRINTCMD="$SIZETOOL --format=berkeley $SOURCES",
    PROGSUFFIX=".elf",
)

if toolchain == "wch" and gcc_major < 12:
    # WCH's GCC 8 knows "xw" but no "_z..." extensions, such as the
    # CH32X3x5's and CH32H41x's Zba/Zbb/Zbc/Zbs (bit manipulation). These only
    # add instructions, so code without them runs on these chips too, just
    # without those instructions. Drop them, and write "xw" in the only form
    # GCC 8 accepts ("rv32imafcxw", not "rv32imafc_xw"). Without
    # board_build.gcc_version, a host whose default is GCC 8 uses xPack for
    # these chips (see platform.py), which keeps them.
    march = str(board_config.get("build.march", ""))
    base, *extensions = march.split("_")
    if extensions:
        xw = base.endswith("xw") or "xw" in extensions
        if base.endswith("xw"):
            base = base[:-2]
        unknown = [e for e in extensions if e and e != "xw" and not e.startswith("z")]
        if unknown:
            sys.stderr.write(
                "Error: WCH's GCC 8 does not know the -march extensions %s of %s; "
                "use board_build.gcc_version = 12 or 15.\n" % (", ".join(unknown), march))
            env.Exit(1)
        board_config.update("build.march", base + ("xw" if xw else ""))

# The boards list everything the chip can do in build.march. Take out the
# vector extensions ("zv...", the CH32V4x7's QingKe V3V core) where they do not
# work, unless platformio.ini sets board_build.march itself:
# - WCH's GCC 12 generates no vector code, its assembler does not know "zvbb",
#   and it has no libraries for these: it would link those of its default
#   -march, for a chip with an FPU. (GCC 8: all "z..." are removed above.)
# - With an RTOS, vector code in both tasks and interrupt handlers gives wrong
#   results: FreeRTOS's task switch saves the vector registers, but together
#   with the hardware stacking (below) it loses some (measured on a CH32V467).
#   RT-Thread, LiteOS and TencentOS have such code too, but it is switched off
#   in their packages.
# - Without a framework, the startup code is the project's, and it has to turn
#   the vector unit on (mstatus.VS). WCH's startup code does.
frameworks = env.get("PIOFRAMEWORK", [])
if (not env.GetProjectOption("board_build.march", "")
        and (gcc_major < 15 or not frameworks or set(frameworks) - {"arduino", "noneos-sdk"})):
    board_config.update("build.march", "_".join(
        e for e in str(board_config.get("build.march", "")).split("_") if not e.startswith("zv")))

has_vector = "_zve" in str(board_config.get("build.march", ""))
if has_vector:
    # The core freezes on some vector code. The assembler works around it in
    # all code of the build. See the file.
    fence_flag = "-Wa," + os.path.join(
        platform.get_dir(), "builder", "compat", "v3v_fence.s").replace("\\", "/")
    env.Append(ASFLAGS=[fence_flag], CCFLAGS=[fence_flag], LINKFLAGS=[fence_flag])
    if gcc_major >= 15:
        # Use groups of up to 4 vector registers. GCC's default is one, which
        # is only 64 bits on this core and gains little over scalar code.
        env.Append(CCFLAGS=["-mrvv-max-lmul=m4"])
    if frameworks:
        # An interrupt handler does not save the vector registers. The core
        # can do it in hardware, but that is off after a reset, so any vector
        # code in a handler would corrupt the interrupted code. See the file.
        env.Append(LINKFLAGS=["-Wl,--wrap=SystemInit"])
        env.BuildSources(
            os.path.join("$BUILD_DIR", "VectorStacking"),
            os.path.join(platform.get_dir(), "builder", "compat"),
            src_filter="+<vector_stacking.c>")

if toolchain == "xpack":
    # Upstream GCC has no WCH "xw" extension and needs the CSR and fence.i
    # instructions as extensions of their own (zicsr, zifencei). The board's
    # march is changed itself, because the Arduino cores read it from there.
    march = str(board_config.get("build.march", ""))
    base, *extensions = march.split("_")
    if base.endswith("xw"):
        base = base[:-2]
    extensions = [e for e in extensions if e and e != "xw"]
    extensions = ["zicsr", "zifencei"] + [e for e in extensions if e not in ("zicsr", "zifencei")]
    board_config.update("build.march", "_".join([base] + extensions))
    env.Append(
        # interrupt("WCH-Interrupt-fast") -> interrupt, see the header
        CCFLAGS=["-include", os.path.join(platform.get_dir(), "builder", "compat", "xpack_compat.h")],
        # WCH's GCC reports a missing declaration as a warning, upstream GCC
        # (since 14) as an error
        CFLAGS=["-Wno-error=implicit-function-declaration"],
        # -lprintf is WCH's small printf in WCH's toolchain; an empty library
        # here, so newlib's printf is used
        LIBPATH=[os.path.join("$BUILD_DIR", "xpack-lib")],
    )
    # written here rather than kept in git, where a checkout with
    # core.autocrlf would turn the archive header into "!<arch>\r\n"
    lib_dir = env.subst(os.path.join("$BUILD_DIR", "xpack-lib"))
    os.makedirs(lib_dir, exist_ok=True)
    with open(os.path.join(lib_dir, "libprintf.a"), "wb") as f:
        f.write(b"!<arch>\n")

# Allow user to override via pre:script
if env.get("PROGNAME", "program") == "program":
    env.Replace(PROGNAME="firmware")

env.Append(
    BUILDERS=dict(
        ElfToHex=Builder(
            action=env.VerboseAction(
                " ".join(["$OBJCOPY", "-O", "ihex", "$SOURCES", "$TARGET"]),
                "Building $TARGET",
            ),
            suffix=".hex",
        ),
        ElfToBin=Builder(
            action=env.VerboseAction(
                " ".join(["$OBJCOPY", "-O", "binary", "$SOURCES", "$TARGET"]),
                "Building $TARGET",
            ),
            suffix=".bin",
        )
    )
)

if not env.get("PIOFRAMEWORK"):
    env.SConscript("frameworks/_bare.py", exports="env")

#
# Target: Build executable and linkable firmware
#

frameworks = env.get("PIOFRAMEWORK", [])
if "zephyr" in frameworks:
    env.SConscript(
        os.path.join(platform.get_package_dir(
            "framework-zephyr"), "scripts", "platformio", "platformio-build-pre.py"),
        exports={"env": env}
    )
    # correct display of RAM and Flash statistics
    env.Replace(
        SIZEPROGREGEXP=r"^(?:text|rom_start|reset|exceptions|initlevel|device_area|sw_isr_table|_static_thread_data_area|datas|rodata|device_states|\.last_section|k_\S+)\s+(\d+).*",
        SIZEDATAREGEXP=r"^(?:datas|bss|noinit|stack|device_states|k_\S+)\s+(\d+).*",
    )

#
# UF2: boards with a UF2 bootloader (build.uf2_family) also get the firmware as
# a .uf2, placed at upload.offset_address (behind the bootloader). It is built
# from the .bin, as the cores' uf2conv.py does in the Arduino IDE.
#
UF2_FAMILY = str(board_config.get("build.uf2_family", ""))
UF2_PAYLOAD = 256  # bytes per block; TinyUF2 takes only 256-byte aligned payloads


def _flash_load_start(elf_path):
    """Lowest flash address of the ELF's load segments (0 and 0x08000000 are
    the same flash), or None if unknown."""
    try:
        with open(elf_path, "rb") as f:
            data = f.read()
    except OSError:
        return None
    if data[:5] != b"\x7fELF\x01":
        return None
    phoff, = struct.unpack_from("<I", data, 28)
    phentsize, phnum = struct.unpack_from("<HH", data, 42)
    starts = []
    for i in range(phnum):
        p_type, _, _, paddr, filesz = struct.unpack_from("<IIIII", data, phoff + i * phentsize)
        if p_type == 1 and filesz and paddr < 0x20000000:
            starts.append(paddr & 0x00FFFFFF)
    return min(starts) if starts else None


def _bin_to_uf2(target, source, env):
    base = int(str(board_config.get("upload.offset_address", "0")), 0)
    elf_start = _flash_load_start(env.subst(str(source[1])))
    if elf_start is not None and elf_start != base:
        sys.stderr.write(
            "Error: the firmware is linked at 0x%X, but the UF2 bootloader takes "
            "it at 0x%X (upload.offset_address). Only the Arduino framework links "
            "behind the bootloader on this board.\n" % (elf_start, base))
        return 1
    with open(str(source[0]), "rb") as f:
        data = f.read()
    family = int(UF2_FAMILY, 0)
    num_blocks = (len(data) + UF2_PAYLOAD - 1) // UF2_PAYLOAD
    out = bytearray()
    for i in range(num_blocks):
        chunk = data[i * UF2_PAYLOAD:(i + 1) * UF2_PAYLOAD].ljust(UF2_PAYLOAD, b"\x00")
        # magic start 0/1, flags (familyID present), address, payload size,
        # block number, block count, family; data padded to 476; magic end
        out += struct.pack("<IIIIIIII", 0x0A324655, 0x9E5D5157, 0x00002000,
                           base + i * UF2_PAYLOAD, UF2_PAYLOAD, i, num_blocks, family)
        out += chunk.ljust(476, b"\x00")
        out += struct.pack("<I", 0x0AB16F30)
    with open(str(target[0]), "wb") as f:
        f.write(out)
    return 0


target_elf = None
if "nobuild" in COMMAND_LINE_TARGETS:
    target_elf = os.path.join("$BUILD_DIR", "${PROGNAME}.elf")
    target_bin = os.path.join("$BUILD_DIR", "${PROGNAME}.bin")
else:
    target_elf = env.BuildProgram()
    if has_vector:
        # The toolchain's libraries are compiled already, without the
        # workaround above: clock() in the vector version of libc.a freezes
        # the core. Link the versions without vector code, the ABI is the same.
        env.Replace(LINKFLAGS=[
            "_".join(e for e in flag.split("_") if not e.startswith("zv"))
            if isinstance(flag, str) and flag.startswith("-march=") else flag
            for flag in env.get("LINKFLAGS", [])])
    # Build disassembly listing (additionally intermixed with code)
    for opt, name in [("", ""), ("-S", ".debug")]:
        env.AddPostAction(
            "$BUILD_DIR/${PROGNAME}.elf",
            env.VerboseAction(" ".join([
                    "$OBJDUMP",
                    opt,
                    # disassemble WCH's compressed instructions correctly
                    "-M xw" if toolchain == "wch" else "",
                    "-d",
                    '"%s"' % "$BUILD_DIR/${PROGNAME}.elf",
                    ">",
                    '"%s"' % ("$BUILD_DIR/${PROGNAME}" + name + ".lst")
            ]), "Building $BUILD_DIR/${PROGNAME}" + name + ".lst")
        )
    target_bin = env.ElfToBin(os.path.join("$BUILD_DIR", "${PROGNAME}"), target_elf)
    if "zephyr" in frameworks and "mcuboot-image" in COMMAND_LINE_TARGETS:
        target_bin = env.MCUbootImage(
            os.path.join("$BUILD_DIR", "${PROGNAME}.mcuboot.bin"), target_bin)
    env.Depends(target_bin, "checkprogsize")

target_firmware = [target_bin]
target_uf2 = None
if UF2_FAMILY:
    target_uf2 = os.path.join("$BUILD_DIR", "${PROGNAME}.uf2")
    if "nobuild" not in COMMAND_LINE_TARGETS:
        target_uf2 = env.Command(
            target_uf2, [target_bin, target_elf],
            env.VerboseAction(_bin_to_uf2, "Building $TARGET"))
    target_firmware.append(target_uf2)

# flat: a nested list given as an alias' action would run as a command line
target_firmware = env.Flatten(target_firmware)
AlwaysBuild(env.Alias("nobuild", target_firmware))
target_buildprog = env.Alias("buildprog", target_firmware)


#
# Target: Print binary size
#

target_size = env.AddPlatformTarget(
    "size",
    target_elf,
    env.VerboseAction("$SIZEPRINTCMD", "Calculating size $SOURCE"),
    "Program Size",
    "Calculate program size",
)

#
# Target: Upload by default .bin file
#

upload_protocol = env.subst("$UPLOAD_PROTOCOL")
debug_tools = board_config.get("debug.tools", {})
upload_actions = []
upload_target = target_elf

def _minichlink_board_flags():
    """board_upload.minichlink_flags as a list; from platformio.ini it may
    also be given as one string ("-c 0x1209b803 -W 60")"""
    flags = board_config.get("upload.minichlink_flags", [])
    if isinstance(flags, str):
        return shlex.split(flags)
    return [str(f) for f in flags]


def _probe_tool_flags(tool):
    """Command line flags for the probe tools the platform runs itself (the
    flash/RAM split check, the option bytes): the board's minichlink_flags
    and, when the tool is also the upload tool, the project's upload_flags
    (e.g. "-c ardulink" for minichlink, "--device <serial>" for wlink). With
    upload_protocol = wch-link the upload_flags are OpenOCD's and do not
    apply to wlink."""
    flags = _minichlink_board_flags() if tool == "minichlink" else []
    if (tool, upload_protocol) in (("wlink", "wlink"), ("minichlink", "minichlink"),
                                   ("wchisp", "isp")) and env.get("UPLOAD_FLAGS"):
        flags += [str(a) for a in env.subst_list("$UPLOAD_FLAGS")[0]]
    return flags


if upload_protocol in debug_tools and upload_protocol != "minichlink":
    openocd_args = [
        "-c",
        "debug_level %d" % (2 if int(ARGUMENTS.get("PIOVERBOSE", 0)) else 1),
    ]
    openocd_args.extend(
        debug_tools.get(upload_protocol).get("server").get("arguments", [])
    )
    # On some chips, Zephyr links the flash at its alias 0x08000000. WCH's
    # OpenOCD programs the flash at 0 and takes a write to the alias for a
    # plain memory write (nothing is programmed, verify fails), unless it is
    # told the address.
    zephyr_flash_address = board_config.get("build.zephyr.flash_address", "0x00000000")
    if "zephyr" in frameworks and int(zephyr_flash_address, 16) != 0:
        openocd_args.extend(["-c", "wlink_set_address %s" % zephyr_flash_address])
    # CH32H41x: between two separate sections of an ELF, WCH's OpenOCD lets
    # the half-written firmware run for 500 ms, and the next section fails once
    # it has reprogrammed the clocks or gone to sleep ("Read-Protect Status
    # Currently Enabled", see gen_boarddefs.py). The .bin is one section.
    # It starts at the lowest load address (0x10000 for a V5F image).
    upload_bin = board_config.get("build.mcu", "").lower().startswith("ch32h41")
    if upload_bin:
        upload_target = target_bin
    env.Replace(OPENOCD_PROGRAM_ADDRESS="")
    openocd_args.extend(["-c", "init"])
    # WCH's OpenOCD sizes the flash bank from the chip's ESIG (160 KB on the
    # CH32V208) or a built-in table (900 KB on the CH32H41x, which has 960 KB)
    # and skips everything above ("no flash bank found for address ...");
    # then only the verify fails. "wch_riscv unfreeze" (MounRiver's "non-zero
    # wait area" option) makes the bank 2000 KB; it must come after init.
    if board_config.get("debug.openocd_unfreeze", False):
        openocd_args.extend(["-c", "wch_riscv unfreeze"])
    openocd_args.extend(
        [
            "-c", "halt",
            "-c", "program {$SOURCE} $OPENOCD_PROGRAM_ADDRESS verify reset",
            "-c", "shutdown"
        ]
    )
    env.Replace(
        UPLOADER="openocd",
        UPLOADERFLAGS=openocd_args,
        UPLOADCMD="$UPLOADER $UPLOADERFLAGS",
    )
    upload_actions = [env.VerboseAction("$UPLOADCMD", "Uploading $SOURCE")]

    def _set_program_address(target, source, env):
        # defined further down, with the flash/RAM split check
        env.Replace(OPENOCD_PROGRAM_ADDRESS="0x%08X" % _flash_image_start(
            env.subst(os.path.join("$BUILD_DIR", "${PROGNAME}.elf"))))
        return None

    if upload_bin:
        upload_actions.insert(0, env.VerboseAction(_set_program_address, "Reading the start address of $SOURCE"))

# WCHISP
elif upload_protocol == "isp":
    env.Replace(
        UPLOADER="wchisp",
        UPLOADERFLAGS="",
        UPLOADCMD="$UPLOADER $UPLOADERFLAGS flash $SOURCE",
    )
    upload_actions = [env.VerboseAction("$UPLOADCMD", "Uploading $SOURCE")]
elif upload_protocol == "minichlink":
    # target address can be a hex value of a symbolic name like "flash", "bootloader", "eeprom", "ram", "options"
    flash_start = board_config.get("upload.offset_address", "flash")
    env.Replace(
        UPLOADER="minichlink",
        # The board's minichlink_flags go before -w: e.g. "-c 0x1209b803"
        # reaches the USB HID bootloader of the UIAPduino Pro Micro CH32V003.
        # Also used by the other minichlink targets (erase, SDI printf, ...).
        # PlatformIO itself puts the project's upload_flags in front of
        # UPLOADERFLAGS, so they must not be added here as well.
        UPLOADERFLAGS=_minichlink_board_flags(),
        UPLOADERPOSTFLAGS="%s -b" % str(flash_start), # address, (re)boot from halt
        UPLOADCMD="$UPLOADER $UPLOADERFLAGS -w $SOURCE $UPLOADERPOSTFLAGS",
    )
    upload_target = target_bin
    upload_actions = [env.VerboseAction("$UPLOADCMD", "Uploading $SOURCE")]
elif upload_protocol == "wlink":
    env.Replace(
        UPLOADER="wlink",
        UPLOADERFLAGS="",
        UPLOADCMD="$UPLOADER $UPLOADERFLAGS flash $SOURCE",
    )
    upload_actions = [env.VerboseAction("$UPLOADCMD", "Uploading $SOURCE")]
# Over the air, via the sketch's own ArduinoOTA. Cores that support it ship
# tools/espota.py and build a *_ota.bin next to the firmware; on the CH32H41x
# the two differ, because the full binary carries a boot stub that an OTA image
# must not.
#
#     upload_protocol = espota
#     upload_port = 192.168.1.50      ; or ch32h4-a1b2c3.local
#     upload_flags = --auth=secret    ; if the sketch sets a password
#
# THE SKETCH ON THE BOARD IS PART OF THE UPLOAD PATH: it has to be running and
# calling ArduinoOTA.handle(). One that hangs or faults takes the network port
# with it, and the next upload goes over the probe.
elif upload_protocol == "espota":
    framework_dir = ""
    for pkg in ("framework-arduinoch32h4",):
        try:
            framework_dir = platform.get_package_dir(pkg) or ""
        except Exception:
            framework_dir = ""
        if framework_dir and os.path.isfile(
                os.path.join(framework_dir, "tools", "espota.py")):
            break
        framework_dir = ""
    if not framework_dir:
        sys.stderr.write(
            "Error: upload_protocol = espota needs a core that ships "
            "tools/espota.py, and this one does not.\n")
        env.Exit(1)

    if not env.subst("$UPLOAD_PORT"):
        sys.stderr.write(
            "Error: upload_protocol = espota needs upload_port set to the "
            "board's address or its <name>.local name.\n")
        env.Exit(1)

    # The OTA image, not the full binary -- but the .bin stays the SCons
    # target, because the OTA image is written as a side effect of building it
    # and SCons has no rule that would produce it on its own.
    #
    # Resolved when the upload runs rather than now, so that a core which needs
    # no split (its whole image is the sketch) falls back to the full binary.
    def _ota_upload(source, target, env):
        ota = env.subst(os.path.join("$BUILD_DIR", "${PROGNAME}_ota.bin"))
        if not os.path.isfile(ota):
            ota = env.subst(os.path.join("$BUILD_DIR", "${PROGNAME}.bin"))
        return env.Execute(env.VerboseAction(
            '$UPLOADER $UPLOADERFLAGS -f "%s"' % ota, "Uploading %s" % ota))

    env.Replace(
        UPLOADER='"$PYTHONEXE" "%s"' % os.path.join(
            framework_dir, "tools", "espota.py"),
        # upload_flags are put in front by PlatformIO itself
        UPLOADERFLAGS=["-i", "$UPLOAD_PORT"],
    )
    upload_target = target_bin
    upload_actions = [_ota_upload]
# UF2 bootloader (TinyUF2 on the Adafruit Metro CH32V4x7): copy the .uf2 to
# the bootloader's drive. Double-tap RESET for the drive, or let the upload
# reset the board through the sketch's USB serial port at 1200 baud
# (upload.use_1200bps_touch). upload_port may name the drive (E:, /media/..)
# or the serial port to reset through.
elif upload_protocol == "uf2":
    import time
    from shutil import copyfile
    from fnmatch import fnmatch
    from platformio.device.list.util import list_logical_devices, list_serial_ports
    from platformio.device.finder import is_pattern_port

    UF2_DISK_TIMEOUT_S = 15  # the OS takes a few seconds to mount the drive

    if not UF2_FAMILY:
        sys.stderr.write("Error: upload_protocol = uf2, but the board has no UF2 bootloader "
                         "(build.uf2_family).\n")
        env.Exit(1)

    def _uf2_board_id(path):
        try:
            with open(os.path.join(path, "INFO_UF2.TXT"), encoding="utf-8", errors="replace") as f:
                for line in f:
                    if line.lower().startswith("board-id:"):
                        return line.split(":", 1)[1].strip()
        except OSError:
            return None
        return ""

    def _find_uf2_disk(pattern):
        # only the drive of this board's bootloader, not that of another UF2
        # board that happens to be plugged in
        wanted = str(board_config.get("upload.uf2_board_id", ""))
        for item in list_logical_devices():
            path = item["path"]
            if path.startswith("/net") or (pattern and not fnmatch(path, pattern)):
                continue
            board_id = _uf2_board_id(path)
            if board_id is not None and (not wanted or board_id == wanted):
                return path
        return None

    def _given_port():
        port = env.subst("$UPLOAD_PORT")
        return "" if not port or is_pattern_port(port) else port

    def _is_disk(port):
        return os.path.isdir(port if not (len(port) == 2 and port[1] == ":") else port + os.sep)

    def _uf2_reset(target, source, env):
        port = _given_port()
        if port and _is_disk(port):
            return
        if not port and _find_uf2_disk(env.subst("$UPLOAD_PORT")):
            print("The bootloader's drive is already there, no reset")
            return
        if not board_config.get("upload.use_1200bps_touch", False):
            return
        if not port:
            # the sketch's USB serial port, by the IDs the core gives it
            arduino = board_config.get("build.arduino", {}).get(board_config.get("build.core", ""), {})
            vid, pid = str(arduino.get("usb_vid", "")), str(arduino.get("usb_pid", ""))
            if vid and pid:
                ids = "%04X:%04X" % (int(vid, 0), int(pid, 0))
                ports = [p["port"] for p in list_serial_ports() if ids in p.get("hwid", "").upper()]
                port = ports[0] if ports else ""
        if not port:
            print("No serial port of the board found to reset it; double-tap RESET "
                  "if its drive does not show up")
            return
        print("Resetting the board into the bootloader through %s (1200 baud)" % port)
        env.TouchSerialPort(port, 1200)

    def _uf2_copy(target, source, env):
        port = _given_port()
        disk = port if port and _is_disk(port) else None
        pattern = env.subst("$UPLOAD_PORT") if not disk else ""
        if pattern and not is_pattern_port(pattern):
            pattern = ""  # a serial port, already used for the reset
        deadline = time.time() + UF2_DISK_TIMEOUT_S
        if disk is None:
            disk = _find_uf2_disk(pattern)
            if disk is None:
                print("Waiting up to %d s for the bootloader's drive..." % UF2_DISK_TIMEOUT_S)
            while disk is None and time.time() < deadline:
                time.sleep(0.5)
                disk = _find_uf2_disk(pattern)
        if disk is None:
            sys.stderr.write(
                "Error: no UF2 drive of this board (Board-ID %s) found. Double-tap the "
                "board's RESET button and upload again, or set upload_port to the drive.\n"
                % (board_config.get("upload.uf2_board_id", "any")))
            env.Exit(1)
        src = str(source[0])
        print("Copying %s to %s" % (os.path.basename(src), disk))
        copyfile(src, os.path.join(disk if not disk.endswith(":") else disk + os.sep,
                                   os.path.basename(src)))
        print("Done; the bootloader starts the firmware when it has written it.")

    upload_target = target_uf2
    upload_actions = [
        env.VerboseAction(_uf2_reset, "Looking for the bootloader..."),
        env.VerboseAction(_uf2_copy, "Uploading $SOURCE"),
    ]
# custom upload tool
elif upload_protocol == "custom":
    upload_actions = [env.VerboseAction("$UPLOADCMD", "Uploading $SOURCE")]

else:
    sys.stderr.write("Warning! Unknown upload protocol %s\n" % upload_protocol)

env.AddPlatformTarget("upload", upload_target, upload_actions, "Upload")

#
# Flash/RAM split: on chips whose code flash and SRAM share one memory block
# (CH32V303RC/VC, V307, V317, V203RB, V208, V407, V467), the option bytes decide how much
# of it is flash and how much RAM. A firmware linked for another split does
# not start (e.g. its stack is in RAM the chip does not have), so the upload
# sets the split that matches board_upload.maximum_ram_size (or
# board_build.memory_split, which sets it, see above). The flash of a
# split is its zero-wait part; the code flash goes on behind it (slower), so
# board_upload.maximum_size may be anything up to upload.code_flash_size.
# board_upload.set_memory_split = no leaves the chip's split alone.
#
def _flash_image_size(elf_path):
    """Bytes of flash the firmware occupies: the end of its last load segment
    below the RAM (0x20000000), from the ELF32 program headers; 0 if unknown."""
    try:
        with open(elf_path, "rb") as f:
            data = f.read()
    except OSError:
        return 0
    if data[:5] != b"\x7fELF\x01":
        return 0
    phoff, = struct.unpack_from("<I", data, 28)
    phentsize, phnum = struct.unpack_from("<HH", data, 42)
    end = 0
    for i in range(phnum):
        p_type, _, _, paddr, filesz = struct.unpack_from("<IIIII", data, phoff + i * phentsize)
        if p_type == 1 and filesz and paddr < 0x20000000:  # PT_LOAD in flash
            end = max(end, (paddr & 0x00FFFFFF) + filesz)  # 0x0 and 0x08000000 alias
    return end


def _flash_image_start(elf_path):
    """Lowest flash address the firmware occupies, where objcopy -O binary
    starts the .bin: the first load segment below the RAM; 0 if unknown."""
    try:
        with open(elf_path, "rb") as f:
            data = f.read()
    except OSError:
        return 0
    if data[:5] != b"\x7fELF\x01":
        return 0
    phoff, = struct.unpack_from("<I", data, 28)
    phentsize, phnum = struct.unpack_from("<HH", data, 42)
    starts = []
    for i in range(phnum):
        p_type, _, _, paddr, filesz = struct.unpack_from("<IIIII", data, phoff + i * phentsize)
        if p_type == 1 and filesz and paddr < 0x20000000:  # PT_LOAD in flash
            starts.append(paddr & 0x00FFFFFF)  # 0x0 and 0x08000000 alias
    return min(starts) if starts else 0


def _check_memory_split(target, source, env):
    splits = platform.memory_splits(board_config)
    if not splits or str(board_config.get("upload.set_memory_split", "yes")).lower() in (
            "no", "false", "0", "off"):
        return
    flash_size = int(board_config.get("upload.maximum_size"))
    ram_size = int(board_config.get("upload.maximum_ram_size"))
    code_flash_size = board_config.get("upload.code_flash_size", None)
    mode = platform.memory_split_mode(splits, flash_size, ram_size, code_flash_size)
    # each split once (the CH32V20x's modes 2 and 3 are the same), in mode order
    choices = ", ".join(dict.fromkeys("%d + %d" % tuple(s) for s in splits if s))
    if mode is None:
        message = ("board_upload.maximum_size = %d and maximum_ram_size = %d are not one of "
                   "the chip's flash/RAM splits (zero-wait flash + RAM in bytes: %s%s)" % (
                       flash_size, ram_size, choices,
                       "; the flash may be up to the %d bytes of code flash" % int(code_flash_size)
                       if code_flash_size else ""))
        if board_config.get("build.ldscript", ""):
            sys.stderr.write("Warning: %s. Not changing the chip's split.\n" % message)
            return
        sys.stderr.write("Error: %s.\n" % message)
        env.Exit(1)
    if upload_protocol in ("wch-link", "wlink"):
        tool, package = "wlink", "tool-wlink"
    elif upload_protocol == "isp":
        tool, package = "wchisp", "tool-wchisp"
    elif upload_protocol == "minichlink":
        tool, package = "minichlink", "tool-minichlink"
    else:
        print("Note: the chip's flash/RAM split is not checked with upload_protocol = %s; "
              "the firmware needs %d KB flash + %d KB RAM." % (
                  upload_protocol, flash_size // 1024, ram_size // 1024))
        return
    split_tool = platform.memory_split_tool(
        tool, platform.get_package_dir(package) or "",
        _probe_tool_flags(tool))
    try:
        message = platform.set_memory_split(split_tool, mode, splits)
    except Exception as exc:  # e.g. an older WCH-Link firmware or no chip
        sys.stderr.write("Warning: could not check the chip's flash/RAM split: %s\n" % exc)
        return
    if message:
        print(message)
    zero_wait = int(splits[mode][0])
    firmware_size = _flash_image_size(env.subst(os.path.join("$BUILD_DIR", "${PROGNAME}.elf")))
    if firmware_size > zero_wait:
        print("Note: the firmware (%d bytes) is larger than the %d KB of zero-wait flash; "
              "the code behind it runs slower." % (firmware_size, zero_wait // 1024))

env.AddPreAction("upload", env.VerboseAction(_check_memory_split, "Checking the flash/RAM split"))

#
# Target: Set Option Bytes (pio run -t optionbytes, alias "fuses" as in
# atmelavr). Writes the USER settings and DATA0/DATA1 from
# board_optionbytes.* in platformio.ini, e.g.
#   board_optionbytes.rst_mode = gpio
# Only the bits of the given settings change; without settings it shows the
# current option bytes. Unlike the flash/RAM split, uploads never set them.
#


_ISP_HINT = ("Is the chip in its bootloader? Hold BOOT (the download pin) while connecting "
             "USB; the bootloader leaves after about 10 s without a command.")


def _ch5xx_config(series, settings):
    """optionbytes on the CH5xx: USER_CFG through the bootloader with wchisp,
    whatever the upload_protocol (no debug probe can write it)"""
    try:
        mask, bits = platform.requested_ch5xx_config(series, settings)
    except ValueError as exc:
        sys.stderr.write("Error: %s.\n" % exc)
        env.Exit(1)
    read, write = platform.ch5xx_config_tool(
        platform.get_package_dir("tool-wchisp") or "", _probe_tool_flags("wchisp"))
    try:
        raw = read()
    except Exception as exc:
        sys.stderr.write("Error: could not read the configuration: %s\n%s\n" % (exc, _ISP_HINT))
        env.Exit(1)
    user_cfg = struct.unpack_from("<I", raw, 8)[0]
    new_cfg = (user_cfg & ~mask) | bits
    old_desc = platform.describe_ch5xx_config(series, user_cfg)
    new_desc = platform.describe_ch5xx_config(series, new_cfg)
    width = max(len(s) for s in old_desc + ["USER_CFG = 0x00000000"])
    print("Configuration%s:" % ("" if settings else " (no board_optionbytes.* settings)"))
    rows = [("USER_CFG = 0x%08X" % user_cfg, "USER_CFG = 0x%08X" % new_cfg)]
    rows += list(zip(old_desc, new_desc))
    for old, new in rows:
        print(("  %-*s%s" % (width + 2, old, "" if old == new else "-> " + new)).rstrip())
    warning = platform.check_ch5xx_config(series, new_cfg)
    if warning:
        sys.stderr.write("Warning: %s.\n" % warning)
    if new_cfg == user_cfg:
        print("Nothing to change." if settings else
              "Set them with board_optionbytes.<name> in platformio.ini.")
        return
    new_raw = bytearray(raw)
    struct.pack_into("<I", new_raw, 8, new_cfg)
    try:
        write(bytes(new_raw))
    except Exception as exc:
        sys.stderr.write("Error: could not write the configuration: %s\n%s\n" % (exc, _ISP_HINT))
        env.Exit(1)
    print("Written; the chip was reset to load it.")


def _option_bytes(target, source, env):
    series = board_config.get("build.series", "")
    settings = dict(board_config.get("optionbytes", {}) or {})
    if platform.ch5xx_config_fields(series) is not None:
        return _ch5xx_config(series, settings)
    if platform.option_byte_fields(series) is None:
        sys.stderr.write("Error: setting the option bytes is not supported for the %s series.\n"
                         % series)
        env.Exit(1)
    try:
        mask, bits, data0, data1 = platform.requested_option_bytes(series, settings)
    except ValueError as exc:
        sys.stderr.write("Error: %s.\n" % exc)
        env.Exit(1)
    if upload_protocol in ("wch-link", "wlink"):
        tool, package = "wlink", "tool-wlink"
    elif upload_protocol == "minichlink":
        tool, package = "minichlink", "tool-minichlink"
    else:
        sys.stderr.write("Error: setting the option bytes needs a debug probe "
                         "(upload_protocol = wlink, wch-link or minichlink), not %s.\n"
                         % upload_protocol)
        env.Exit(1)
    read, write = platform.option_bytes_tool(
        tool, platform.get_package_dir(package) or "",
        _probe_tool_flags(tool))
    try:
        rdpr, user, old_data0, old_data1 = read()
    except Exception as exc:
        sys.stderr.write("Error: could not read the option bytes: %s\n" % exc)
        env.Exit(1)
    new_user = (user & ~mask) | bits
    new_data0 = old_data0 if data0 is None else data0
    new_data1 = old_data1 if data1 is None else data1
    old_desc = platform.describe_user_byte(series, user)
    new_desc = platform.describe_user_byte(series, new_user)
    width = max([len(s) for s in old_desc] + [len("DATA0 = 0x00")])
    print("Option bytes%s:" % ("" if settings else " (no board_optionbytes.* settings)"))
    rows = [("USER = 0x%02X" % user, "USER = 0x%02X" % new_user)]
    rows += list(zip(old_desc, new_desc))
    rows += [("DATA0 = 0x%02X" % old_data0, "DATA0 = 0x%02X" % new_data0),
             ("DATA1 = 0x%02X" % old_data1, "DATA1 = 0x%02X" % new_data1)]
    for old, new in rows:
        print(("  %-*s%s" % (width + 2, old, "" if old == new else "-> " + new)).rstrip())
    if (new_user, new_data0, new_data1) == (user, old_data0, old_data1):
        print("Nothing to change." if settings else
              "Set them with board_optionbytes.<name> in platformio.ini.")
        return
    if rdpr != 0xA5:
        sys.stderr.write("Error: the flash is read-protected; run the disable_flash_protection "
                         "task first.\n")
        env.Exit(1)
    try:
        write(new_user, new_data0, new_data1)
    except Exception as exc:
        sys.stderr.write("Error: could not write the option bytes: %s\n" % exc)
        env.Exit(1)
    print("Written; the chip was reset to load them.")


option_bytes_action = env.VerboseAction(_option_bytes, "Setting Option Bytes")
env.AddPlatformTarget("optionbytes", None, option_bytes_action, "Set Option Bytes")
# "fuses" as in atmelavr, without a second entry in the IDE's task list
env.AlwaysBuild(env.Alias("fuses", None, option_bytes_action))

#
# Target: Disable / Enable / Check Code Read Protection, Erase
#
def generate_minichlink_action(args: List[str], action_name:str, upload_protocol_is_minichlink: bool):
    minichlink_path = os.path.join(
        platform.get_package_dir("tool-minichlink") or "",
        "minichlink"
    )
    cmd = ["\"%s\"" % minichlink_path]
    # we don't want uploader flags pertaining to other uploaders like wch-linke.
    if upload_protocol_is_minichlink:
        cmd.append("$UPLOADERFLAGS")
    cmd.extend(args)
    # print("Returning action: " + str(cmd))
    return env.VerboseAction(" ".join(cmd), action_name)

def generate_wlink_action(args: List[str], action_name:str):
    wchisp_path = os.path.join(
        platform.get_package_dir("tool-wlink") or "",
        "wlink"
    )
    cmd = ["\"%s\"" % wchisp_path]
    # the project's upload_flags (e.g. --device <serial>) when wlink is the
    # upload tool; with wch-link they are OpenOCD's
    if upload_protocol == "wlink":
        cmd.append("$UPLOADERFLAGS")
    cmd.extend(args)
    return env.VerboseAction(" ".join(cmd), action_name)

def generate_wchisp_action(args: List[str], action_name:str):
    wchisp_path = os.path.join(
        platform.get_package_dir("tool-wchisp") or "",
        "wchisp"
    )
    cmd = ["\"%s\"" % wchisp_path]
    if upload_protocol == "isp":
        cmd.append("$UPLOADERFLAGS")
    cmd.extend(args)
    return env.VerboseAction(" ".join(cmd), action_name)

def generate_openocd_action(args: List[str], action_name:str):
    # OpenOCD commands only supported through debugging adapters,
    # naturally.
    # Stuff like erasing / disabling code protection can still be done via
    # USB DFU / Serial bootloader tools, but we haven't integrated these yet.
    if not upload_protocol in debug_tools:
        print("Currently these actions require a debugging probe (e.g., WCH-Link(E)).")
        return None
    openocd_path = os.path.join(
        platform.get_package_dir("tool-openocd-riscv-wch") or "",
        "bin",
        "openocd"
    )

    cmd = [
        "\"%s\"" % openocd_path
    ]
    default_args: List[str] = debug_tools.get(upload_protocol).get("server").get("arguments", [])
    # small fixup with shell escaping. Quote args that have spaces in them.
    for (i, arg) in enumerate(default_args.copy()):
        if " " in arg and not arg.startswith('"'):
            default_args[i] = '"%s"' % arg
    cmd.extend(default_args)
    cmd.extend([
        "-c",
        "\"debug_level %d\"" % (3 if int(ARGUMENTS.get("PIOVERBOSE", 0)) else 2),
        "-c", "\"gdb_port disabled\"",
        "-c", "\"tcl_port disabled\"",
        "-c", "\"telnet_port disabled\"",
        "-c", "init",
        "-c", "halt"
    ])
    cmd.extend(args)
    cmd.extend([
        "-c", "shutdown"
    ])
    return env.VerboseAction(" ".join(cmd), action_name)

access_via_openocd = upload_protocol in debug_tools
if access_via_openocd and upload_protocol != "minichlink":
    env.AddPlatformTarget(
        "disable_flash_protection", None, generate_openocd_action([
            "-c", "\"flash probe 0\"",
            "-c", "\"flash protect 0 0 last off\"",
        ], "Disabling Flash Protection"),
        "Disable Flash Protection"
    )

    env.AddPlatformTarget(
        "enable_flash_protection", None, generate_openocd_action([
            "-c", "\"flash probe 0\"",
            "-c", "\"flash protect 0 0 last on\"",
        ], "Enabling Flash Protection"),
        "Enable Flash Protection"
    )

    env.AddPlatformTarget(
        "check_flash_protection", None, generate_openocd_action([
            "-c", "\"flash probe 0\"",
            "-c", "\"flash protect_check 0\"",
        ], "Checking Flash Protection"),
        "Check Flash Protection"
    )

elif upload_protocol == "isp":
    env.AddPlatformTarget(
        "info", None, generate_wchisp_action([
            "info"
        ], "Getting Device Info"),
        "Device Info (ISP)"
    )
    env.AddPlatformTarget(
        "disable_flash_protection", None, generate_wchisp_action([
            "config unprotect"
        ], "Disabling Flash Protection"),
        "Disable Flash Protection (ISP)"
    )
    env.AddPlatformTarget(
        "reset", None, generate_wchisp_action([
            "reset"
        ], "Restting Device"),
        "Reset (ISP)"
    )
# make minichlink SDI printf monitor show up even when it's not the selected upload protocol
is_minichlink = upload_protocol == "minichlink"
if upload_protocol == "minichlink" or "ch32fun" in frameworks or "ch32v003fun" in frameworks or len(frameworks) == 0:
    env.AddPlatformTarget(
        "sdi_printf_monitor", None, generate_minichlink_action([
            "-T"
        ], "Starting SDI Printf Monitor", is_minichlink),
        "Monitor SDI Printf (ch32fun)"
    )
if upload_protocol == "minichlink":
    env.AddPlatformTarget(
        "enable_flash_protection", None, generate_minichlink_action([
            "-P"
        ], "Enabling Flash Protection", is_minichlink),
        "Enable Flash Protection"
    )
    env.AddPlatformTarget(
        "disable_flash_protection", None, generate_minichlink_action([
            "-p"
        ], "Disabling Flash Protection", is_minichlink),
        "Disable Flash Protection"
    )

if upload_protocol == "wlink":
    # The chip loads its option bytes at reset: wlink's protect writes them,
    # but its readback ("Read protected: false") shows the state loaded
    # before. The reset makes the protection take effect, status shows it.
    env.AddPlatformTarget(
        "enable_flash_protection", None, [
            generate_wlink_action(["protect"], "Enabling Flash Protection"),
            generate_wlink_action(["reset"], "Resetting the MCU"),
            generate_wlink_action(["status"], "Checking Flash Protection"),
        ],
        "Enable Flash Protection"
    )
    # removing the read protection erases the code flash (chip behavior)
    env.AddPlatformTarget(
        "disable_flash_protection", None, generate_wlink_action([
            "unprotect"
        ], "Disabling Flash Protection"),
        "Disable Flash Protection"
    )
    # "wlink status" prints "Flash protected: true/false"
    env.AddPlatformTarget(
        "check_flash_protection", None, generate_wlink_action([
            "status"
        ], "Checking Flash Protection"),
        "Check Flash Protection"
    )

# Reset the configuration registers (option bytes, on the CH5xx USER_CFG) to
# the chip's defaults through the bootloader. Offered for every board with a
# bootloader, not only with upload_protocol = isp: on the CH5xx it is the way
# back when a configuration disabled the debug interface for the probe.
if upload_protocol == "isp" or "isp" in board_config.get("upload.protocols", []):
    # the reset makes the chip leave the bootloader and load the new values
    env.AddPlatformTarget(
        "reset_cfg", None, [
            generate_wchisp_action(["config reset"], "Resetting Configuration Registers"),
            generate_wchisp_action(["reset"], "Resetting the MCU"),
        ],
        "Reset Configuration Registers (ISP)"
    )

# Enable WLink options if tool installed or protocol selected.
if upload_protocol == "wlink" or platform.get_package_dir("tool-wlink") != "":
    env.AddPlatformTarget(
        "sdi_printf", None, generate_wlink_action([
            "sdi-print enable"
        ], "Enabling SDI Printf"),
        "Enable SDI Printf (NoneSDK)"
    )
    env.AddPlatformTarget(
        "disable_sdi_printf", None, generate_wlink_action([
            "sdi-print disable"
        ], "Disabling SDI Printf"),
        "Disable SDI Printf (NoneSDK)"
    )

#
# Target: Erase Flash
#
# ONE registration, covering whichever upload method the project uses, so
# "Erase Flash" is always offered and always means the same thing. It used to
# be declared separately inside the openocd and the isp branches, which left
# wlink and minichlink without it; adding two more copies would have meant
# four places able to disagree, and a duplicate target name where two
# conditions overlap.
#
# espota is the one method with no entry, and cannot have one: it uploads
# through the sketch already running on the board, so erasing the flash is the
# one thing it can never do.
erase_action = None
erase_label = "Erase Flash"

# THE SELECTED PROTOCOL DECIDES, with one exception below. Erasing with a
# tool the user has not got attached is no use: somebody uploading over the
# USB bootloader has no probe, and somebody using a probe may have no
# bootloader to fall back on.
if upload_protocol == "wlink":
    erase_action = generate_wlink_action(["erase"], "Erasing Flash")
elif upload_protocol == "minichlink":
    # -E is "Erase chip" in minichlink's own option table.
    erase_action = generate_minichlink_action(
        ["-E"], "Erasing Chip", is_minichlink)
elif upload_protocol == "isp":
    erase_action = generate_wchisp_action(["erase"], "Erasing Device")
    erase_label = "Erase Flash (ISP)"
elif access_via_openocd:
    if chip_name.startswith("ch32h41"):
        # THE EXCEPTION, and it is not a preference. The dual-core config
        # runs OpenOCD with "page_erase" (so that a V3F and a V5F upload keep
        # each other's image), and in that mode WCH's driver erases pages only
        # while it writes: "flash erase_sector 0 0 last" reports success and
        # erases nothing (tested on the CH32H417, OpenOCD v2.13). Without
        # page_erase it erases the whole chip, but the arguments come from the
        # debug server here. What boots after a "successful" erase is then the
        # old firmware.
        #
        # Substituting wlink here is safe because this branch means a debug
        # probe is already the upload path, and platform.py marks tool-wlink
        # non-optional for every board, so it is always installed.
        erase_action = generate_wlink_action(
            ["erase"], "Erasing Flash (wlink: OpenOCD erases nothing with page_erase)")
    else:
        erase_action = generate_openocd_action([
            "-c", "\"flash probe 0\"",
            "-c", "\"flash erase_sector 0 0 last\"",
        ], "Erasing Flash")

if erase_action is not None:
    env.AddPlatformTarget("erase", None, erase_action, erase_label)

#
# Setup default targets
#

#
# Targets: filesystem image (buildfs / uploadfs)
#
# Only for cores that reserve a filesystem partition and say where it is. The
# ch32h4 Arduino core publishes CH32H4_FS_START and CH32H4_FS_SIZE from its own
# build script, which derives them from the same constants the linker script
# uses -- so there is exactly one definition of where the partition lives, and
# an image can never be written over the sketch because two files disagreed.
#
# A size of zero means the sketch did not ask for a filesystem, and the targets
# say so rather than silently building a zero-length image.

fs_size = int(env.get("CH32H4_FS_SIZE", 0) or 0)
fs_start = int(env.get("CH32H4_FS_START", 0) or 0)

if fs_size > 0 and fs_start > 0:
    # mklittlefs comes from earlephilhower's package, the same one
    # platform-raspberrypi uses. Two reasons rather than the registry's
    # platformio/tool-mklittlefs: that one is the 2021 ESP8266 build, and this
    # one ships for every host PlatformIO runs on -- windows x86/amd64/arm64,
    # macOS intel and Apple silicon, and linux x86_64/i686/aarch64/armv6l and
    # armv7l. The "rp2040" in the name is where it was packaged, not what it
    # can write; a LittleFS image is defined by the geometry arguments below.
    #
    # Resolved to a path, NOT invoked as a bare name. Relying on PATH works
    # only on a machine that happens to have one installed, and silently picks
    # up whichever version that is -- and the version decides the on-disk
    # format.
    mkfs_dir = platform.get_package_dir("tool-mklittlefs-rp2040-earlephilhower") or ""
    mkfs_tool = os.path.join(mkfs_dir, "mklittlefs")

    env.Replace(
        MKFSTOOL=mkfs_tool,
        # Geometry has to match what the core configures LittleFS with, or the
        # image mounts as corrupt: 8 KB erase blocks and a 256-byte program
        # page, which is this part's flash page-program size.
        FSBLOCKSIZE=int(env.get("CH32H4_FS_BLOCK_SIZE", 8192)),
        FSPAGESIZE=int(env.get("CH32H4_FS_PAGE_SIZE", 256)),
    )

    def _mkfs_action(target, source, env):
        """Everything that should fail with a sentence, not a traceback."""
        if not mkfs_dir:
            sys.stderr.write(
                "Error: tool-mklittlefs-rp2040-earlephilhower is not "
                "installed, so no filesystem image can be built. It is "
                "fetched on demand for the buildfs and uploadfs targets; if "
                "you reached this another way, install it with 'pio pkg "
                "install -t earlephilhower/"
                "tool-mklittlefs-rp2040-earlephilhower'.\n")
            env.Exit(1)
        data_dir = env.subst("$PROJECT_DATA_DIR")
        if not os.path.isdir(data_dir):
            sys.stderr.write(
                "Error: no data directory at %s. Put the files you want in the"
                " filesystem there.\n" % data_dir)
            env.Exit(1)
        return None

    target_fs_image = os.path.join("$BUILD_DIR", "littlefs.bin")

    fs_image = env.Command(
        target_fs_image,
        "$PROJECT_DATA_DIR",
        [
            env.VerboseAction(_mkfs_action, None),
            env.VerboseAction(
                '"$MKFSTOOL" -c "$SOURCE" -b $FSBLOCKSIZE -p $FSPAGESIZE'
                ' -s %d "$TARGET"' % fs_size,
                "Building filesystem image $TARGET"),
        ],
    )
    AlwaysBuild(fs_image)

    env.AddPlatformTarget(
        "buildfs", fs_image, None, "Build Filesystem Image",
        "Build a LittleFS image from the data/ directory")

    # Flashed at the partition's own address, NOT at the start of flash. The
    # sketch is not touched.
    #
    # WLINK EXPLICITLY, not $UPLOADER. Two reasons, and the first one alone is
    # fatal: on this board $UPLOADER is openocd, which does not take "flash
    # --address" and fails with "unknown option -- address". And even with the
    # right syntax openocd cannot program the upper flash, which is precisely
    # where a filesystem partition lives -- 0x080CC000 for a 128 KB one. wlink
    # is the tool that can write it, which is why the hardware harness uses it
    # for everything.
    wlink = os.path.join(platform.get_package_dir("tool-wlink") or "", "wlink")

    env.AddPlatformTarget(
        "uploadfs", fs_image,
        [env.VerboseAction(
            '"%s" flash --address 0x%08X "$SOURCE"' % (wlink, fs_start),
            "Uploading filesystem image to 0x%08X" % fs_start)],
        "Upload Filesystem Image",
        "Write the LittleFS image into the flash partition")


Default([target_buildprog, target_size])
