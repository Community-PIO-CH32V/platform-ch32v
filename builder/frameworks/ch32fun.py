from os.path import join, isdir
import sys
from SCons.Script import DefaultEnvironment

env = DefaultEnvironment()
platform = env.PioPlatform()
board = env.BoardConfig()
mcu = env.BoardConfig().get("build.mcu")
chip_name = str(board.get("build.mcu", "")).lower()

# import default build settings
env.SConscript("_bare.py")

# .. but change some settings
if "-std=gnu99" in env["CFLAGS"]:
    env["CFLAGS"].remove("-std=gnu99")

# get framework directory. The package keeps its old name,
# framework-ch32v003fun: it is the name in ch32fun's own package.json.
FRAMEWORK_DIR = platform.get_package_dir("framework-ch32v003fun")
MAIN_FUN_DIR = "ch32fun"
CH32FUN_LDSCRIPT = "ch32fun.ld"

# Versions from before the rename keep everything in a ch32v003fun/ folder
# (ch32v003fun.h, ch32v003fun.ld). They are no longer supported: say so,
# instead of failing later on a missing header.
if not isdir(join(FRAMEWORK_DIR, MAIN_FUN_DIR)):
    sys.stderr.write(
        "Error: %s has no ch32fun/ folder. It is a version of ch32fun from "
        "before the rename from ch32v003fun, which this platform no longer "
        "supports. Use a newer framework-ch32v003fun package and "
        "#include \"ch32fun.h\".\n" % FRAMEWORK_DIR)
    env.Exit(1)

if chip_name.startswith("ch32v003"):
    # CH32V00x would select the CH32V002/004/005/006/007 code paths (e.g. in
    # rv003usb). The platform's V003 boards no longer define it, but custom or
    # older board definitions and build_flags still might.
    env.ProcessUnFlags("-DCH32V00x")
elif chip_name.startswith(("ch32v00", "ch32m007")):
    # The other V00x (and the M007, a V007) are ch32fun's CH32V00x family. Its
    # Makefile passes -DCH32V00x=1; the boards only have WCH's CH32V00Xx.
    env.Append(CPPDEFINES=[("CH32V00x", 1)])

# ch32fun's startup code turns the FPU on (mstatus.FS) on the CH32V30x and
# CH32H41x unless DISABLED_FLOAT is defined, which its Makefile does when it
# builds without the FPU (ENABLE_FPU=0: -march=rv32imac -mabi=ilp32). Do the
# same for a chip with an FPU whose -march has no "f"
# (board_build.floating_point = soft, the default).
march_base = str(board.get("build.march", "")).split("_")[0].lower()
if board.get("build.fpu", {}) and "f" not in march_base[len("rv32"):]:
    env.Append(CPPDEFINES=["DISABLED_FLOAT"])

# Add include paths and defines
env.Append(
    CPPPATH=[
        join(FRAMEWORK_DIR, MAIN_FUN_DIR),
        join(FRAMEWORK_DIR, "extralibs"),
        # user will likely have the funconfig.h located in the src/ or include/ directory, so include it for the build too
        "$PROJECT_SRC_DIR",
        "$PROJECT_INCLUDE_DIR"
    ],
    CPPDEFINES=[
        # not yet used for anything, just identification
        "__PIO_BUILD_CH32V003FUN__",
        "__PIO_BUILD_CH32FUN__"
    ],
    CFLAGS=[
        "-std=gnu11"
    ],
    CCFLAGS=[
        "-static-libgcc",
        # Problem: When we disable the stdlib and don't link in any libc, we break compilation with the MounRiver RISC-V compiler.
        # "undefined reference to `__riscv_save_0'""
        # The compiler seems to always generate these symbols even though we might not want it to use the builtin stdlib.
        # We fix that up by including the compiler's libgcc anyways afterwards.
        "-nostdlib"
    ],
    LINKFLAGS=[
        "-static-libgcc",
        "-nostdlib"
    ]
)

# Link-time optimization, as in ch32fun's Makefile, but not in debug builds.
# With LTO, the linker makes every global variable that no other object file
# references a local symbol, and the symbol table has no FILE entries for
# the sources any more. GDB's debug info is still complete (hovering over a
# variable shows it), but the VS Code debugger lists its "Global" and
# "Static" variables from the symbol table (objdump --syms): global objects,
# and local objects grouped under the FILE symbol of the current source. So
# with LTO both lists stay empty (#158).
# board_build.use_lto = yes / no overrides this ("yes" is applied in _bare.py).
use_lto = str(board.get("build.use_lto", "")).lower()
if use_lto == "" and "debug" not in env.GetBuildType():
    env.Append(CCFLAGS=["-flto"], LINKFLAGS=["-flto"])

