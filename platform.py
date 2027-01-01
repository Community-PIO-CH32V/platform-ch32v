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

import os
import re
import subprocess
import tempfile
import sys
from platformio.public import PlatformBase
from platformio import util

IS_WINDOWS = sys.platform.startswith("win")

class Ch32vPlatform(PlatformBase):
    # WCH's toolchain (from MounRiver Studio); hosts without one use the xPack
    # toolchain below.
    riscv_toolchain = {
        # Windows
        "windows_amd64": "https://github.com/Community-PIO-CH32V/toolchain-riscv-windows.git",
        "windows_x86": "https://github.com/Community-PIO-CH32V/toolchain-riscv-windows.git",
        # No Windows ARM64 or ARM32 builds.
        # Linux
        "linux_x86_64": "https://github.com/Community-PIO-CH32V/toolchain-riscv-linux.git",
        #"linux_i686": "",
        #"linux_aarch64": "",
        #"linux_armv7l": "",
        #"linux_armv6l": "",
        # Mac (Intel and ARM are separate)
        "darwin_x86_64": "https://github.com/Community-PIO-CH32V/toolchain-riscv-mac.git",
        "darwin_arm64": "https://github.com/Community-PIO-CH32V/toolchain-riscv-mac.git"
    }
    # Branch of the toolchain repositories for each GCC version (WCH's GCC 8 is
    # the default branch)
    gcc_branches = {"8": "", "12": "#gcc12", "15": "#gcc15"}
    # Tags used instead of those branches. A new tag is a new string, so an
    # existing installation fetches the new package; it would keep the old one
    # if only the branch moved. 15.2.0-2 has WCH's signatures on libzstd: with
    # the first package, macOS refused to load it and the assembler aborted.
    gcc_tags = {("darwin_arm64", "15"): "#15.2.0-2"}
    # The open-source xPack GNU RISC-V Embedded GCC (upstream GCC, triple
    # riscv-none-elf), selected with "board_build.toolchain = xpack". It has
    # builds for every host, but not WCH's "xw" extension: the builder takes
    # "xw" out of -march and maps interrupt("WCH-Interrupt-fast") to a standard
    # interrupt handler.
    # The packages are xPack's release archives with a package.json added,
    # see https://github.com/Community-PIO-CH32V/toolchain-riscv-xpack. They
    # are named toolchain-riscv-xpack: WCH's toolchain is toolchain-riscv, and
    # a core keeps one package per name, so with a shared name every switch
    # between the two would download the other one again.
    xpack_toolchain = {
        sys_type: "https://github.com/Community-PIO-CH32V/toolchain-riscv-xpack/releases/download/"
                  "v15.2.0-1/toolchain-riscv-xpack-%s-1.150200.1.tar.gz" % sys_type
        for sys_type in ("windows_amd64", "linux_x86_64", "linux_aarch64", "darwin_x86_64", "darwin_arm64")
    }

    # Hosts whose only WCH toolchain is GCC 8 (MounRiver Studio has no GCC 12
    # or 15 for Intel Macs). There, the xPack toolchain (no "xw") is the
    # default where GCC 8 falls short, and WCH's GCC 8 (with "xw") elsewhere:
    # - chips with "z..." extensions (zmmul, zba, zbb, ...), which GCC 8 does
    #   not know: the builder would drop them from -march, so e.g. a CH32V00x
    #   without "zmmul" multiplies in software;
    # - the CH32V4x7 series: its SDK reads vector CSRs (vxrm, vl, ...), which
    #   GCC 8's assembler does not know;
    # - the Arduino framework: GCC 8's linker rejects the ch32-community
    #   core's linker scripts and the UIAP core's --no-warn-rwx-segments.
    gcc8_only_hosts = ("darwin_x86_64",)

    @staticmethod
    def gcc8_unsupported(march="", mcu="", frameworks=()) -> bool:
        """True if WCH's GCC 8 is not the right default for this chip and
        framework: it cannot build it, or (for "_z..." extensions such as the
        CH32X3x5's and CH32H41x's Zb*) only without those instructions, which
        builder/main.py then drops."""
        if isinstance(frameworks, str):
            frameworks = [f.strip() for f in frameworks.split(",")]
        return ("_z" in str(march).lower()
                or str(mcu).lower().startswith("ch32v4")
                or "arduino" in (frameworks or ())
                # Zephyr always adds "_zicsr_zifencei" to -march, which GCC 8
                # does not know ("unsupported ISA substring")
                or "zephyr" in (frameworks or ()))

    @staticmethod
    def gcc_ref(sys_type: str, gcc_version: str) -> str:
        """Branch or tag of the toolchain repository for a GCC version."""
        return Ch32vPlatform.gcc_tags.get(
            (sys_type, gcc_version), Ch32vPlatform.gcc_branches[gcc_version])

    @staticmethod
    def selected_toolchain(sys_type: str, option, march="", gcc_version="", mcu="", frameworks=()) -> str:
        """'wch' or 'xpack': board_build.toolchain if set. Otherwise WCH's if
        the host has one, except on a GCC 8 only host where GCC 8 cannot build
        the chip and framework (see gcc8_only_hosts), unless
        board_build.gcc_version asks for WCH's toolchain."""
        if option:
            toolchain = str(option).lower()
        elif sys_type not in Ch32vPlatform.riscv_toolchain:
            toolchain = "xpack"
        elif (sys_type in Ch32vPlatform.gcc8_only_hosts and not gcc_version
                and Ch32vPlatform.gcc8_unsupported(march, mcu, frameworks)):
            toolchain = "xpack"
        else:
            toolchain = "wch"
        if toolchain not in ("wch", "xpack"):
            sys.stderr.write("Error: board_build.toolchain = %s is not one of wch, xpack\n" % toolchain)
            sys.exit(1)
        return toolchain

    # GCC version used when platformio.ini sets no board_build.gcc_version.
    # GCC 15 comes from MounRiver Studio, which has no build for Intel Macs
    # (and GCC 12 had none either).
    default_gcc_version = {
        "windows_amd64": "15",
        "windows_x86": "15",
        "linux_x86_64": "15",
        "darwin_x86_64": "8",
        "darwin_arm64": "15",
    }
    # Each URL is a GitHub archive of one commit on that OS's branch of
    # tool-minichlink (the branch name is in the comment after it). Like the
    # wlink tags below, a new commit id is a new string, so an existing
    # installation fetches the new tool; and an archive is a single download,
    # where a "repo.git#<commit>" URL would make PlatformIO clone the whole
    # repository history.
    #
    # Updating: push the new binaries to the OS branches and replace the
    # commit ids below with the new heads of those branches.
    minichlink_tool = {
        # Windows
        "windows_amd64": "https://github.com/Community-PIO-CH32V/tool-minichlink/archive/40cbf94b5f82c8013f548d4fffb1f70f9b0dbf0c.zip", # windows
        "windows_x86": "https://github.com/Community-PIO-CH32V/tool-minichlink/archive/40cbf94b5f82c8013f548d4fffb1f70f9b0dbf0c.zip", # windows
        # No Windows ARM64 or ARM32 builds.
        # Linux
        "linux_x86_64": "https://github.com/Community-PIO-CH32V/tool-minichlink/archive/f11723872f40fa92976ca79f100db19c5e23b932.zip", # linux
        #"linux_i686": "",
        #"linux_aarch64": "",
        #"linux_armv7l": "",
        #"linux_armv6l": "",
        # Mac (Intel and ARM are separate)
        "darwin_x86_64": "https://github.com/Community-PIO-CH32V/tool-minichlink/archive/1b387df6020b886c8d98eb7c0104b15c29a26ffc.zip", # mac
        "darwin_arm64": "https://github.com/Community-PIO-CH32V/tool-minichlink/archive/e5466643afd61f38a61a9c1d2fe0e5521d83385b.zip" # mac_arm64
    }
    # WCH's OpenOCD from MounRiver Studio, as GitHub archives of one commit on
    # each OS branch of tool-openocd-riscv-wch (branch name in the comment).
    # Same reasons as minichlink above: a new commit is a new URL, so
    # installations update, and an archive is one download.
    #
    # Updating: push the new files to the OS branch (Linux and macOS need
    # their libraries next to the binary, see the branch history) and
    # replace the commit id here.
    openocd_tool = {
        # Windows: v2.13 from MounRiver Studio 3.1.0 (2026-11-10)
        "windows_amd64": "https://github.com/Community-PIO-CH32V/tool-openocd-riscv-wch/archive/8276eeeacfeed59f5a91b746e7e58a0b32faa726.zip", # main
        "windows_x86": "https://github.com/Community-PIO-CH32V/tool-openocd-riscv-wch/archive/8276eeeacfeed59f5a91b746e7e58a0b32faa726.zip", # main
        # Linux: v2.10 from MounRiver Studio 3.0.0 (2026-10-21)
        "linux_x86_64": "https://github.com/Community-PIO-CH32V/tool-openocd-riscv-wch/archive/6f4426ee3965ee5abda631ff41f9d2a7d1e522b5.zip", # linux
        # Mac Intel: 2.11 (2026-02-28), no newer x86_64 build from WCH
        "darwin_x86_64": "https://github.com/Community-PIO-CH32V/tool-openocd-riscv-wch/archive/20772531ff69854157a801b0e43b102dda00b226.zip", # darwin_x64
        # Mac Apple Silicon: v2.12 from MounRiver Studio 3.0.0 (2026-10-21),
        # libraries and signature fixed by the fix/dylib workflow
        "darwin_arm64": "https://github.com/Community-PIO-CH32V/tool-openocd-riscv-wch/archive/a2a69718ae382320cdcdfdf1511ac89172708888.zip", # darwin_arm
    }
    # PINNED TO A TAG, NOT A BRANCH -- and the version in the tag name is the
    # reason. PlatformIO installs a VCS package once and keys it by this exact
    # string, so a branch name never changes and an existing installation
    # keeps whatever binary it cloned. Everyone who had this platform before
    # would have stayed on wlink 0.1.1, which reports "Probe is not attached to
    # an MCU" on the CH32H41x and cannot program it at all. Changing the string
    # is what makes the next build fetch the new tool.
    #
    # A tag rather than a commit id: PlatformIO shallow-clones a branch or tag
    # (--depth 1 --branch <tag>) but does a FULL clone for a commit id, and
    # this repo's master branch carries every package tarball ever built --
    # about 15 MB of history to download for a 1 MB tool.
    #
    # Updating: push the new binaries to the OS branches, tag each one
    # 0.<minor>.<datecode>-<branch>, and bump the four lines below.
    wlink_tool = {
        # Windows. Both systypes get the x86 build: the x64 build of 0.1.2
        # fails with a driver error on Windows, and x86 works against the WCH
        # drivers as well.
        "windows_amd64": "https://github.com/Community-PIO-CH32V/tool-wlink.git#0.24.261214-windows",
        "windows_x86": "https://github.com/Community-PIO-CH32V/tool-wlink.git#0.24.261214-windows",
        # No Windows ARM64 or ARM32 builds.
        # Linux
        "linux_x86_64": "https://github.com/Community-PIO-CH32V/tool-wlink.git#0.24.261214-linux",
        #"linux_i686": "",
        #"linux_aarch64": "",
        #"linux_armv7l": "",
        #"linux_armv6l": "",
        # Mac (Intel and ARM are separate)
        "darwin_x86_64": "https://github.com/Community-PIO-CH32V/tool-wlink.git#0.24.261214-mac_x64",
        "darwin_arm64": "https://github.com/Community-PIO-CH32V/tool-wlink.git#0.24.261214-mac_arm64"
    }
    # wchisp (upload_protocol = isp), pinned to tags of the OS branches of
    # tool-wchisp in the same way as wlink above. The binaries come from
    # https://github.com/Community-PIO-CH32V/wchisp (release
    # v0.3.0-f51b1ce.1: upstream ch32-rs/wchisp f51b1ce of 2026-11-15, with
    # CH570/CH572 and CH32H417 support, plus an Intel macOS build); upstream
    # has no release after v0.3.0 (2024-10).
    wchisp_tool = {
        "windows_amd64": "https://github.com/Community-PIO-CH32V/tool-wchisp.git#0.31.261212-windows",
        # No Windows x86, ARM64 or ARM32 builds.
        "linux_x86_64": "https://github.com/Community-PIO-CH32V/tool-wchisp.git#0.31.261212-linux",
        "linux_aarch64": "https://github.com/Community-PIO-CH32V/tool-wchisp.git#0.31.261212-linux_arm64",
        "darwin_x86_64": "https://github.com/Community-PIO-CH32V/tool-wchisp.git#0.31.261212-mac_x64",
        "darwin_arm64": "https://github.com/Community-PIO-CH32V/tool-wchisp.git#0.31.261212-mac_arm64"
    }

    def get_boards(self, id_=None):
        result = super().get_boards(id_)
        if not result:
            return result
        if id_:
            return self._add_default_debug_tools(result)
        else:
            for key in result:
                result[key] = self._add_default_debug_tools(result[key])
        return result

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._use_host_packages(util.get_systype())

    def _use_host_packages(self, sys_type):
        """Put this host's builds of the OS-specific packages into
        self.packages. platform.json can only name one build, the Windows one,
        and configure_default_packages() runs for a project only: without
        this, "pio pkg install --platform" (CI) and "pio pkg update" installed
        the Windows builds on every OS, and the first project build then
        downloaded this host's builds on top."""
        for package, versions in (("tool-openocd-riscv-wch", Ch32vPlatform.openocd_tool),
                                  ("tool-wlink", Ch32vPlatform.wlink_tool),
                                  ("tool-wchisp", Ch32vPlatform.wchisp_tool),
                                  ("tool-minichlink", Ch32vPlatform.minichlink_tool)):
            if sys_type in versions:
                self.packages[package]["version"] = versions[sys_type]
        if sys_type not in Ch32vPlatform.wlink_tool:
            # no wlink build for this host: not the Windows one from platform.json
            self.packages["tool-wlink"]["optional"] = True
        if sys_type in Ch32vPlatform.riscv_toolchain:
            self.packages["toolchain-riscv"]["version"] = (
                Ch32vPlatform.riscv_toolchain[sys_type]
                + Ch32vPlatform.gcc_ref(sys_type, Ch32vPlatform.default_gcc_version.get(sys_type, "8")))
        elif sys_type in Ch32vPlatform.xpack_toolchain:
            # no WCH toolchain for this host: projects default to xPack here
            self.packages["toolchain-riscv-xpack"]["version"] = Ch32vPlatform.xpack_toolchain[sys_type]
            self.packages["toolchain-riscv-xpack"]["optional"] = False
            self.packages["toolchain-riscv"]["optional"] = True

    def configure_default_packages(self, variables, targets):
        sys_type = util.get_systype()
        # until toolchain is not yet approved in PIO registry: redirect packages at will here
        # (temporary)
        frameworks = variables.get("pioframework", [])
        # The GCC version is the branch of the toolchain repository; GCC 8 is
        # the default branch. "board_build.gcc_version = 12" in platformio.ini
        # selects another version, e.g. if a project does not build with GCC 15.
        # The OS builds of OpenOCD, wlink, wchisp and minichlink are already
        # set, in __init__ (_use_host_packages). That has to stay before the
        # first board_config() call: the board manifest is cached with its
        # debug tools, whose OpenOCD paths (-s .../bin, -s .../scripts) are
        # looked up with the package version. With the registry version from
        # platform.json, the installed OpenOCD is not found, the paths come
        # out relative, and uploads fail with "Can't find wch-riscv.cfg".
        # wchisp and minichlink need theirs whether or not this env uses
        # them: for any upload target, PlatformIO's own
        # configure_default_packages() makes every "uploader" package
        # mandatory.
        board = variables.get("board")
        board_cfg = self.board_config(board) if board else {}
        march = variables.get("board_build.march") or board_cfg.get("build.march", "")
        mcu = variables.get("board_build.mcu") or board_cfg.get("build.mcu", "")
        toolchain = Ch32vPlatform.selected_toolchain(
            sys_type, variables.get("board_build.toolchain"), march,
            variables.get("board_build.gcc_version"), mcu, frameworks)
        if toolchain == "xpack":
            if sys_type not in Ch32vPlatform.xpack_toolchain:
                sys.stderr.write("Error: there is no RISC-V toolchain for %s\n" % sys_type)
                sys.exit(1)
            self.packages["toolchain-riscv-xpack"]["version"] = Ch32vPlatform.xpack_toolchain[sys_type]
            self.packages["toolchain-riscv-xpack"]["optional"] = False
            self.packages["toolchain-riscv"]["optional"] = True
        elif sys_type not in Ch32vPlatform.riscv_toolchain:
            sys.stderr.write(
                "Error: WCH has no toolchain for %s, use board_build.toolchain = xpack\n" % sys_type)
            sys.exit(1)
        else:
            gcc_version = str(variables.get(
                "board_build.gcc_version",
                Ch32vPlatform.default_gcc_version.get(sys_type, "8")))
            if gcc_version not in Ch32vPlatform.gcc_branches:
                sys.stderr.write(
                    "Error: board_build.gcc_version = %s is not one of %s\n"
                    % (gcc_version, ", ".join(Ch32vPlatform.gcc_branches)))
                sys.exit(1)
            gcc_branch = Ch32vPlatform.gcc_ref(sys_type, gcc_version)
            self.packages["toolchain-riscv"]["version"] = Ch32vPlatform.riscv_toolchain[sys_type] + gcc_branch
        if not variables.get("board"):
            return super().configure_default_packages(variables, targets)
        # The FreeRTOS, Harmony LiteOS and RT-Thread package needs the 
        # NoneSDK as a base package
        if any([framework in frameworks for framework in ("freertos", "harmony-liteos", "rt-thread", "tencent-os")]):
            self.packages["framework-wch-noneos-sdk"]["optional"] = False
        # upload via USB bootloader wanted? (called "isp" in our platform)
        # then activate package
        board = variables.get("board")
        board_config = self.board_config(board)
        default_protocol = board_config.get("upload.protocol") or ""
        upload_protocol = variables.get("upload_protocol", default_protocol)
        uses_wchisp = upload_protocol == "isp"
        # minichlink also for ch32fun's SDI printf monitor, and as debug tool
        uses_minichlink = (upload_protocol == "minichlink"
                           or variables.get("debug_tool") == "minichlink"
                           or "ch32fun" in frameworks or "ch32v003fun" in frameworks
                           or len(frameworks) == 0)
        if uses_wchisp:
            self.packages["tool-wchisp"]["optional"] = False
        if uses_minichlink:
            self.packages["tool-minichlink"]["optional"] = False
        #elif variables.get("upload_protocol", default_protocol) == "wlink":
        # Always update the link to the tool-wlink tool, because for all uploads we want to have the "Enable SDI Print" available
        if sys_type in Ch32vPlatform.wlink_tool:
            self.packages["tool-wlink"]["optional"] = False
        # mklittlefs, only when a filesystem image is actually being built.
        # Leaving it optional otherwise means the great majority of builds,
        # which have no data/ directory, never download it.
        #
        # uploadfs is listed as well as buildfs because it depends on the
        # image, so it needs the tool that makes one.
        uses_mklittlefs = any(t in targets for t in ("buildfs", "uploadfs"))
        if uses_mklittlefs:
            self.packages["tool-mklittlefs-rp2040-earlephilhower"]["optional"] = False
        build_core = variables.get("board_build.core", board_config.get("build.core", "arduino"))
        if "arduino" in frameworks:
            if build_core in ("openwch", "ch32v", "ch32v003"):
                # "ch32v" (ArduinoCore-CH32V) and "ch32v003" (arduino-wch32v003)
                # were dropped: the builder says so, without downloading an
                # unrelated core first.
                self.frameworks["arduino"]["package"] = "framework-arduino-openwch-ch32"
            elif build_core == "ch32-community":
                # the ch32-community fork of the openwch core
                self.frameworks["arduino"]["package"] = "framework-arduino-ch32-community"
            elif build_core == "uiap_hid":
                # tarosay's UIAPduino HID core: CH32V003 with WebHID / HID
                # keyboard and mouse over rv003usb
                self.frameworks["arduino"]["package"] = "framework-arduino-uiap-hid"
            elif build_core == "deqingsun":
                # Deqing Sun's fork of the openwch core: the CH572 and CH573
                self.frameworks["arduino"]["package"] = "framework-arduino-deqingsun-ch32"
            elif build_core == "ch32h4":
                # The CH32H4 core. Without this case the board fell through to
                # the framework's default package, the openwch core, and the
                # builder then found no framework-arduinoch32h4 to build.
                self.frameworks["arduino"]["package"] = "framework-arduinoch32h4"
            # A core can have its own default clock, where the board's f_cpu
            # is for the other frameworks (XPU Labs Petros: Wire needs 100 MHz,
            # which WCH's SDK does not have). PlatformIO applies
            # board_build.f_cpu from platformio.ini after this.
            core_f_cpu = board_config.get("build.arduino.%s.f_cpu" % build_core, "")
            if core_f_cpu:
                board_config.update("build.f_cpu", core_f_cpu)
        if "zephyr" in frameworks:
            for p in self.packages:
                if p in ("tool-cmake", "tool-dtc", "tool-ninja"):
                    self.packages[p]["optional"] = False
            if not IS_WINDOWS:
                self.packages["tool-gperf"]["optional"] = False
        result = super().configure_default_packages(variables, targets)
        # PlatformIO makes every "uploader" package mandatory for upload
        # targets; keep the ones this env does not use optional, so that an
        # upload does not download them.
        for package, used in (("tool-wchisp", uses_wchisp),
                              ("tool-minichlink", uses_minichlink),
                              ("tool-mklittlefs-rp2040-earlephilhower", uses_mklittlefs)):
            if not used:
                self.packages[package]["optional"] = True
        return result

    def _add_default_debug_tools(self, board):
        debug = board.manifest.get("debug", {})
        if "tools" not in debug:
            debug["tools"] = {}

        tools = (
            "wch-link",
            "minichlink",
        )
        reset_run_cmds = ["   monitor reset"]
        # on CH32X3x5, a plain "reset" of a halted core leaves it halted at the
        # reset vector, so the target would not run after the debug session.
        if str(board.manifest.get("build", {}).get("series", "")).startswith("ch32x3x5"):
            reset_run_cmds = ["   monitor reset halt", "   monitor resume"]
        openocd_reset_cmds = [
            "define pio_reset_halt_target",
            "   monitor reset halt",
            # GDB doesn't know the monitor command changed the target: without
            # this it showed the registers from before the reset (empty
            # debug_init_break)
            "   maintenance flush register-cache",
            "end",
            "define pio_reset_run_target",
            *reset_run_cmds,
            "end",
        ]
        # The QingKe V2 cores (RV32E: CH32V00x, CH641, ...) have no trigger module.
        # OpenOCD emulates breakpoints in flash, but a watchpoint failed: with
        # this, GDB uses software watchpoints (single steps).
        if board.manifest.get("build", {}).get("mabi", "") == "ilp32e":
            openocd_reset_cmds.append("set remote hardware-watchpoint-limit 0")
        # everything after pio_reset_halt_target, for tools that define their own
        openocd_reset_run_cmds = openocd_reset_cmds[openocd_reset_cmds.index("end") + 1:]
        minichlink_reset_cmds = [
            "define pio_reset_halt_target",
            "   monitor reset halt",
            # GDB doesn't know the monitor command changed the target: without
            # this it showed the registers from before the reset
            "   maintenance flush register-cache",
            "end",
            "define pio_reset_run_target",
            "   monitor reset",
            "end",
            # minichlink has no hardware watchpoints: with this, GDB uses
            # software watchpoints (single steps) instead of failing
            "set remote hardware-watchpoint-limit 0",
        ]
        init_cmds = [
            "set mem inaccessible-by-default off",
            # Frames name their source file by its base name ("main.c", not
            # "src\main.c"). VS Code's PlatformIO debugger finds the "Static"
            # variables of the current file in the symbol table, where GCC
            # names each source by its base name only (the ELF FILE symbol),
            # and compares that with the frame's file name exactly. With GDB's
            # default (the path as passed to the compiler, relative to the
            # project folder), the two never matched and the list stayed
            # empty. Source paths for opening files come from "fullname",
            # which this setting does not change.
            "set filename-display basename",
            "set arch riscv:rv32",
            # compatible with only WCH's gdb version, decodes code generated with "xw" correctly
            "set disassembler-options xw",
            "set remotetimeout unlimited",
            # GDB writes breakpoints to the target when they are set, not at every
            # resume (fewer flash rewrites, e.g. with the two cores of the H41x)
            "set breakpoint always-inserted on",
            "target extended-remote $DEBUG_PORT",
            # Load first, then reset, then set debug_init_break: a breakpoint set
            # before "load" is written into flash at once (always-inserted) and
            # the load overwrites it, so the session never stopped there (#130).
            # The reset also starts a session without upload from the beginning.
            "$LOAD_CMDS",
            "pio_reset_halt_target",
            "$INIT_BREAK",
        ]
        for tool in tools:
            if tool in debug["tools"]:
                continue
            if tool == "wch-link":
                server_args = [
                    "-s",
                    os.path.join(
                        self.get_package_dir("tool-openocd-riscv-wch") or "",
                        "bin"
                    ),
                    "-s",
                    os.path.join(
                        self.get_package_dir("tool-openocd-riscv-wch") or "",
                        "scripts"
                    )
                ]
                if debug.get("openocd_config", ""):
                    server_args.extend(["-f", debug.get("openocd_config")])
                else:
                    assert debug.get("openocd_target"), (
                        "Missing target configuration for %s" % board.id
                    )
                    # All tools are FTDI based
                    server_args.extend(
                        [
                            "-f",
                            "interface/ftdi/%s.cfg" % tool,
                            "-f",
                            "target/%s.cfg" % debug.get("openocd_target"),
                        ]
                    )
                # Ugly countermeasure. Usually this is "gdb_port pipe" but GCC12 has a bug
                # that prevents it from starting OpenOCD in pipe mode. Hence, we have to revert
                # to reserving a port number for the GDB communication. But we can still disable
                # all other ports.
                # GCC8 would not need this.
                server_args.extend([
                    "-c", "gdb_port 3333; tcl_port disabled; telnet_port disabled"
                ])
                debug_port = "localhost:3333"
                tool_reset_cmds = openocd_reset_cmds
                # for h41x dual core chips: enable " -c page_erase". We can see that based on the openocd_config ("wch-dual-core.cfg")
                if debug.get("openocd_config", "").find("wch-dual-core.cfg") != -1:
                    server_args.extend([
                        "-c", "page_erase"
                    ])
                    # check if we are v3f (core0) or v5f (core1)
                    # for debugging core 1 we have to connect to localhost:3334 instead of :3333
                    # (debug.core: the core to debug when it is not the build's cpu_core,
                    # e.g. the Arduino core's sketch runs on the V5F)
                    if debug.get("core", board.manifest.get("build", {}).get("cpu_core", "v3f")) == "v5f":
                        debug_port = "localhost:3334"
                        # "reset halt" halts both cores, and GDB's continue
                        # resumes only the V5F, which waits for the V3F to
                        # wake it: resume the V3F, the V5F stays halted.
                        tool_reset_cmds = [
                            "define pio_reset_halt_target",
                            "   monitor reset halt",
                            "   monitor targets wch_riscv.cpu.0",
                            "   monitor resume",
                            "   monitor targets wch_riscv.cpu.1",
                            "end",
                        ] + openocd_reset_run_cmds
                    else:
                        # WCH's SDK startup for the V3F copies main() and the
                        # rest of .highcode from flash to RAM after the reset.
                        # WCH's OpenOCD sets every breakpoint in RAM as an
                        # ebreak in memory (also "hw" ones), so the copy
                        # overwrote them and the session never stopped.
                        # Run to the end of the copy first: the SDK's label
                        # _ram_code_loaded is in flash, where a hardware
                        # breakpoint works (the V3F's data watchpoints fire
                        # far from their address). Breakpoints that already
                        # exist (restart) are disabled over the reset and the
                        # copy and enabled after it, which writes them into
                        # the copied code. With an empty debug_init_break
                        # ($pio_skip_startup 0) the session stays at the
                        # reset, to debug the startup code.
                        tool_reset_cmds = [
                            "define pio_reset_halt_target",
                            "   if $pio_skip_startup && (unsigned int)&main >= 0x20000000",
                            "      disable",
                            "      monitor reset halt",
                            "      thbreak *_ram_code_loaded",
                            "      continue",
                            "      enable",
                            "   else",
                            "      monitor reset halt",
                            "      maintenance flush register-cache",
                            "   end",
                            "end",
                            "set $pio_skip_startup = 1",
                        ] + openocd_reset_run_cmds
                # On the CH32H41x GDB's load fails on images with separate
                # sections, so the upload tool (wlink by default) loads the
                # firmware before the session (debug.openocd_preload, see
                # gen_boarddefs.py).
                if debug.get("openocd_preload", False):
                    debug_load_cmds = "preload"
                else:
                    debug_load_cmds = None
                debug["tools"][tool] = {
                    "init_cmds": tool_reset_cmds + init_cmds,
                    "server": {
                        "package": "tool-openocd-riscv-wch",
                        "executable": "bin/openocd",
                        "arguments": server_args,
                    },
                    # reference opened port
                    "port": debug_port
                }
                if debug_load_cmds:
                    debug["tools"][tool]["load_cmds"] = debug_load_cmds
                # The ch32h4 Arduino core has no main() (the V5F starts in
                # ch32h4_v5f_main), so stop at the sketch's setup() instead.
                if board.manifest.get("build", {}).get("core", "") == "ch32h4":
                    debug["tools"][tool]["init_break"] = "tbreak setup"
            elif tool == "minichlink":
                debug["tools"][tool] = {
                    "server": {
                        "package": "tool-minichlink",
                        "executable": "minichlink",
                        "arguments": [
                            "-b", # Reboot out of Halt
                            "-a", # Reboot into Halt
                            "-G"  # "Terminal + GDB"
                        ]
                    },
                    # The minichlink GDB server does not support the "load" command
                    # So, we have to tell PIO to preflash the binary using the regular upload command
                    "load_cmds": "preload",
                    "init_cmds": minichlink_reset_cmds + init_cmds,
                    "port": "localhost:3333", # default port of that tool
                    "read_pattern": "GDBServer Running",
                }
            debug["tools"][tool]["onboard"] = tool in debug.get("onboard_tools", [])
            debug["tools"][tool]["default"] = tool in debug.get("default_tools", [])
        board.manifest["debug"] = debug
        return board

    @staticmethod
    def memory_splits(board_config):
        """The chip's flash/RAM splits, [flash, RAM] in bytes, by WCH-Link
        split mode: the board's upload.memory_split, with None for modes that
        the chip does not have. The mode is USER[7:6]. The CH32V4x7 only has
        bit 6 (RAM_CODE_MOD); bit 7 is reserved and must stay 1, so its modes
        are 2 and 3."""
        splits = board_config.get("upload.memory_split", [])
        series = str(board_config.get("build.series", "")).lower()
        first_mode = 2 if series == "ch32v4x7" else 0
        return [None] * first_mode + list(splits) if splits else []

    @staticmethod
    def memory_split_mode(splits, flash_size, ram_size, code_flash_size=None):
        """The WCH-Link split mode (index into memory_splits()) for these
        flash and RAM sizes, or None if the chip has no such split.
        The RAM size picks the split. The flash of a split is only its
        zero-wait part: the code flash (the board's upload.code_flash_size)
        goes on behind it, slower, and the firmware may use all of it."""
        for mode, split in enumerate(splits or []):
            if not split:
                continue
            flash, ram = split
            if int(ram) != int(ram_size):
                continue
            if int(flash_size) == int(flash) or (
                    code_flash_size and int(flash_size) <= int(code_flash_size)):
                return mode
        return None

    @staticmethod
    def requested_memory_split(value, splits, flash_size=None, ram_size=None,
                               code_flash_size=None, offset=0):
        """board_build.memory_split ("256+64", flash + RAM in KB) as
        (maximum_size, maximum_ram_size) in bytes. flash_size and ram_size are
        the project's own board_upload.maximum_size / maximum_ram_size, if
        set: the flash size wins, up to the whole code flash; the RAM size
        must be the split's. offset is where the firmware starts in flash
        (behind a bootloader). Raises ValueError."""
        name = "board_build.memory_split = %s" % value
        if not splits:
            raise ValueError("%s: the chip has no configurable flash/RAM split" % name)
        # each split once (the CH32V20x's modes 2 and 3 are the same)
        choices = ", ".join(dict.fromkeys(
            "%d+%d" % (s[0] // 1024, s[1] // 1024) for s in splits if s))
        m = re.match(r"(\d+)\s*\+\s*(\d+)$", str(value).strip())
        split = [int(m.group(1)) * 1024, int(m.group(2)) * 1024] if m else None
        if not split or split not in [list(s) for s in splits if s]:
            raise ValueError("%s: use one of the chip's splits: %s (flash + RAM in KB)" % (name, choices))
        flash, ram = split
        if ram_size is not None and int(ram_size) != ram:
            raise ValueError("%s has %d bytes of RAM, but board_upload.maximum_ram_size = %s; "
                             "remove one of them" % (name, ram, ram_size))
        if flash_size is None:
            return flash - offset, ram
        limit = max(flash, int(code_flash_size or 0)) - offset
        if int(flash_size) > limit:
            raise ValueError("board_upload.maximum_size = %s is more than the %d bytes of the "
                             "chip's code flash" % (flash_size, limit))
        return int(flash_size), ram

    @staticmethod
    def _run_tool(cmd):
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            lines = (result.stderr or result.stdout).strip().splitlines() or [""]
            # clap puts the reason first ("error: ..."), then usage hints
            errors = [l for l in lines if l.lower().startswith("error:")]
            raise RuntimeError("%s failed: %s" % (
                " ".join(os.path.basename(c) for c in cmd), (errors or lines)[-1 if not errors else 0]))
        return result.stdout.strip()

    @staticmethod
    def memory_split_tool(tool, package_dir, flags=()):
        """How to read the chip's split mode, set it and reset the chip with
        wlink (WCH-Link), wchisp (bootloader) or minichlink: a tuple of
        read() -> mode, write(mode) and reset() or None. The mode is the
        WCH-Link's (index into memory_splits()); -1 is a split that is
        none of these modes (the 128 KB + 192 KB of newer CH32V30x lots).
        wchisp does not reset: the bootloader is left by the reset at the end
        of the upload, which also makes the new split take effect."""
        run = Ch32vPlatform._run_tool
        if tool == "wlink":
            cmd = [os.path.join(package_dir, "wlink")] + list(flags) + ["-q"]

            def reset_and_halt():
                # The reset loads the new split. The firmware still in flash
                # may have its stack in RAM that is flash now, and crashes in
                # a way that OpenOCD often cannot connect to the chip; so halt
                # it ("reset halt" halts, but does not reset).
                run(cmd + ["reset"])
                run(cmd + ["reset", "halt"])

            return (lambda: int(run(cmd + ["rom-ram-split"]).splitlines()[-1]),
                    lambda mode: run(cmd + ["rom-ram-split", str(mode)]),
                    reset_and_halt)
        if tool == "wchisp":
            cmd = [os.path.join(package_dir, "wchisp")] + list(flags) + ["config", "rom-ram-split"]
            return (lambda: int(run(cmd).splitlines()[-1]),
                    lambda mode: run(cmd + [str(mode)]),
                    None)
        # minichlink has "-S <flash KB> <RAM KB>", but that erases the option
        # bytes and writes back only RDPR and USER: DATA0/1 and WRP0-3 are
        # left erased (0x39 0xe3, not a value/complement pair), which sets
        # OPTERR. Instead, read all 16 option bytes, change USER and write
        # them back with "-w <file> option", which erases and rewrites all of
        # them. "-r + option 16" prints them as hex.
        cmd = [os.path.join(package_dir, "minichlink")] + list(flags)

        def read_option_bytes():
            line = run(cmd + ["-r", "+", "option", "16"]).splitlines()[-1]
            data = bytes(int(b, 16) for b in line.split(":", 1)[1].split())
            if len(data) != 16:
                raise RuntimeError("could not read the option bytes: %s" % line)
            return data

        def mode_of(user):
            code = user >> 5
            return -1 if code == 0b110 else code >> 1

        def write(mode):
            data = bytearray(read_option_bytes())
            data[2] = (data[2] & 0x1F) | 0x20 | (mode << 6)
            data[3] = data[2] ^ 0xFF
            for i in range(4, 16, 2):  # DATA0/1, WRP0-3: keep valid pairs
                if data[i] ^ data[i + 1] != 0xFF:
                    data[i], data[i + 1] = 0xFF, 0x00
            fd, path = tempfile.mkstemp(suffix=".bin")
            try:
                with os.fdopen(fd, "wb") as f:
                    f.write(data)
                run(cmd + ["-w", path, "option"])
            finally:
                os.remove(path)
            if mode_of(read_option_bytes()[2]) != mode:
                raise RuntimeError("the option bytes do not hold the new split")

        return (lambda: mode_of(read_option_bytes()[2]), write, lambda: run(cmd + ["-b"]))

    # User option byte settings (board_optionbytes.<name> in platformio.ini),
    # from the "User option bytes" tables of the reference manuals (CH32V003
    # V1.9, CH32V00X V1.6, CH32x103 V2.0, CH32FV2x_V3x V2.5, CH32V205 V1.3,
    # CH32V407 V1.3, CH32H417 V1.5, CH32X035 V2.0, CH32X315 V1.2, CH32L103 V1.6, CH641 V1.4, CH643 V2.0) and the
    # names of WCH's SDK (OB_IWDG_SW, OB_RST_NoEN, ...): name -> (mask in the
    # USER byte, {value: bits}). The code flash/SRAM split
    # of the CH32V20x/V30x/V4x7 is not one of them: uploads set it from
    # board_upload.maximum_size / maximum_ram_size.
    OPTION_BYTE_FIELDS = {
        "iwdg": (0x01, {"software": 0x01, "hardware": 0x00}),
        "stop_reset": (0x02, {"no": 0x02, "yes": 0x00}),
        "standby_reset": (0x04, {"no": 0x04, "yes": 0x00}),
        "rst_mode": (0x18, {"reset_128us": 0x00, "reset_1ms": 0x08,
                            "reset_12ms": 0x10, "gpio": 0x18}),
        # CH32X035: the reset pin (PA21/PC3/PB7, by package) on or off
        "rst_mode_x035": (0x18, {"reset": 0x00, "gpio": 0x18}),
        # CH32X315/X305 (RM V1.2): CFGRSTEN, the external reset pin, and
        # START_MODE at bit 4; bits 2:1 are reserved (no Stop/Standby reset)
        "rst_mode_x315": (0x08, {"reset": 0x00, "gpio": 0x08}),
        "start_mode_x315": (0x10, {"user": 0x00, "bootloader": 0x10}),
        "start_mode": (0x20, {"user": 0x00, "bootloader": 0x20}),
        # CH32V103 PORCTR: power-on reset time
        "por_time": (0x20, {"16ms": 0x20, "41ms": 0x00}),
        # CH32H41x: the bootloader's keyless USART download and USBFS download
        "usart_download": (0x80, {"yes": 0x80, "no": 0x00}),
        "usbfs_download": (0x40, {"yes": 0x40, "no": 0x00}),
        # CH32L103 CFGCANM: faster bus-off recovery, or as the CAN protocol says
        "can_busoff": (0x20, {"fast": 0x20, "standard": 0x00}),
    }

    @staticmethod
    def option_byte_fields(series):
        """The USER settings of a series (board build.series), or None if the
        platform cannot write its option bytes (the CH5xx keep their
        configuration elsewhere)"""
        series = (series or "").lower()
        # USER bit 1 is reserved on the CH32V003 and CH32V00x (no Stop mode reset)
        if series in ("ch32v003", "ch32v002", "ch32v004", "ch32v005", "ch32v006", "ch32v007",
                      "ch32m007"):
            return ["iwdg", "standby_reset", "rst_mode", "start_mode"]
        if series == "ch32x035":
            return ["iwdg", "stop_reset", "standby_reset", "rst_mode_x035"]
        if series in ("ch32l103", "ch32v205"):
            return ["iwdg", "stop_reset", "standby_reset", "can_busoff"]
        if series == "ch32v103":
            return ["iwdg", "stop_reset", "standby_reset", "por_time"]
        if series in ("ch32v203", "ch32v208", "ch32v303", "ch32v305", "ch32v307", "ch32v4x7"):
            return ["iwdg", "stop_reset", "standby_reset"]
        if series == "ch32h417":
            return ["iwdg", "usart_download", "usbfs_download"]
        if series == "ch32x3x5":
            return ["iwdg", "rst_mode_x315", "start_mode_x315", "usart_download", "usbfs_download"]
        # CH641 (RM V1.4): no IWDG_SW, USER[1:0] reserved; PA6 as NRST
        if series.startswith("ch641"):
            return ["standby_reset", "rst_mode", "start_mode"]
        # CH643 (RM V2.0): as the CH32X035, PC20 as reset pin
        if series.startswith("ch643"):
            return ["iwdg", "stop_reset", "standby_reset", "rst_mode_x035"]
        return None

    @staticmethod
    def option_byte_split_bits(series):
        """USER bits that a raw board_optionbytes.user does not change: the
        code flash/SRAM split, and reserved bits that must keep their value"""
        series = (series or "").lower()
        if series in ("ch32v203", "ch32v208", "ch32v303", "ch32v305", "ch32v307"):
            return 0xE0
        if series == "ch32v4x7":
            return 0x40  # RAM_CODE_MOD
        if series.startswith("ch641"):
            return 0xC3  # reserved; 7:6 must stay 1
        return 0x00

    @staticmethod
    def requested_option_bytes(series, settings):
        """From the board_optionbytes.* settings ({name: value}): the USER bits
        to change as (mask, bits), and DATA0 / DATA1 or None. Raises
        ValueError for unknown names or values. A raw "user" value sets all
        bits, except the code flash/SRAM split on chips with one."""
        fields = Ch32vPlatform.option_byte_fields(series)
        if fields is None:
            raise ValueError("setting the option bytes is not supported for the %s series" % series)
        mask, bits, data = 0, 0, {}

        def number(name, value):
            try:
                n = int(str(value), 0)
            except ValueError:
                n = -1
            if not 0 <= n <= 0xFF:
                raise ValueError("board_optionbytes.%s = %s is not a byte (0 to 0xFF)" % (name, value))
            return n

        for name, value in settings.items():
            value = str(value).strip().lower()
            # several chips share a setting name with different bits
            name = next((f for f in fields if Ch32vPlatform._public_name(f) == name), name)
            if name in ("data0", "data1"):
                data[name] = number(name, value)
            elif name == "user":
                keep = Ch32vPlatform.option_byte_split_bits(series)
                mask, bits = mask | (0xFF & ~keep), (bits & keep) | (number(name, value) & ~keep)
            elif name in fields:
                field_mask, values = Ch32vPlatform.OPTION_BYTE_FIELDS[name]
                if value not in values:
                    raise ValueError("board_optionbytes.%s = %s: use one of %s" % (
                        Ch32vPlatform._public_name(name), value, ", ".join(values)))
                mask, bits = mask | field_mask, (bits & ~field_mask) | values[value]
            else:
                raise ValueError("unknown setting board_optionbytes.%s; the %s series has %s" % (
                    name, series, ", ".join(
                        [Ch32vPlatform._public_name(f) for f in fields] + ["user", "data0", "data1"])))
        return mask, bits, data.get("data0"), data.get("data1")

    @staticmethod
    def _public_name(field):
        """The board_optionbytes name of a field: rst_mode_x035 -> rst_mode"""
        return re.sub(r"_(x\d+|ch\d+x?)$", "", field)

    # CH5xx: no option bytes, but a user configuration word (USER_CFG, the
    # third u32 of the config registers wchisp reads and writes through the
    # bootloader). From the datasheets' "user non-volatile configuration
    # information" tables (CH585/CH584 V1.6, CH583/CH582/CH581 V1.8,
    # CH592/CH591 V1.7, CH573/CH571 V1.12, CH572/CH570 V1.1, CH569/CH565):
    # the CH58x, CH59x and CH571/CH573 have the bits of the CH585 without the
    # watchdog (bit 5 reserved). name -> (mask in USER_CFG, {value: bits})
    CH5XX_CONFIG_FIELDS = {
        "rst_mode": (0x08, {"reset": 0x08, "gpio": 0x00}),
        "debug": (0x10, {"yes": 0x10, "no": 0x00}),
        "iwdg": (0x20, {"software": 0x00, "hardware": 0x20}),
        "bootloader": (0x40, {"yes": 0x40, "no": 0x00}),
        "read_protection": (0x80, {"no": 0x80, "yes": 0x00}),
        # CH570/CH572: the reset pin is PA7 or PA8; readout is allowed only
        # with CFG_ROM_READ = 0x3A, which also gates the 2-wire debug
        "rst_pin_ch572": (0x10, {"pa7": 0x10, "pa8": 0x00}),
        "read_protection_ch572": (0x00FF0000, {"no": 0x003A0000, "yes": 0x00FF0000}),
        # CH565/CH569 (datasheet table 2-2): reset pin PB15 at bit 4, debug at
        # bit 5 (only usable with the reset pin off), the RAMX/zero-wait ROM
        # split in USER_MEM and the reset on a core LOCKUP
        "rst_mode_ch56x": (0x10, {"reset": 0x10, "gpio": 0x00}),
        "debug_ch56x": (0x20, {"yes": 0x20, "no": 0x00}),
        "lockup_reset_ch56x": (0x20000000, {"yes": 0x20000000, "no": 0x00}),
        "ramx_ch56x": (0xC0000000, {"32k": 0x00000000, "64k": 0x40000000, "96k": 0x80000000}),
    }

    @staticmethod
    def ch5xx_config_fields(series):
        """The USER_CFG settings of a CH5xx series, or None"""
        series = (series or "").lower()
        if series == "ch585":
            return ["rst_mode", "debug", "iwdg", "bootloader", "read_protection"]
        if series in ("ch58x", "ch59x", "ch57x"):
            return ["rst_mode", "debug", "bootloader", "read_protection"]
        if series == "ch572":
            return ["rst_mode", "rst_pin_ch572", "iwdg", "bootloader", "read_protection_ch572"]
        if series == "ch56x":
            return ["rst_mode_ch56x", "debug_ch56x", "bootloader", "read_protection",
                    "lockup_reset_ch56x", "ramx_ch56x"]
        return None

    @staticmethod
    def check_ch5xx_config(series, user_cfg):
        """A warning for a USER_CFG the chip cannot use as intended, or None"""
        if (series or "").lower() == "ch56x" and user_cfg & 0x30 == 0x30:
            return ("on the CH565/CH569 the debug interface does not work while the reset pin is "
                    "on; set board_optionbytes.rst_mode = gpio as well")
        return None

    @staticmethod
    def requested_ch5xx_config(series, settings):
        """From the board_optionbytes.* settings: the USER_CFG bits to change
        as (mask, bits). Raises ValueError for unknown names or values."""
        fields = Ch32vPlatform.ch5xx_config_fields(series)
        if fields is None:
            raise ValueError("the %s series has no configuration the platform can set" % series)
        mask = bits = 0
        for name, value in settings.items():
            value = str(value).strip().lower()
            field = next((f for f in fields if Ch32vPlatform._public_name(f) == name), None)
            if field is None:
                raise ValueError("unknown setting board_optionbytes.%s; the %s series has %s" % (
                    name, series, ", ".join(Ch32vPlatform._public_name(f) for f in fields)))
            field_mask, values = Ch32vPlatform.CH5XX_CONFIG_FIELDS[field]
            if value not in values:
                raise ValueError("board_optionbytes.%s = %s: use one of %s" % (
                    name, value, ", ".join(values)))
            mask, bits = mask | field_mask, (bits & ~field_mask) | values[value]
        return mask, bits

    @staticmethod
    def describe_ch5xx_config(series, user_cfg):
        """The settings of a USER_CFG word, as "name = value" strings"""
        out = []
        for field in Ch32vPlatform.ch5xx_config_fields(series) or []:
            field_mask, values = Ch32vPlatform.CH5XX_CONFIG_FIELDS[field]
            value = next((v for v, b in values.items() if b == user_cfg & field_mask), None)
            if value is None:
                # CH572: any CFG_ROM_READ but 0x3A protects; CH56x: USER_MEM 11b is 96 KB
                value = {"read_protection_ch572": "yes", "ramx_ch56x": "96k"}.get(field, "?")
            out.append("%s = %s" % (Ch32vPlatform._public_name(field), value))
        return out

    @staticmethod
    def ch5xx_config_tool(package_dir, flags=()):
        """Read and write the CH5xx config registers with wchisp through the
        bootloader: a tuple of read() -> bytes (the 12 bytes of RESERVED,
        WPROTECT, USER_CFG) and write(bytes), which also resets the chip so
        that it leaves the bootloader and loads them."""
        run = Ch32vPlatform._run_tool
        cmd = [os.path.join(package_dir, "wchisp")] + list(flags)

        def read():
            out = run(cmd + ["config", "info"])
            m = re.search(r"Current config registers: ([0-9a-fA-F]+)", out)
            if not m or len(m.group(1)) < 24:
                raise RuntimeError("could not read the config registers: %s" % out.strip())
            return bytes.fromhex(m.group(1)[:24])

        def write(raw):
            try:
                run(cmd + ["config", "set", raw.hex()])
            except RuntimeError as e:
                if "not yet implemented" in str(e) or "unimplemented" in str(e):
                    raise RuntimeError("this tool-wchisp cannot set the config registers; "
                                       "update the platform packages (pio pkg update)")
                raise
            run(cmd + ["reset"])

        return read, write

    @staticmethod
    def describe_user_byte(series, user):
        """The settings of a USER byte, as "name = value" strings"""
        out = []
        for name in Ch32vPlatform.option_byte_fields(series) or []:
            field_mask, values = Ch32vPlatform.OPTION_BYTE_FIELDS[name]
            value = next((v for v, b in values.items() if b == user & field_mask), "?")
            out.append("%s = %s" % (Ch32vPlatform._public_name(name), value))
        return out

    @staticmethod
    def option_bytes_tool(tool, package_dir, flags=()):
        """Read and write USER, DATA0 and DATA1 with wlink (WCH-Link) or
        minichlink: a tuple of read() -> (rdpr, user, data0, data1) and
        write(user, data0, data1), which also resets the chip so that it
        loads them."""
        run = Ch32vPlatform._run_tool
        if tool == "wlink":
            cmd = [os.path.join(package_dir, "wlink")] + list(flags) + ["-q", "option-bytes"]

            def read():
                try:
                    out = run(cmd)
                except RuntimeError as e:
                    if "unrecognized subcommand" in str(e):
                        raise RuntimeError(
                            "this tool-wlink has no option-bytes command; update the "
                            "platform packages (pio pkg update)")
                    raise
                m = re.search(r"RDPR 0x(\w+) USER 0x(\w+) DATA0 0x(\w+) DATA1 0x(\w+)", out)
                if not m:
                    raise RuntimeError("could not read the option bytes: %s" % out.strip())
                return tuple(int(x, 16) for x in m.groups())

            def write(user, data0, data1):
                run(cmd + ["--user", "0x%02X" % user, "--data0", "0x%02X" % data0,
                           "--data1", "0x%02X" % data1])
            return read, write
        if tool == "minichlink":
            # like the split: read all 16 bytes, write them back with "-w <file> option"
            cmd = [os.path.join(package_dir, "minichlink")] + list(flags)

            def read_all():
                line = run(cmd + ["-r", "+", "option", "16"]).splitlines()[-1]
                data = bytes(int(b, 16) for b in line.split(":", 1)[1].split())
                if len(data) != 16:
                    raise RuntimeError("could not read the option bytes: %s" % line)
                return data

            def read():
                data = read_all()
                return data[0], data[2], data[4], data[6]

            def write(user, data0, data1):
                data = bytearray(read_all())
                for i, value in ((2, user), (4, data0), (6, data1)):
                    data[i], data[i + 1] = value, value ^ 0xFF
                for i in range(8, 16, 2):  # WRP0-3: keep valid pairs
                    if data[i] ^ data[i + 1] != 0xFF:
                        data[i], data[i + 1] = 0xFF, 0x00
                fd, path = tempfile.mkstemp(suffix=".bin")
                try:
                    with os.fdopen(fd, "wb") as f:
                        f.write(data)
                    run(cmd + ["-w", path, "option"])
                finally:
                    os.remove(path)
                run(cmd + ["-b"])
                if read()[1:] != (user, data0, data1):
                    raise RuntimeError("the option bytes do not hold the new values")
            return read, write
        raise ValueError("setting the option bytes is not supported with %s" % tool)

    @staticmethod
    def set_memory_split(tool, mode, splits):
        """Set the chip's flash/RAM split if it differs, with a tool from
        memory_split_tool(), and reset the chip so that the new split takes
        effect (the flash controller loads it at reset; OpenOCD reads the
        flash size when it starts). Returns a message, or None if the split
        was right."""
        read, write, reset = tool
        current = read()
        # On chips where modes 2 and 3 are the same split (CH32V20x), either is right.
        if current == mode or (0 <= current < len(splits) and splits[current] == splits[mode]):
            return None
        write(mode)
        if reset:
            reset()

        def describe(m):
            if 0 <= m < len(splits) and splits[m]:
                return "%d KB flash + %d KB RAM" % (splits[m][0] // 1024, splits[m][1] // 1024)
            return "128 KB flash + 192 KB RAM" if m == -1 else "mode %d" % m
        return "Changed the chip's flash/RAM split from %s to %s" % (describe(current), describe(mode))

    def _configure_debug_memory_split(self, debug_config):
        """As before an upload (builder/main.py): set the chip's flash/RAM
        split that the firmware is linked for. GDB loads the firmware itself,
        so the upload's check does not run for debug sessions. Only with WCH's
        OpenOCD, before it starts; a failure only warns."""
        options = debug_config.env_options
        board_cfg = debug_config.board_config or {}
        splits = Ch32vPlatform.memory_splits(board_cfg)
        if (not splits
                or str(options.get("board_upload.set_memory_split", "yes")).lower() in (
                    "no", "false", "0", "off")
                or "openocd" not in (debug_config.server or {}).get("executable", "")
                or options.get("debug_load_mode") == "manual"):
            return
        flash_size = options.get("board_upload.maximum_size")
        ram_size = options.get("board_upload.maximum_ram_size")
        requested = options.get("board_build.memory_split") or board_cfg.get("build.memory_split", "")
        if requested:
            try:
                flash_size, ram_size = Ch32vPlatform.requested_memory_split(
                    requested, splits, flash_size, ram_size, board_cfg.get("upload.code_flash_size"))
            except ValueError as exc:
                sys.stderr.write("Warning: %s; not changing the chip's split\n" % exc)
                return
        mode = Ch32vPlatform.memory_split_mode(
            splits,
            flash_size or board_cfg.get("upload.maximum_size"),
            ram_size or board_cfg.get("upload.maximum_ram_size"),
            board_cfg.get("upload.code_flash_size"))
        if mode is None:
            sys.stderr.write("Warning: board_upload.maximum_size / maximum_ram_size are not one of "
                             "the chip's flash/RAM splits; not changing the chip's split\n")
            return
        tool = Ch32vPlatform.memory_split_tool("wlink", self.get_package_dir("tool-wlink") or "")
        try:
            message = Ch32vPlatform.set_memory_split(tool, mode, splits)
        except Exception as exc:
            sys.stderr.write("Warning: could not check the chip's flash/RAM split: %s\n" % exc)
            return
        if message:
            print(message)

    def configure_debug_session(self, debug_config):
        # upstream GDB (xPack toolchain) does not know WCH's "xw" disassembler
        # option, and the error would abort the init commands
        options = debug_config.env_options
        board_cfg = debug_config.board_config or {}
        march = options.get("board_build.march") or board_cfg.get("build.march", "")
        mcu = options.get("board_build.mcu") or board_cfg.get("build.mcu", "")
        if Ch32vPlatform.selected_toolchain(
                util.get_systype(), options.get("board_build.toolchain"), march,
                options.get("board_build.gcc_version"), mcu, options.get("framework", [])) == "xpack":
            settings = dict(debug_config.tool_settings)
            settings["init_cmds"] = [
                cmd for cmd in settings.get("init_cmds", []) if cmd != "set disassembler-options xw"]
            debug_config.tool_settings = settings
        # Zephyr's flash at the alias 0x08000000: GDB's "load" only programs it
        # when WCH's OpenOCD knows that address (see builder/main.py)
        zephyr_flash_address = board_cfg.get("build.zephyr.flash_address", "0x00000000")
        if ("zephyr" in options.get("framework", []) and int(zephyr_flash_address, 16) != 0
                and "openocd" in (debug_config.server or {}).get("executable", "")):
            debug_config.server["arguments"].extend(
                ["-c", "wlink_set_address %s" % zephyr_flash_address])
        # The V3F's pio_reset_halt_target runs over the startup's copy of the
        # RAM code, unless debug_init_break is empty
        if not debug_config.init_break:
            settings = dict(debug_config.tool_settings)
            settings["init_cmds"] = [
                "set $pio_skip_startup = 0" if cmd == "set $pio_skip_startup = 1" else cmd
                for cmd in settings.get("init_cmds", [])]
            debug_config.tool_settings = settings
        self._configure_debug_memory_split(debug_config)
        self._configure_debug_rtos(debug_config)
        if debug_config.speed:
            if "openocd" in (debug_config.server or {}).get("executable", ""):
                debug_config.server["arguments"].extend(
                    ["-c", "adapter speed %s" % debug_config.speed]
                )
        # GDB's load only halts the core before WCH's flash driver writes, so
        # a DMA of the old firmware (Ethernet, USB, ...) keeps writing into
        # the SRAM that holds the flash algorithm and its data. "reset halt"
        # resets the peripherals as well (OpenOCD's "program" does "reset
        # init" for the same reason). Not on the dual-core CH32H41x, whose
        # sessions load with the upload tool (preload) anyway.
        server = debug_config.server or {}
        if "openocd" in server.get("executable", "") and "wch-dual-core.cfg" not in server.get("arguments", []):
            server["arguments"].extend([
                "-c", "foreach t [target names] { $t configure -event gdb-flash-erase-start {reset halt} }"])
        # The whole flash for GDB's load and memory map: WCH's OpenOCD sizes
        # the flash bank from the ESIG (160 KB on the CH32V208) or a table
        # (900 KB on the CH32H41x) unless "wch_riscv unfreeze" makes it
        # 2000 KB. It must follow init, so it comes after all the
        # configuration commands, and before GDB connects.
        if (board_cfg.get("debug.openocd_unfreeze", False)
                and "openocd" in (debug_config.server or {}).get("executable", "")):
            debug_config.server["arguments"].extend(
                ["-c", "init", "-c", "wch_riscv unfreeze"])

    @staticmethod
    def _configure_debug_rtos(debug_config):
        """Thread awareness in WCH's OpenOCD: board_debug.rtos selects the RTOS
        ("none" switches it off), FreeRTOS by default with framework =
        freertos. Only for the single core configuration: wch-dual-core.cfg
        creates a target per core."""
        options = debug_config.env_options
        board_cfg = debug_config.board_config or {}
        default = "FreeRTOS" if "freertos" in options.get("framework", []) else "none"
        rtos = str(options.get("board_debug.rtos") or board_cfg.get("debug.rtos", default))
        if (rtos.lower() in ("", "none")
                or "openocd" not in (debug_config.server or {}).get("executable", "")
                or board_cfg.get("debug.openocd_config", "") != "wch-riscv.cfg"):
            return
        debug_config.server["arguments"].extend(
            ["-c", "wch_riscv.cpu.0 configure -rtos %s" % rtos])
        if rtos.lower() == "freertos":
            debug_config.tool_settings = Ch32vPlatform._freertos_debug_settings(
                debug_config.tool_settings)

    @staticmethod
    def _freertos_debug_settings(tool_settings):
        """Work around the older FreeRTOS support of WCH's OpenOCD (upstream
        OpenOCD has fixed both)."""
        settings = dict(tool_settings)
        # After a reset, until the startup code clears the RAM, FreeRTOS's task
        # list holds what the previous firmware left there: with a different
        # firmware, OpenOCD followed garbage pointers, failed to read the task
        # registers, and GDB took all threads (and the program) for exited, so
        # the session could no longer stop. With no current task, OpenOCD shows
        # just the CPU until the scheduler runs.
        init_cmds = []
        for cmd in settings.get("init_cmds", []):
            init_cmds.append(cmd)
            if cmd.strip() == "monitor reset halt":
                init_cmds.extend([
                    "   set var pxCurrentTCB = 0",
                    "   set var uxCurrentNumberOfTasks = 0",
                ])
        settings["init_cmds"] = init_cmds
        # While FreeRTOS has no current task (from the reset until the first
        # xTaskCreate()), WCH's OpenOCD lists a "Current Execution" thread 1
        # but names thread 0 as the current one (qC). GDB then reports a thread
        # "Remote target" that exits at once, and VS Code takes the program for
        # ended: it no longer stops or pauses. So by default the session first
        # stops once the tasks exist; a debug_init_break in platformio.ini
        # still takes precedence.
        settings["init_break"] = "tbreak vTaskStartScheduler"
        return settings

    def generate_sample_code(self, config, environment):
        # Generate sample code for the environment and framework
        frameworks = config.get(f"env:{environment}", "framework", None)
        if frameworks is None or len(frameworks) != 1 or (len(frameworks) == 1 and frameworks[0] == "arduino"):
            raise NotImplementedError()
        
        framework = frameworks[0]
        board = config.get("env:%s" % environment, "board")
        board_config = self.board_config(board)
        mcu = str(board_config.get("build.mcu", "")).lower()
        series = str(board_config.get("build.series", "")).lower()
        src_dir = config.get("platformio", "src_dir")
        
        # Generate code using the dedicated generator
        generator = self.SampleCodeGenerator()
        files = generator.generate_for_framework(framework, mcu, series)
        
        # Write generated files
        return generator.write_files(src_dir, files)
    
    # Nested code generation classes
    class ChipSeriesInfo:
        # Detects and stores chip series characteristics
        
        def __init__(self, mcu: str, series: str = ""):
            self.mcu = mcu.lower()
            self.series = series.lower()
            self.is_l10x = self.mcu.startswith("ch32l1")
            self.is_v00xx = self.mcu.startswith("ch32m0") or (
                self.mcu.startswith("ch32v00") and not self.mcu.startswith("ch32v003")
            )
            self.is_v4x7 = self.mcu.startswith("ch32v407") or self.mcu.startswith("ch32v467")
            self.is_x3x5 = self.mcu.startswith("ch32x315") or self.mcu.startswith("ch32x305")
            self.is_ch6x = self.mcu.startswith("ch6")
            self.is_ch5x = self.mcu.startswith("ch5")
            self.is_ch56x = self.series == "ch56x"
            self.is_ch570_ch572 = self.series == "ch572"
            self.is_ch571_ch573 = self.series == "ch57x"
            self.is_ch585_ch584 = self.series == "ch585"
    
    class NoneOSCodeGenerator:
        # Generates NoneOS SDK sample code
        
        @staticmethod
        def get_gpio_config(chip_info) -> dict:
            # Returns GPIO config for the chip series
            if chip_info.is_ch6x:
                return {
                    "port": "GPIOA",
                    "pin": "GPIO_Pin_0",
                    "clock_enable": "RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA, ENABLE)",
                    "speed": "GPIO_Speed_50MHz"
                }
            else:
                return {
                    "port": "GPIOC",
                    "pin": "GPIO_Pin_1",
                    "clock_enable": (
                        "RCC_PB2PeriphClockCmd(RCC_PB2Periph_GPIOC, ENABLE)"
                        if chip_info.is_l10x or chip_info.is_v00xx or chip_info.is_v4x7
                        else "RCC_HB2PeriphClockCmd(RCC_HB2Periph_GPIOC, ENABLE)"
                        if chip_info.is_x3x5
                        else "RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOC, ENABLE)"
                    ),
                    "speed": (
                        "GPIO_Speed_High" if chip_info.is_v4x7 or chip_info.is_x3x5
                        else "GPIO_Speed_30MHz" if chip_info.is_v00xx
                        else "GPIO_Speed_50MHz"
                    )
                }
        
        @staticmethod
        def generate_standard_ch_code(chip_info, header: str) -> str:
            # Generates standard CH32V main code (non-CH5x)
            gpio_cfg = Ch32vPlatform.NoneOSCodeGenerator.get_gpio_config(chip_info)
            
            return f"""
#include <{header}>
#include <debug.h>

#define BLINKY_GPIO_PORT {gpio_cfg['port']}
#define BLINKY_GPIO_PIN {gpio_cfg['pin']}
#define BLINKY_CLOCK_ENABLE {gpio_cfg['clock_enable']}

void NMI_Handler(void) __attribute__((interrupt("WCH-Interrupt-fast")));
void HardFault_Handler(void) __attribute__((interrupt("WCH-Interrupt-fast")));

int main(void) {{
    SystemCoreClockUpdate();
    Delay_Init();

    GPIO_InitTypeDef GPIO_InitStructure = {{0}};
    BLINKY_CLOCK_ENABLE;
    GPIO_InitStructure.GPIO_Pin = BLINKY_GPIO_PIN;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_Out_PP;
    GPIO_InitStructure.GPIO_Speed = {gpio_cfg['speed']};
    GPIO_Init(BLINKY_GPIO_PORT, &GPIO_InitStructure);

    uint8_t ledState = 0;
    while (1) {{
        GPIO_WriteBit(BLINKY_GPIO_PORT, BLINKY_GPIO_PIN, ledState);
        ledState ^= 1;
        Delay_Ms(1000);
    }}
    return 0;
}}

void NMI_Handler(void) {{}}
void HardFault_Handler(void)
{{
    while (1)
    {{
    }}
}}
            """
        
        @staticmethod
        def generate_ch5x_code(chip_info, header: str) -> str:
            # Generates CH5x specific main code with proper differentiation
            if chip_info.is_ch56x:
                # CH56x uses different initialization
                init_code = "SystemInit(FREQ_SYS);\n    Delay_Init(FREQ_SYS);"
                gpio_modecfg = "GPIO_Slowascent_PP_16mA"
            elif chip_info.is_ch570_ch572:
                # CH570/CH572 use HSE+PLL clock
                init_code = "SetSysClock(CLK_SOURCE_HSE_PLL_60MHz);"
                gpio_modecfg = "GPIO_ModeOut_PP_20mA"
            elif chip_info.is_ch585_ch584:
                init_code = "SetSysClock(CLK_SOURCE_HSI_PLL_78MHz);"
                gpio_modecfg = "GPIO_ModeOut_PP_20mA"
            else:
                # CH571/CH573/CH58x/CH59x use PLL clock (without HSE prefix)
                init_code = "SetSysClock(CLK_SOURCE_PLL_60MHz);"
                gpio_modecfg = "GPIO_ModeOut_PP_20mA"
            
            return f"""
#include <{header}>
#define BLINKY_GPIO_PIN  GPIO_Pin_8

int main(void)
{{
    {init_code}
    GPIOA_SetBits(BLINKY_GPIO_PIN);
    GPIOA_ModeCfg(BLINKY_GPIO_PIN, {gpio_modecfg});
    while(1) {{
        DelayMs(1000);
        GPIOA_InverseBits(BLINKY_GPIO_PIN);
    }}
}}
            """
        
        @staticmethod
        def generate(chip_info, header: str) -> str:
            # Generates appropriate main code for the chip series
            if chip_info.is_ch5x:
                return Ch32vPlatform.NoneOSCodeGenerator.generate_ch5x_code(chip_info, header)
            else:
                return Ch32vPlatform.NoneOSCodeGenerator.generate_standard_ch_code(chip_info, header)
    
    class FreeRTOSCodeGenerator:
        # Generates FreeRTOS sample code
        
        @staticmethod
        def generate(chip_info) -> tuple[str, str]:
            # Returns (main_code, freertos_config)
            if chip_info.is_ch5x or chip_info.is_ch6x:
                main_code = Ch32vPlatform.FreeRTOSCodeGenerator.generate_minimal_code(chip_info)
                freertos_config = Ch32vPlatform.FreeRTOSCodeGenerator.get_freertos_config_ch5x(chip_info)
            else:
                main_code = Ch32vPlatform.FreeRTOSCodeGenerator.generate_standard_code()
                freertos_config = Ch32vPlatform.FreeRTOSCodeGenerator.get_freertos_config()
            
            return main_code, freertos_config
        
        @staticmethod
        def generate_standard_code() -> str:
            # FreeRTOS code for standard chips (non-CH5x/CH6x)
            return """
#include "debug.h"
#include "FreeRTOS.h"
#include "task.h"

#if defined(__riscv_32e)
#define EXAMPLE_STACK_SIZE 160 /* CH32V00X: 4 to 8 KB RAM */
#else
#define EXAMPLE_STACK_SIZE 256
#endif

TaskHandle_t example_task_handle;
void example_task(void *pvParameters)
{
    while (1)
    {
        printf("Hello FreeRTOS!\\n");
        vTaskDelay(250);
    }
}

int main(void)
{
    SystemCoreClockUpdate();
    Delay_Init();
    USART_Printf_Init(115200);
    xTaskCreate((TaskFunction_t)example_task,
        (const char *)"example",
        (uint16_t)EXAMPLE_STACK_SIZE,
        (void *)NULL,
        (UBaseType_t)5,
        (TaskHandle_t *)&example_task_handle);
    vTaskStartScheduler();
    while (1)
    {
        printf("shouldn't run at here!!\\n");
    }
}
            """
        
        @staticmethod
        def generate_minimal_code(chip_info=None) -> str:
            # Minimal FreeRTOS code for CH5x/CH6x chips
            if chip_info and (chip_info.is_ch5x or chip_info.is_ch6x):
                # CH5x/CH6x minimal code without debug.h
                return """
#include "FreeRTOS.h"
#include "task.h"

int main(void)
{
    vTaskStartScheduler();
}
            """
            else:
                # Default minimal code (shouldn't be reached in practice)
                return """
#include "debug.h"
#include "FreeRTOS.h"
#include "task.h"

int main(void)
{
    SystemCoreClockUpdate();
    Delay_Init();
    USART_Printf_Init(115200);
    vTaskStartScheduler();
}
            """
        
        @staticmethod
        def get_freertos_config() -> str:
            # FreeRTOS configuration header content
            return """
#ifndef FREERTOS_CONFIG_H
#define FREERTOS_CONFIG_H

/*-----------------------------------------------------------
 * Application specific definitions.
 *
 * These definitions should be adjusted for your particular hardware and
 * application requirements.
 *
 * THESE PARAMETERS ARE DESCRIBED WITHIN THE 'CONFIGURATION' SECTION OF THE
 * FreeRTOS API DOCUMENTATION AVAILABLE ON THE FreeRTOS.org WEB SITE.
 *
 * See http://www.freertos.org/a00110.html.
 *----------------------------------------------------------*/

/* See https://www.freertos.org/Using-FreeRTOS-on-RISC-V.html */

#include <debug.h>
/* don't have MTIME */
#define configMTIME_BASE_ADDRESS     ( 0 )
#define configMTIMECMP_BASE_ADDRESS  ( 0 )

#define configUSE_PREEMPTION            1
#define configUSE_IDLE_HOOK             0
#define configUSE_TICK_HOOK             0
#if defined(CH32X3X5)
/* SysTick counts HCLK, which is half the core clock at 480 MHz */
#define configCPU_CLOCK_HZ              HCLKClock
#else
#define configCPU_CLOCK_HZ              SystemCoreClock
#endif
#define configTICK_RATE_HZ              ( ( TickType_t ) 500 )
#define configMAX_PRIORITIES            ( 15 )
#if defined(__riscv_32e)
/* CH32V00X: 4 to 8 KB RAM */
#define configMINIMAL_STACK_SIZE        ( ( unsigned short ) 80 )
#define configTOTAL_HEAP_SIZE           ( ( size_t ) ( 2 * 1024 ) )
#else
#define configMINIMAL_STACK_SIZE        ( ( unsigned short ) 256 ) /* Can be as low as 60 but some of the demo tasks that use this constant require it to be higher. */
#define configTOTAL_HEAP_SIZE           ( ( size_t ) ( 12 * 1024 ) )
#endif
#define configMAX_TASK_NAME_LEN         ( 16 )
#define configUSE_TRACE_FACILITY        0
#define configUSE_16_BIT_TICKS          0
#define configIDLE_SHOULD_YIELD         0
#define configUSE_MUTEXES               1
#define configQUEUE_REGISTRY_SIZE       8
#define configCHECK_FOR_STACK_OVERFLOW  0
#define configUSE_RECURSIVE_MUTEXES     1
#define configUSE_MALLOC_FAILED_HOOK    0
#define configUSE_APPLICATION_TASK_TAG  0
#define configUSE_COUNTING_SEMAPHORES   1
#define configGENERATE_RUN_TIME_STATS   0
#define configUSE_PORT_OPTIMISED_TASK_SELECTION 0

/* Co-routine definitions. */
#define configUSE_CO_ROUTINES             0
#define configMAX_CO_ROUTINE_PRIORITIES   ( 2 )

/* Software timer definitions. */
#define configUSE_TIMERS                1
#define configTIMER_TASK_PRIORITY       ( configMAX_PRIORITIES - 1 )
#define configTIMER_QUEUE_LENGTH        4
#define configTIMER_TASK_STACK_DEPTH    ( configMINIMAL_STACK_SIZE )



/* Set the following definitions to 1 to include the API function, or zero
to exclude the API function. */
#define INCLUDE_vTaskPrioritySet           1
#define INCLUDE_uxTaskPriorityGet          1
#define INCLUDE_vTaskDelete                1
#define INCLUDE_vTaskCleanUpResources      1
#define INCLUDE_vTaskSuspend               1
#define INCLUDE_vTaskDelayUntil            1
#define INCLUDE_vTaskDelay                 1
#define INCLUDE_eTaskGetState              1
#define INCLUDE_xTimerPendFunctionCall     1
#define INCLUDE_xTaskAbortDelay            1
#define INCLUDE_xTaskGetHandle             1
#define INCLUDE_xSemaphoreGetMutexHolder   1


/* Normal assert() semantics without relying on the provision of an assert.h
header file. */
#define configASSERT( x ) if( ( x ) == 0 ) { taskDISABLE_INTERRUPTS(); printf("err at line %d of file \\"%s\\". \\r\\n ",__LINE__,__FILE__); while(1); }

/* Map to the platform printf function. */
#define configPRINT_STRING( pcString )  printf( pcString )


#endif /* FREERTOS_CONFIG_H */
            """
        
        @staticmethod
        def get_freertos_config_ch5x(chip_info) -> str:
            # FreeRTOS configuration for CH5x series (no debug.h available)
            # Determine which header to include based on chip series
            if chip_info.is_ch56x:
                include_header = '#include "CH56x_common.h"'
            elif chip_info.series == "ch572":
                include_header = '#include "CH57x_common.h"'
            elif chip_info.series == "ch57x":
                include_header = '#include "CH57x_common.h"'
            elif chip_info.series == "ch58x" or chip_info.is_ch585_ch584:
                include_header = '#include "CH58x_common.h"'
            elif chip_info.series == "ch59x":
                include_header = '#include "CH59x_common.h"'
            else:
                include_header = '#include "CH57x_common.h"'  # default fallback
            
            return f"""
#ifndef FREERTOS_CONFIG_H
#define FREERTOS_CONFIG_H

{include_header}
#include <stdio.h>

/*-----------------------------------------------------------
 * Application specific definitions.
 *
 * These definitions should be adjusted for your particular hardware and
 * application requirements.
 *
 * THESE PARAMETERS ARE DESCRIBED WITHIN THE 'CONFIGURATION' SECTION OF THE
 * FreeRTOS API DOCUMENTATION AVAILABLE ON THE FreeRTOS.org WEB SITE.
 *
 * See http://www.freertos.org/a00110.html.
 *----------------------------------------------------------*/

/* See https://www.freertos.org/Using-FreeRTOS-on-RISC-V.html */

/* don't have MTIME */
#define configMTIME_BASE_ADDRESS         ( 0 )
#define configMTIMECMP_BASE_ADDRESS      ( 0 )

#define configUSE_PREEMPTION                    1
#define configUSE_TIME_SLICING                  0
#define configUSE_IDLE_HOOK                     0
#define configUSE_TICK_HOOK                     0
#define configCPU_CLOCK_HZ                      FREQ_SYS
#define configTICK_RATE_HZ                      ( ( TickType_t ) 500 )
#define configMAX_PRIORITIES                    ( 15 )
#define configMINIMAL_STACK_SIZE                ( ( unsigned short ) 128 )
#define configTOTAL_HEAP_SIZE                   ( ( size_t ) ( 12 * 1024 ) )
#define configMAX_TASK_NAME_LEN                 ( 16 )
#define configUSE_TRACE_FACILITY                0
#define configUSE_16_BIT_TICKS                  0
#define configIDLE_SHOULD_YIELD                 0
#define configUSE_MUTEXES                       1
#define configQUEUE_REGISTRY_SIZE               8
#define configCHECK_FOR_STACK_OVERFLOW          0
#define configUSE_RECURSIVE_MUTEXES             1
#define configUSE_MALLOC_FAILED_HOOK            0
#define configUSE_APPLICATION_TASK_TAG          0
#define configUSE_COUNTING_SEMAPHORES           1
#define configGENERATE_RUN_TIME_STATS           0
#define configUSE_PORT_OPTIMISED_TASK_SELECTION 0

/* Co-routine definitions. */
#define configUSE_CO_ROUTINES             0
#define configMAX_CO_ROUTINE_PRIORITIES   ( 2 )

/* Software timer definitions. */
#define configUSE_TIMERS                1
#define configTIMER_TASK_PRIORITY       ( configMAX_PRIORITIES - 1 )
#define configTIMER_QUEUE_LENGTH        4
#define configTIMER_TASK_STACK_DEPTH    ( configMINIMAL_STACK_SIZE )

/* Set the following definitions to 1 to include the API function, or zero
to exclude the API function. */
#define INCLUDE_vTaskPrioritySet           1
#define INCLUDE_uxTaskPriorityGet          1
#define INCLUDE_vTaskDelete                1
#define INCLUDE_vTaskCleanUpResources      1
#define INCLUDE_vTaskSuspend               1
#define INCLUDE_vTaskDelayUntil            1
#define INCLUDE_vTaskDelay                 1
#define INCLUDE_eTaskGetState              1
#define INCLUDE_xTimerPendFunctionCall     1
#define INCLUDE_xTaskAbortDelay            1
#define INCLUDE_xTaskGetHandle             1
#define INCLUDE_xSemaphoreGetMutexHolder   1

/* Normal assert() semantics without relying on the provision of an assert.h
header file. */
#define configASSERT( x ) if( ( x ) == 0 ) {{ taskDISABLE_INTERRUPTS(); printf("err at line %d of file \\"%s\\". \\r\\n ",__LINE__,__FILE__); while(1); }}

/* Map to the platform printf function. */
#define configPRINT_STRING( pcString )  printf( pcString )

#endif /* FREERTOS_CONFIG_H */
            """
          
    class SampleCodeGenerator:
        # Main entry point for sample code generation
        
        def generate_for_framework(self, framework: str, mcu: str, series: str = "") -> dict[str, str]:
            # Generates sample code for the framework
            chip_info = Ch32vPlatform.ChipSeriesInfo(mcu, series)
            
            if framework == "noneos-sdk":
                return self._generate_noneos(chip_info)
            elif framework == "freertos":
                return self._generate_freertos(chip_info)
            else:
                raise NotImplementedError(
                    f"Sample code generation is not implemented for the '{framework}' framework"
                )
        
        def _generate_noneos(self, chip_info) -> dict[str, str]:
            # Generates NoneOS SDK sample code
            header = self._get_noneos_header_for_mcu(chip_info)
            if header is None:
                raise NotImplementedError(
                    "Cannot determine NoneOS SDK header for the selected board"
                )
            
            main_code = Ch32vPlatform.NoneOSCodeGenerator.generate(chip_info, header)
            return {"main.c": main_code}
        
        def _generate_freertos(self, chip_info) -> dict[str, str]:
            # Generates FreeRTOS sample code
            main_code, freertos_config = Ch32vPlatform.FreeRTOSCodeGenerator.generate(chip_info)
            return {
                "main.c": main_code,
                "FreeRTOSConfig.h": freertos_config
            }
        
        @staticmethod
        def _get_noneos_header_for_mcu(chip_info) -> str:
            # Determines the NoneOS SDK header file based on MCU and series
            mcu = chip_info.mcu
            series = chip_info.series
            
            if mcu.startswith("ch32v00") or mcu.startswith("ch32m0"):
                if mcu.startswith("ch32v003"):
                    return "ch32v00x.h"
                else:
                    return "ch32v00X.h"
            elif mcu.startswith("ch32v10"):
                return "ch32v10x.h"
            elif mcu.startswith("ch32v20"):
                return "ch32v20x.h"
            elif mcu.startswith("ch32v30"):
                return "ch32v30x.h"
            elif mcu.startswith("ch32v407"):
                return "ch32v4x7.h"
            elif mcu.startswith("ch32v467"):
                return "ch32v4x7.h"
            elif mcu.startswith("ch32x315"):
                return "ch32x3x5.h"
            elif mcu.startswith("ch32x305"):
                return "ch32x3x5.h"
            elif mcu.startswith("ch32l1"):
                return "ch32l103.h"
            elif mcu.startswith("ch32x0"):
                return "ch32x035.h"
            elif mcu.startswith("ch641"):
                return "ch641.h"
            elif mcu.startswith("ch643"):
                return "ch643.h"
            elif mcu.startswith("ch5"):
                # For CH5x, use the series info to get correct header
                if series == "ch56x":
                    return "CH56x_common.h"
                elif series == "ch572":
                    return "CH57x_common.h"
                elif series == "ch57x":
                    return "CH57x_common.h"
                elif series == "ch58x" or series == "ch585":
                    return "CH58x_common.h"
                elif series == "ch59x":
                    return "CH59x_common.h"
                else:
                    # Fallback: construct from series
                    return series.upper() + "_common.h" if series else None
            return None
        
        def write_files(self, src_dir: str, files: dict[str, str]) -> bool:
            # Create source directory if needed
            if not os.path.isdir(src_dir):
                os.makedirs(src_dir)
            
            # Write all files
            for filename, content in files.items():
                file_path = os.path.join(src_dir, filename)
                with open(file_path, mode="w", encoding="utf8") as fp:
                    fp.write(content.strip())
            
            return True
