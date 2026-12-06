#ifndef __CH32V_IT_H
#define __CH32V_IT_H

#if !defined(CH58x)
#include "debug.h"
#else
#include <stdio.h>
#endif


/*
 * INT_STACK_IRQ_HANDLER(name) defines the interrupt handler <name> whose body
 * runs on the interrupt stack (mscratch holds its top while a task runs):
 *
 *     INT_STACK_IRQ_HANDLER(SysTick_Handler)
 *     {
 *         ...
 *     }
 *
 * WCH's handlers switched with GET_INT_SP()/FREE_INT_SP() inside an
 * __attribute__((interrupt)) function. The compiler does not know that sp
 * changes there: anything it keeps on the stack between the two (a local
 * array, a spilled register) is addressed through the wrong sp, i.e. written
 * past the top of the interrupt stack. Here a naked stub switches the stack
 * first, saves the caller-saved registers on the interrupt stack and calls
 * the body as an ordinary function, so the compiler never sees the switch.
 * The registers are saved even if the hardware stacked them already (HPE),
 * so the handler does not depend on the HPE configuration or on the
 * compiler's "WCH-Interrupt-fast" attribute.
 */
#ifndef INT_STACK_IRQ_HANDLER
#if defined(__riscv_32e)
#define INT_STACK_IRQ_SAVE_ \
    "addi sp, sp, -48\n" \
    "sw ra, 0(sp)\n" \
    "sw t0, 4(sp)\n" \
    "sw t1, 8(sp)\n" \
    "sw t2, 12(sp)\n" \
    "sw a0, 16(sp)\n" \
    "sw a1, 20(sp)\n" \
    "sw a2, 24(sp)\n" \
    "sw a3, 28(sp)\n" \
    "sw a4, 32(sp)\n" \
    "sw a5, 36(sp)\n"
#define INT_STACK_IRQ_RESTORE_ \
    "lw ra, 0(sp)\n" \
    "lw t0, 4(sp)\n" \
    "lw t1, 8(sp)\n" \
    "lw t2, 12(sp)\n" \
    "lw a0, 16(sp)\n" \
    "lw a1, 20(sp)\n" \
    "lw a2, 24(sp)\n" \
    "lw a3, 28(sp)\n" \
    "lw a4, 32(sp)\n" \
    "lw a5, 36(sp)\n" \
    "addi sp, sp, 48\n"
#elif !defined(__riscv_flen)
#define INT_STACK_IRQ_SAVE_ \
    "addi sp, sp, -64\n" \
    "sw ra, 0(sp)\n" \
    "sw t0, 4(sp)\n" \
    "sw t1, 8(sp)\n" \
    "sw t2, 12(sp)\n" \
    "sw a0, 16(sp)\n" \
    "sw a1, 20(sp)\n" \
    "sw a2, 24(sp)\n" \
    "sw a3, 28(sp)\n" \
    "sw a4, 32(sp)\n" \
    "sw a5, 36(sp)\n" \
    "sw a6, 40(sp)\n" \
    "sw a7, 44(sp)\n" \
    "sw t3, 48(sp)\n" \
    "sw t4, 52(sp)\n" \
    "sw t5, 56(sp)\n" \
    "sw t6, 60(sp)\n"
#define INT_STACK_IRQ_RESTORE_ \
    "lw ra, 0(sp)\n" \
    "lw t0, 4(sp)\n" \
    "lw t1, 8(sp)\n" \
    "lw t2, 12(sp)\n" \
    "lw a0, 16(sp)\n" \
    "lw a1, 20(sp)\n" \
    "lw a2, 24(sp)\n" \
    "lw a3, 28(sp)\n" \
    "lw a4, 32(sp)\n" \
    "lw a5, 36(sp)\n" \
    "lw a6, 40(sp)\n" \
    "lw a7, 44(sp)\n" \
    "lw t3, 48(sp)\n" \
    "lw t4, 52(sp)\n" \
    "lw t5, 56(sp)\n" \
    "lw t6, 60(sp)\n" \
    "addi sp, sp, 64\n"
