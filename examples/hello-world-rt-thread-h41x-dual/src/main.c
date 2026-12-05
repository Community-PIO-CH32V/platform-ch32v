/*
 * RT-Thread on both cores of the CH32H41x. Each core runs its own RT-Thread
 * (its own firmware, see platformio.ini). Its main thread blinks an LED
 * (V3F: PC0 every 250 ms, V5F: PC1 every 100 ms) and prints a counter on
 * the RT-Thread console: V3F on USART1 (TX = PA9), V5F on USART2
 * (TX = PB4), 115200 baud. The finsh shell runs on both consoles.
 *
 * The startup follows WCH's dual-core RT-Thread example: the V3F wakes the
 * V5F and sleeps until the V5F signals through hardware semaphore 0 that
 * it is up.
 */
#include "ch32h417.h"
#include <rtthread.h>
#include <rthw.h>

#if defined(Core_V3F)
#define CORE_NAME "V3F"
#define LED_PIN   GPIO_Pin_0
#define BLINK_MS  250
#else
#define CORE_NAME "V5F"
#define LED_PIN   GPIO_Pin_1
#define BLINK_MS  100
#endif

int main(void)
{
#if defined(Core_V3F)
    RCC_HB2PeriphClockCmd(RCC_HB2Periph_GPIOC, ENABLE); /* used by both cores */
    /* wake the V5F (its firmware starts at Core_V5F_StartAddr), sleep until it is up */
    NVIC_WakeUp_V5F(Core_V5F_StartAddr);
    HSEM_ITConfig(HSEM_ID0, ENABLE);
    NVIC->SCTLR |= 1 << 4;
    RCC_HB1PeriphClockCmd(RCC_HB1Periph_PWR, ENABLE);
    PWR_EnterSTOPMode(PWR_Regulator_ON, PWR_STOPEntry_WFE);
    HSEM_ClearFlag(HSEM_ID0);
    rt_kprintf("V3F: the V5F is up\r\n");
#else
    /* tell the V3F that we are up */
    HSEM_FastTake(HSEM_ID0);
    HSEM_ReleaseOneSem(HSEM_ID0, 0);
#endif
    rt_kprintf(CORE_NAME ": SystemCoreClk %u, HCLK %u\r\n", (unsigned)SystemCoreClock, (unsigned)HCLKClock);

    GPIO_InitTypeDef GPIO_InitStructure = {0};
    GPIO_InitStructure.GPIO_Pin = LED_PIN;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_Very_High;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_Out_PP;
    GPIO_Init(GPIOC, &GPIO_InitStructure);

    unsigned count = 0;
    uint8_t on = 0;
    for (;;) {
        GPIO_WriteBit(GPIOC, LED_PIN, on ? Bit_SET : Bit_RESET);
        on ^= 1;
        if (++count % (1000 / BLINK_MS) == 0) {
            rt_kprintf(CORE_NAME ": tick %u, count %u\r\n", (unsigned)rt_tick_get(), count);
        }
        rt_thread_mdelay(BLINK_MS);
    }
}
