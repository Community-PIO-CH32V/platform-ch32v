"""Linker script additions for the debugger, shared by the framework scripts.

Kept in the ELF for the debugger only (not loaded, firmware.bin unchanged).
libgcc's __riscv_save_N / __riscv_restore_N (-msave-restore) return through
t0. Their CFI saying so is only in .eh_frame, which --gc-sections dropped:
GDB then took ra as their return address, and "finish" or "step" in a
function using them ended up in its caller. WCH's libgcc also has line info
for them, so "step" stopped inside them without a source file.
"""
import re
from os.path import basename, dirname, isabs, isfile, join

DEBUG_SECTIONS = """
	.eh_frame (INFO) :
	{
		KEEP(*(.eh_frame))
	}
	/DISCARD/ :
	{
		*libgcc.a:save-restore.o(.debug_info .debug_abbrev .debug_line .debug_line_str .debug_str .debug_aranges .debug_rnglists .debug_ranges)
	}
"""


def add_debug_sections(script: str) -> str:
    """Add DEBUG_SECTIONS to a linker script whose SECTIONS block is its last.
    - Without a rule for .eh_frame: at the end of the SECTIONS block.
    - With .eh_frame only in /DISCARD/ (ch32fun): right before that
      /DISCARD/, since the first rule that matches a section wins in ld. Not
      at the start of SECTIONS: even a non-loaded section moves the location
      counter there, and the loaded sections after it would move too.
    - A script that places .eh_frame itself is left alone."""
    end = script.rstrip().rfind("}")
    if end < 0 or "SECTIONS" not in script:
        return script
    if ".eh_frame" not in script:
        return script[:end] + DEBUG_SECTIONS + script[end:]
    code = re.sub(r"/\*.*?\*/", "", script, flags=re.S)
    outside_discard = re.sub(r"/DISCARD/\s*:\s*\{[^}]*\}", "", code)
    if ".eh_frame" in outside_discard:
        return script
    discard = next((m for m in re.finditer(r"/DISCARD/\s*:\s*\{[^}]*\}", script)
                    if ".eh_frame" in re.sub(r"/\*.*?\*/", "", m.group(0), flags=re.S)), None)
    if not discard:
        return script
    return script[:discard.start()] + DEBUG_SECTIONS.lstrip("\n") + "\t" + script[discard.start():]


def add_debug_sections_to_file(path: str):
    """add_debug_sections() on a script file, in place."""
    with open(path, encoding="utf-8", errors="surrogateescape", newline="") as fp:
        script = fp.read()
    patched = add_debug_sections(script)
    if patched != script:
        with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as fp:
            fp.write(patched)


def use_debug_ldscript(env):
    """Link with a copy of $LDSCRIPT_PATH (a framework's own script) that has
    DEBUG_SECTIONS, written to the build directory. Its directory goes on the
    library path, so INCLUDEs in the script still resolve."""
    path = env.subst("$LDSCRIPT_PATH") if env.get("LDSCRIPT_PATH") else ""
    if not path or not isabs(path) or not isfile(path):
        return
    with open(path, encoding="utf-8", errors="surrogateescape", newline="") as fp:
        script = fp.read()
    patched = add_debug_sections(script)
    if patched == script:
        return
    target = join(env.subst("$BUILD_DIR"), "debug_" + basename(path))
    with open(target, "w", encoding="utf-8", errors="surrogateescape", newline="") as fp:
        fp.write(patched)
    env.Append(LIBPATH=[dirname(path)])
    env.Replace(LDSCRIPT_PATH=target)