#elif __riscv_flen == 32 && defined(__riscv_float_abi_soft)
#define INT_STACK_IRQ_SAVE_ \
    "addi sp, sp, -208\n" \
    "sw ra, 0(sp)\n" \
    "sw t0, 4(sp)\n" \
    "sw t1, 8(sp)\n" \
    "sw t2, 12(sp)\n" \
    "sw a0, 16(sp)\n" \
    "sw a1, 20(sp)\n" \
    "sw a2, 24(sp)\n" \
    "sw a3, 28(sp)\n" \
    "sw a4, 32(sp)\n" \
    "sw a5, 36(sp)\n" \
    "sw a6, 40(sp)\n" \
    "sw a7, 44(sp)\n" \
    "sw t3, 48(sp)\n" \
    "sw t4, 52(sp)\n" \
    "sw t5, 56(sp)\n" \
    "sw t6, 60(sp)\n" \
    "frcsr t0\n" \
    "sw t0, 64(sp)\n" \
    "fsw f0, 68(sp)\n" \
    "fsw f1, 72(sp)\n" \
    "fsw f2, 76(sp)\n" \
    "fsw f3, 80(sp)\n" \
    "fsw f4, 84(sp)\n" \
    "fsw f5, 88(sp)\n" \
    "fsw f6, 92(sp)\n" \
    "fsw f7, 96(sp)\n" \
    "fsw f8, 100(sp)\n" \
    "fsw f9, 104(sp)\n" \
    "fsw f10, 108(sp)\n" \
    "fsw f11, 112(sp)\n" \
    "fsw f12, 116(sp)\n" \
    "fsw f13, 120(sp)\n" \
    "fsw f14, 124(sp)\n" \
    "fsw f15, 128(sp)\n" \
    "fsw f16, 132(sp)\n" \
    "fsw f17, 136(sp)\n" \
    "fsw f18, 140(sp)\n" \
    "fsw f19, 144(sp)\n" \
    "fsw f20, 148(sp)\n" \
    "fsw f21, 152(sp)\n" \
    "fsw f22, 156(sp)\n" \
    "fsw f23, 160(sp)\n" \
    "fsw f24, 164(sp)\n" \
    "fsw f25, 168(sp)\n" \
    "fsw f26, 172(sp)\n" \
    "fsw f27, 176(sp)\n" \
    "fsw f28, 180(sp)\n" \
    "fsw f29, 184(sp)\n" \
    "fsw f30, 188(sp)\n" \
    "fsw f31, 192(sp)\n"
#define INT_STACK_IRQ_RESTORE_ \
    "flw f0, 68(sp)\n" \
    "flw f1, 72(sp)\n" \
    "flw f2, 76(sp)\n" \
    "flw f3, 80(sp)\n" \
    "flw f4, 84(sp)\n" \
    "flw f5, 88(sp)\n" \
    "flw f6, 92(sp)\n" \
    "flw f7, 96(sp)\n" \
    "flw f8, 100(sp)\n" \
    "flw f9, 104(sp)\n" \
    "flw f10, 108(sp)\n" \
    "flw f11, 112(sp)\n" \
    "flw f12, 116(sp)\n" \
    "flw f13, 120(sp)\n" \
    "flw f14, 124(sp)\n" \
    "flw f15, 128(sp)\n" \
    "flw f16, 132(sp)\n" \
    "flw f17, 136(sp)\n" \
    "flw f18, 140(sp)\n" \
    "flw f19, 144(sp)\n" \
    "flw f20, 148(sp)\n" \
    "flw f21, 152(sp)\n" \
    "flw f22, 156(sp)\n" \
    "flw f23, 160(sp)\n" \
    "flw f24, 164(sp)\n" \
    "flw f25, 168(sp)\n" \
    "flw f26, 172(sp)\n" \
    "flw f27, 176(sp)\n" \
    "flw f28, 180(sp)\n" \
    "flw f29, 184(sp)\n" \
    "flw f30, 188(sp)\n" \
    "flw f31, 192(sp)\n" \
    "lw t0, 64(sp)\n" \
    "fscsr t0\n" \
    "lw ra, 0(sp)\n" \
    "lw t0, 4(sp)\n" \
    "lw t1, 8(sp)\n" \
    "lw t2, 12(sp)\n" \
    "lw a0, 16(sp)\n" \
    "lw a1, 20(sp)\n" \
    "lw a2, 24(sp)\n" \
    "lw a3, 28(sp)\n" \
    "lw a4, 32(sp)\n" \
    "lw a5, 36(sp)\n" \
    "lw a6, 40(sp)\n" \
    "lw a7, 44(sp)\n" \
    "lw t3, 48(sp)\n" \
    "lw t4, 52(sp)\n" \
    "lw t5, 56(sp)\n" \
    "lw t6, 60(sp)\n" \
    "addi sp, sp, 208\n"
