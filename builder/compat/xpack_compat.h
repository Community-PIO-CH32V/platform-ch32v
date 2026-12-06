/*
 * Included in every C/C++ file when building with the upstream (xPack) GCC
 * (board_build.toolchain = xpack), for code written for WCH's GCC.
 */
#ifndef __ASSEMBLER__
#ifndef XPACK_COMPAT_H
#define XPACK_COMPAT_H

/*
 * WCH's GCC knows __attribute__((interrupt("WCH-Interrupt-fast"))): a handler
 * without register saving, for the chip's hardware stacking (HPE). Upstream
 * GCC only knows interrupt("user"/"supervisor"/"machine"); for any other
 * argument it warns and DROPS the attribute, so the handler would return with
 * "ret" instead of "mret" and the first interrupt would crash.
 *
 * Attribute names are macro-expanded, so this turns interrupt("...") into the
 * standard machine-mode interrupt attribute: the compiler saves the registers
 * it uses and returns with mret. With hardware stacking enabled that is
 * redundant work, but correct. A plain __attribute__((interrupt)) is not
 * affected (a function-like macro needs the parenthesis).
 */
#define interrupt(...) interrupt

/*
 * WCH's newlib has <stdio.h> include <sys/types.h>, which defines uint8_t and
 * the other fixed-width types; upstream newlib's <stdio.h> does not. Code
 * that uses them without including <stdint.h> builds with WCH's GCC only.
 */
#include <stdint.h>

/*
 * "mcpy rs1, rs2, rs3" is a WCH instruction (copy memory, CH57x/CH58x/V4 and
 * newer cores), used by the SDK's __MCPY(). Upstream binutils does not know
 * it; this assembler macro emits the same encoding (opcode 0x0f, funct3 7).
 * The guard is for LTO, which can put several files into one assembler run.
 */
__asm__(
    ".ifndef .L__xpack_compat_mcpy\n"
    ".set .L__xpack_compat_mcpy, 1\n"
    ".macro mcpy rs1, rs2, rs3\n"
    ".insn r4 0x0f, 7, 0, x0, \\rs1, \\rs2, \\rs3\n"
    ".endm\n"
    ".endif\n");

#endif
#endif
