/********************************** (C) COPYRIGHT *******************************
* File Name          : main.c
* Author             : WCH
* Version            : V1.0.0
* Date               : 2020/04/30
* Description        : Main program body.
*********************************************************************************
* Copyright (c) 2021 Nanjing Qinheng Microelectronics Co., Ltd.
* Attention: This software (modified or not) and binary are used for 
* microcontroller manufactured by Nanjing Qinheng Microelectronics.
*******************************************************************************/
#if defined(CH32V10X)
#include <ch32v10x.h>
#define MCU_SERIES "CH32V10x"
#elif defined(CH32V20X)
#include <ch32v20x.h>
#define MCU_SERIES "CH32V20x"
#elif defined(CH32V30X)
#include <ch32v30x.h>
#define MCU_SERIES "CH32V30x"
#elif defined(CH32V31X)
#include <ch32v30x.h>
#define MCU_SERIES "CH32V31x"
#elif defined(CH32V4X7)
#include <ch32v4x7.h>
#define MCU_SERIES "CH32V4x7"
#elif defined(CH32X3X5)
#include <ch32x3x5.h>
#define MCU_SERIES "CH32X3x5"
#elif defined(CH32X035) || defined(CH32X033)
#include <ch32x035.h>
#define MCU_SERIES "CH32X03x"
#elif defined(CH32L10X)
#include <ch32l103.h>
#define MCU_SERIES "CH32L10x"
#elif defined(CH643)
#include <ch643.h>
#define MCU_SERIES "CH643"
#endif
#include <rtthread.h>
#include <rthw.h>
#include "drivers/pin.h"

/* Global typedef */

/* Global define */

/* LED0 is driven by the pin driver interface of rt  */
#define LED0_PIN  18   //PC3

/* Global Variable */

/*********************************************************************
 * @fn      LED1_BLINK_INIT
 *
 * @brief   LED1 directly calls the underlying driver
 *
 * @return  none
 */
void LED1_BLINK_INIT(void)
{
    GPIO_InitTypeDef GPIO_InitStructure={0};
#if defined(CH32L10X) || defined(CH32V4X7)
    RCC_PB2PeriphClockCmd(RCC_PB2Periph_GPIOA, ENABLE);
#elif defined(CH32X3X5)
    RCC_HB2PeriphClockCmd(RCC_HB2Periph_GPIOA, ENABLE);
#else
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA, ENABLE);
#endif
    GPIO_InitStructure.GPIO_Pin = GPIO_Pin_0;

#if defined(CH32V4X7) || defined(CH32X3X5)
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_High;
#else
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
#endif
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_Out_PP;
    GPIO_Init(GPIOA, &GPIO_InitStructure);
}

/*********************************************************************
 * @fn      main
 *
 * @brief   main is just one of the threads, in addition to tshell,idle
 * This main is just a flashing LED, the main thread is registered in 
 * rtthread_startup, tshell uses the serial port to receive interrupts, 
 * and the interrupt stack and thread stack are used separately.
 *
 * @return  none
 */
int main(void)
{
    rt_kprintf("\r\n MCU: " MCU_SERIES "\r\n");
    SystemCoreClockUpdate();
    rt_kprintf("SystemClk:%u\r\n", (unsigned)SystemCoreClock);
#if defined(CH32V30X)
    rt_kprintf("ChipID: %08x\r\n", (unsigned)DBGMCU_GetCHIPID());
#else
    rt_kprintf("DeviceID: %08x\r\n", (unsigned)DBGMCU_GetDEVID());
#endif
    rt_kprintf(" www.wch.cn\r\n");
    LED1_BLINK_INIT();

    GPIO_ResetBits(GPIOA,GPIO_Pin_0);
    while(1)
    {
        GPIO_SetBits(GPIOA,GPIO_Pin_0);
        rt_thread_mdelay(500);
        GPIO_ResetBits(GPIOA,GPIO_Pin_0);
        rt_thread_mdelay(500);
    }
}

/*********************************************************************
 * @fn      led
 *
 * @brief   Test using the driver interface to operate the I/O port
 *
 * @return  none
 */
int led(void)
{
    rt_uint8_t count;

    rt_pin_mode(LED0_PIN, PIN_MODE_OUTPUT);
    rt_kprintf("led_SP:%08x\r\n", (unsigned) __get_SP());
    for(count = 0 ; count < 10 ;count++)
    {
        rt_pin_write(LED0_PIN, PIN_LOW);
        rt_kprintf("led on, count : %d\r\n", count);
        rt_thread_mdelay(500);

        rt_pin_write(LED0_PIN, PIN_HIGH);
        rt_kprintf("led off\r\n");
        rt_thread_mdelay(500);
    }
    return 0;
}

MSH_CMD_EXPORT(led,  led sample by using I/O drivers);