#elif __riscv_flen == 32
#define INT_STACK_IRQ_SAVE_ \
    "addi sp, sp, -160\n" \
    "sw ra, 0(sp)\n" \
    "sw t0, 4(sp)\n" \
    "sw t1, 8(sp)\n" \
    "sw t2, 12(sp)\n" \
    "sw a0, 16(sp)\n" \
    "sw a1, 20(sp)\n" \
    "sw a2, 24(sp)\n" \
    "sw a3, 28(sp)\n" \
    "sw a4, 32(sp)\n" \
    "sw a5, 36(sp)\n" \
    "sw a6, 40(sp)\n" \
    "sw a7, 44(sp)\n" \
    "sw t3, 48(sp)\n" \
    "sw t4, 52(sp)\n" \
    "sw t5, 56(sp)\n" \
    "sw t6, 60(sp)\n" \
    "frcsr t0\n" \
    "sw t0, 64(sp)\n" \
    "fsw ft0, 68(sp)\n" \
    "fsw ft1, 72(sp)\n" \
    "fsw ft2, 76(sp)\n" \
    "fsw ft3, 80(sp)\n" \
    "fsw ft4, 84(sp)\n" \
    "fsw ft5, 88(sp)\n" \
    "fsw ft6, 92(sp)\n" \
    "fsw ft7, 96(sp)\n" \
    "fsw fa0, 100(sp)\n" \
    "fsw fa1, 104(sp)\n" \
    "fsw fa2, 108(sp)\n" \
    "fsw fa3, 112(sp)\n" \
    "fsw fa4, 116(sp)\n" \
    "fsw fa5, 120(sp)\n" \
    "fsw fa6, 124(sp)\n" \
    "fsw fa7, 128(sp)\n" \
    "fsw ft8, 132(sp)\n" \
    "fsw ft9, 136(sp)\n" \
    "fsw ft10, 140(sp)\n" \
    "fsw ft11, 144(sp)\n"
#define INT_STACK_IRQ_RESTORE_ \
    "flw ft0, 68(sp)\n" \
    "flw ft1, 72(sp)\n" \
    "flw ft2, 76(sp)\n" \
    "flw ft3, 80(sp)\n" \
    "flw ft4, 84(sp)\n" \
    "flw ft5, 88(sp)\n" \
    "flw ft6, 92(sp)\n" \
    "flw ft7, 96(sp)\n" \
    "flw fa0, 100(sp)\n" \
    "flw fa1, 104(sp)\n" \
    "flw fa2, 108(sp)\n" \
    "flw fa3, 112(sp)\n" \
    "flw fa4, 116(sp)\n" \
    "flw fa5, 120(sp)\n" \
    "flw fa6, 124(sp)\n" \
    "flw fa7, 128(sp)\n" \
    "flw ft8, 132(sp)\n" \
    "flw ft9, 136(sp)\n" \
    "flw ft10, 140(sp)\n" \
    "flw ft11, 144(sp)\n" \
    "lw t0, 64(sp)\n" \
    "fscsr t0\n" \
    "lw ra, 0(sp)\n" \
    "lw t0, 4(sp)\n" \
    "lw t1, 8(sp)\n" \
    "lw t2, 12(sp)\n" \
    "lw a0, 16(sp)\n" \
    "lw a1, 20(sp)\n" \
    "lw a2, 24(sp)\n" \
    "lw a3, 28(sp)\n" \
    "lw a4, 32(sp)\n" \
    "lw a5, 36(sp)\n" \
    "lw a6, 40(sp)\n" \
    "lw a7, 44(sp)\n" \
    "lw t3, 48(sp)\n" \
    "lw t4, 52(sp)\n" \
    "lw t5, 56(sp)\n" \
    "lw t6, 60(sp)\n" \
    "addi sp, sp, 160\n"
#else
#error "INT_STACK_IRQ_HANDLER does not save 64-bit FPU registers"
#endif
#define INT_STACK_IRQ_HANDLER(name) \
    void name(void) __attribute__((naked)); \
    void name##_body(void) __attribute__((used, noinline)); \
    void name(void) \
    { \
        __asm volatile( \
            "csrrw sp, mscratch, sp\n" \
            INT_STACK_IRQ_SAVE_ \
            "call " #name "_body\n" \
            INT_STACK_IRQ_RESTORE_ \
            "csrrw sp, mscratch, sp\n" \
            "mret\n"); \
    } \
    void name##_body(void)
#endif

#endif /* __CH32V_IT_H */