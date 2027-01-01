/*
 * Hardware stacking of the vector registers in interrupts, for chips with the
 * QingKe V3V core (CH32V407, CH32V467). Added to the build by builder/main.py
 * when the compiler may generate vector instructions.
 *
 * GCC does not save the vector registers in interrupt handlers, with neither
 * interrupt("WCH-Interrupt-fast") nor interrupt(). With VCONTROL.VEC_HW_PP_EN
 * the core does it itself, into the first 1 KB of RAM (VPPADDR), which the
 * linker scripts leave free. It is off after a reset and WCH's startup code
 * does not set it.
 *
 * The startup code calls SystemInit before main, so -Wl,--wrap=SystemInit
 * gets here before the program enables any interrupt.
 */
void __real_SystemInit(void);
void __wrap_SystemInit(void);

void __wrap_SystemInit(void)
{
    __asm__ volatile("csrsi 0x805, 1"); /* VCONTROL.VEC_HW_PP_EN */
    __real_SystemInit();
}
