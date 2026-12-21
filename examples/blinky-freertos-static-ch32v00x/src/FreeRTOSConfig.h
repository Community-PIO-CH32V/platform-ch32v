#ifndef FREERTOS_CONFIG_H
#define FREERTOS_CONFIG_H

#include "debug.h"

/* All objects are created with the ...Static() functions, in memory that the
 * program provides. The functions that allocate do not exist. */
#define configSUPPORT_STATIC_ALLOCATION     1
#define configSUPPORT_DYNAMIC_ALLOCATION    0

/* no MTIME, the tick comes from the SysTick */
#define configMTIME_BASE_ADDRESS            ( 0 )
#define configMTIMECMP_BASE_ADDRESS         ( 0 )

#define configCPU_CLOCK_HZ                  SystemCoreClock
#define configTICK_RATE_HZ                  ( ( TickType_t ) 1000 )
#define configUSE_PREEMPTION                1
#define configUSE_16_BIT_TICKS              0
#define configMAX_PRIORITIES                ( 4 )
#define configMAX_TASK_NAME_LEN             ( 8 )
/* in words of 4 bytes, this is the stack of the idle task */
#define configMINIMAL_STACK_SIZE            ( ( unsigned short ) 64 )
#define configIDLE_SHOULD_YIELD             1

#define configUSE_IDLE_HOOK                 0
#define configUSE_TICK_HOOK                 0
/* calls vApplicationStackOverflowHook() */
#define configCHECK_FOR_STACK_OVERFLOW      2

#define configUSE_MUTEXES                   1
#define configUSE_COUNTING_SEMAPHORES       1

#define configUSE_TIMERS                    1
#define configTIMER_TASK_PRIORITY           ( configMAX_PRIORITIES - 1 )
#define configTIMER_QUEUE_LENGTH            2
#define configTIMER_TASK_STACK_DEPTH        ( 80 )

#define INCLUDE_vTaskDelay                  1
#define INCLUDE_vTaskDelayUntil             1
#define INCLUDE_vTaskSuspend                1
#define INCLUDE_uxTaskGetStackHighWaterMark 1

#define configASSERT( x ) if( ( x ) == 0 ) { taskDISABLE_INTERRUPTS(); while(1); }

#endif /* FREERTOS_CONFIG_H */
