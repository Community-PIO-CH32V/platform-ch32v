# Workaround for a hardware bug of the QingKe V3V core (CH32V407, CH32V467).
# builder/main.py passes this file to the assembler in front of every source
# file, when the compiler may generate vector instructions.
#
# The core freezes until the next interrupt when an instruction moves a result
# from a vector to an integer register while a vector load and a following
# vector instruction are still queued, and a normal load comes soon after:
#
#   vle32.v v8, (a0) ; vredsum.vs v8, v8, v1 ; vmv.x.s a0, v8 ; lw ra, 28(sp)
#
# GCC's loops mostly have enough instructions in between, but clock() in the
# toolchain's libc.a, which GCC vectorized, freezes. WCH's own Qingke_RV_NN has
# the same fence in its sources (#ifdef QingKeV3V).
#
# No setting of the core avoids it without other harm. A fence in front of the
# move does: it waits for the queued instructions. These macros take the place
# of the three instructions that make such a move, in compiled code as well as
# in intrinsics and inline assembly. The guard is for LTO, which passes the
# option twice.
.ifndef .Lv3v_fence
.set .Lv3v_fence, 1
.macro __v3v_fence insn:req
.macro \insn operands:vararg
.purgem \insn
fence
\insn \operands
__v3v_fence \insn
.endm
.endm
__v3v_fence vmv.x.s
__v3v_fence vcpop.m
__v3v_fence vfirst.m
.endif