# same logic as in makefile: For ch32v003, use given libgcc
if chip_name.startswith("ch32v003"):
    env.Append(LIBS=[File(join(FRAMEWORK_DIR, "misc", "libgcc.a"))])
else:
    env.Append(LIBS=["gcc"]) # use compiler's builtin one

# Returns TARGET_MCU, MCU_PACKAGE and TARGET_MCU_LD values
# In the same way that the Makefile would do.
def get_ld_defines(chip_name: str):
    target_mcu: str = ""
    mcu_package: int = 0
    target_mcu_ld: int = 0
    if chip_name.startswith(("ch32v00", "ch32m007")):
        # the CH32M007 is a CH32V007 with a motor driver; ch32fun knows it as such
        target_mcu = "CH32V007" if chip_name.startswith("ch32m007") else chip_name.upper()[0:len("ch32v00x")]
        mcu_package = 1
        if "003" in chip_name:
            target_mcu_ld = 0
        elif "002" in chip_name:
            target_mcu_ld = 5
        elif "004" in chip_name or "005" in chip_name:
            target_mcu_ld = 6
        elif "006" in chip_name or "007" in chip_name:
            target_mcu_ld = 7
        else:
            sys.stdout.write("Unknown CH32V00x variant %s\n" % chip_name)
            env.Exit(-1)
    else:
        mcu_package = 1
        if chip_name.startswith("ch32v10"):
            target_mcu = chip_name.upper()[0:len("ch32v10x")]
            if "r8" in chip_name:
                mcu_package = 1
            elif "c8" in chip_name:
                mcu_package = 1
            elif "c6" in chip_name:
                mcu_package = 2
            target_mcu_ld = 1
        elif chip_name.startswith("ch32x03"):
            target_mcu = chip_name.upper()[0:len("ch32x035")]
            if "f8" in chip_name:
                mcu_package = 1
            elif "r8" in chip_name:
                mcu_package = 1
            elif "k8" in chip_name:
                mcu_package = 1
            elif "c8" in chip_name:
                mcu_package = 1
            elif "g8" in chip_name:
                mcu_package = 1
            elif "g6" in chip_name:
                mcu_package = 1
            elif "f7" in chip_name:
                mcu_package = 1
            target_mcu_ld = 4
        elif chip_name.startswith(("ch32l103", "ch32m103")):
            # the CH32M103 is a CH32L103 (WCH's CH32L103 datasheet)
            target_mcu = "CH32L103"
            if "f8" in chip_name:
                mcu_package = 1
            elif "k8" in chip_name:
                mcu_package = 1
            elif "c8" in chip_name:
                mcu_package = 1
            elif "g8" in chip_name:
                mcu_package = 1
            target_mcu_ld = 4
        elif chip_name.startswith("ch32v20"):
            target_mcu = chip_name.upper()[0:len("ch32v20x")]
            if "f8" in chip_name:
                mcu_package = 1
            elif "g8" in chip_name:
                mcu_package = 1
            elif "k8" in chip_name:
                mcu_package = 1
            elif "c8" in chip_name:
                mcu_package = 1
            elif "f6" in chip_name:
                mcu_package = 2
            elif "k6" in chip_name:
                mcu_package = 2
            elif "c6" in chip_name:
                mcu_package = 2
            elif "rb" in chip_name:
                mcu_package = 3
            elif "gb" in chip_name:
                mcu_package = 3
            elif "cb" in chip_name:
                mcu_package = 3
            elif "wb" in chip_name:
                mcu_package = 3
            target_mcu_ld = 2
        elif chip_name.startswith("ch32v30"):
            target_mcu = chip_name.upper()[0:len("ch32v30x")]
            if "rc" in chip_name:
                mcu_package = 1
            elif "vc" in chip_name:
                mcu_package = 1
            elif "wc" in chip_name:
                mcu_package = 1
            elif "cb" in chip_name:
                mcu_package = 2
            elif "fb" in chip_name:
                mcu_package = 2
            elif "rb" in chip_name:
                mcu_package = 2
            target_mcu_ld = 3
        elif chip_name.startswith("ch57"):
            # CH570 / CH571 / CH572 / CH573
            target_mcu = "CH57X"
            if "570" in chip_name:
                mcu_package = 0
            elif "571" in chip_name:
                mcu_package = 1
            elif "572" in chip_name:
                mcu_package = 2
            elif "573" in chip_name:
                mcu_package = 3
            else:
                sys.stdout.write("Unknown CH57x variant %s\n" % chip_name)
                env.Exit(-1)
            target_mcu_ld = 10
        elif chip_name.startswith("ch58"):
            # CH582 / CH583 / CH584 / CH585
            target_mcu = "CH58X"
            if "582" in chip_name:
                mcu_package = 2
            elif "583" in chip_name:
                mcu_package = 3
            elif "584" in chip_name:
                mcu_package = 4
            elif "585" in chip_name:
                mcu_package = 5
            else:
                sys.stdout.write("Unknown CH58x variant %s\n" % chip_name)
                env.Exit(-1)
            target_mcu_ld = 8
        elif chip_name.startswith("ch59"):
            # CH591 / CH592
            target_mcu = "CH59X"
            if "591" in chip_name:
                mcu_package = 1
            elif "592" in chip_name:
                mcu_package = 2
            else:
                sys.stdout.write("Unknown CH59x variant %s\n" % chip_name)
                env.Exit(-1)
            target_mcu_ld = 9
        elif chip_name.startswith("ch32h41"):
            target_mcu = chip_name.upper()[0:len("ch32h41x")]
            mcu_package = 1
            if "416" in chip_name:
                mcu_package = 2
            elif "415" in chip_name:
                mcu_package = 3
            target_mcu_ld = 11
        else:
            sys.stdout.write("Unknown MCU %s\n" % chip_name)
            env.Exit(-1)
    return (target_mcu, mcu_package, target_mcu_ld)

