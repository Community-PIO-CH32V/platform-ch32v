/*
 * FreeRTOS on both cores of the CH32H41x. Each core runs its own FreeRTOS
 * (its own firmware, see platformio.ini) with a task that blinks an LED:
 * V3F: PC0 every 250 ms, V5F: PC1 every 100 ms. Plus a task that prints a
 * counter: V3F on USART1 (TX = PA9), V5F on USART8 (TX = PB4), 115200 baud.
 *
 * The startup follows WCH's dual-core FreeRTOS example: the V3F wakes the
 * V5F and sleeps until the V5F signals through hardware semaphore 0 that
 * it is up.
 */
#include "debug.h"
#include "FreeRTOS.h"
#include "task.h"

#if defined(Core_V3F)
#define CORE_NAME "V3F"
#define LED_PIN   GPIO_Pin_0
#define BLINK_MS  250
#else
#define CORE_NAME "V5F"
#define LED_PIN   GPIO_Pin_1
#define BLINK_MS  100
#endif

static void blink_task(void *arg)
{
    (void)arg;
    GPIO_InitTypeDef GPIO_InitStructure = {0};
    GPIO_InitStructure.GPIO_Pin = LED_PIN;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_Very_High;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_Out_PP;
    GPIO_Init(GPIOC, &GPIO_InitStructure);
    uint8_t on = 0;
    for (;;) {
        GPIO_WriteBit(GPIOC, LED_PIN, on ? Bit_SET : Bit_RESET);
        on ^= 1;
        vTaskDelay(pdMS_TO_TICKS(BLINK_MS));
    }
}

static void print_task(void *arg)
{
    (void)arg;
    unsigned count = 0;
    for (;;) {
        printf(CORE_NAME ": FreeRTOS %s, tick %u, count %u\r\n", tskKERNEL_VERSION_NUMBER,
               (unsigned)xTaskGetTickCount(), count++);
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}

int main(void)
{
#if defined(Core_V3F)
    SystemInit(); /* sets up the clocks of both cores */
#endif
    SystemAndCoreClockUpdate();
    USART_Printf_Init(115200);
    printf(CORE_NAME ": SystemCoreClk %u, HCLK %u\r\n", (unsigned)SystemCoreClock, (unsigned)HCLKClock);

#if defined(Core_V3F)
    RCC_HB2PeriphClockCmd(RCC_HB2Periph_GPIOC, ENABLE); /* used by both cores */
    /* wake the V5F (its firmware starts at Core_V5F_StartAddr), sleep until it is up */
    NVIC_WakeUp_V5F(Core_V5F_StartAddr);
    HSEM_ITConfig(HSEM_ID0, ENABLE);
    NVIC->SCTLR |= 1 << 4;
    RCC_HB1PeriphClockCmd(RCC_HB1Periph_PWR, ENABLE);
    PWR_EnterSTOPMode(PWR_Regulator_ON, PWR_STOPEntry_WFE);
    HSEM_ClearFlag(HSEM_ID0);
    printf("V3F: the V5F is up\r\n");
#else
    /* tell the V3F that we are up */
    HSEM_FastTake(HSEM_ID0);
    HSEM_ReleaseOneSem(HSEM_ID0, 0);
#endif

    xTaskCreate(blink_task, "blink", 256, NULL, 2, NULL);
    xTaskCreate(print_task, "print", 512, NULL, 1, NULL);
    vTaskStartScheduler();

    for (;;) {
        printf(CORE_NAME ": the scheduler did not start\r\n");
    }
}