# retrieve needed macro values
target_mcu, mcu_package, target_mcu_ld = get_ld_defines(chip_name)

# some framework header files also use these macros, so inject them
env.Append(
    CPPDEFINES=[
        ("TARGET_MCU", target_mcu),
        ("MCU_PACKAGE", mcu_package),
        ("TARGET_MCU_LD", target_mcu_ld)
    ]
)

# The flash/RAM split that ch32fun.ld links for, 0 to 3 as the WCH-Link's
# modes. Without it, the CH32V30x is linked for 128 KB of RAM, while the
# upload sets the chip to the board's split.
memory_split = platform.memory_split_mode(
    platform.memory_splits(board), board.get("upload.maximum_size", 0),
    board.get("upload.maximum_ram_size", 0), board.get("upload.code_flash_size", None))
if memory_split is not None:
    env.Append(CPPDEFINES=[("TARGET_MCU_MEMORY_SPLIT", memory_split)])

# if no custom LD script is given, generate one from the template
if not board.get("build.ldscript", ""):
    # Let the LD script be generated right before the .elf is built
    env.AddPreAction(
        "$BUILD_DIR/${PROGNAME}.elf",
        env.VerboseAction(" ".join([
            "$CC",
            "-E",
            "-P",
            "-x",
            "c",
            "-DTARGET_MCU=%s" % target_mcu,
            "-DMCU_PACKAGE=%d" % mcu_package,
            "-DTARGET_MCU_LD=%d" % target_mcu_ld,
            "-DTARGET_MCU_MEMORY_SPLIT=%d" % (memory_split or 0),
            '"%s"' % join(FRAMEWORK_DIR, MAIN_FUN_DIR, CH32FUN_LDSCRIPT),
            ">",
            '"%s"' % join("$BUILD_DIR", "ldscript.ld")
        ]), "Building %s" % join("$BUILD_DIR", "ldscript.ld"))
    )
    # ch32fun.ld discards .eh_frame, which the debugger needs for functions
    # built with -msave-restore: see debug_sections.py
    from debug_sections import add_debug_sections_to_file
    env.AddPreAction(
        "$BUILD_DIR/${PROGNAME}.elf",
        env.VerboseAction(
            lambda target, source, env: add_debug_sections_to_file(
                env.subst(join("$BUILD_DIR", "ldscript.ld"))),
            "Adding debug sections to %s" % join("$BUILD_DIR", "ldscript.ld")))
    # Already put in the right path for the to-be-generated file
    env.Replace(LDSCRIPT_PATH=join("$BUILD_DIR", "ldscript.ld"))

# build the ch32fun source files
env.BuildSources(
    join("$BUILD_DIR", "FrameworkCh32fun"),
    join(FRAMEWORK_DIR, MAIN_FUN_DIR)
)