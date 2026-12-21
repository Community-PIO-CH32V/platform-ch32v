/*
 * FreeRTOS with static allocation only: two tasks, a queue and a software
 * timer. The software timer changes the blink speed every 3 seconds and tells
 * the LED task through the queue.
 */
#include "debug.h"
#include "FreeRTOS.h"
#include "task.h"
#include "queue.h"
#include "timers.h"

/* PC4 is the LED of the WeAct CH32V006 board */
#define LED_PORT GPIOC
#define LED_PIN GPIO_Pin_4
#define LED_CLOCK RCC_PB2Periph_GPIOC

/* Stack sizes are in words of 4 bytes. */
#define LED_STACK_SIZE 80
#define MONITOR_STACK_SIZE 80

static StaticTask_t led_task_buffer;
static StackType_t led_stack[LED_STACK_SIZE];

static StaticTask_t monitor_task_buffer;
static StackType_t monitor_stack[MONITOR_STACK_SIZE];

static StaticQueue_t period_queue_buffer;
static uint8_t period_queue_storage[2 * sizeof(TickType_t)];
static QueueHandle_t period_queue;

static StaticTimer_t speed_timer_buffer;

/* for the debugger: words of each stack that were never used */
volatile UBaseType_t led_stack_free, monitor_stack_free;

static void led_task(void *arg)
{
    TickType_t period = 500;
    BitAction level = Bit_RESET;

    (void)arg;
    while (1)
    {
        level = (level == Bit_RESET) ? Bit_SET : Bit_RESET;
        GPIO_WriteBit(LED_PORT, LED_PIN, level);
        /* wait for a new period, at most as long as the current one */
        xQueueReceive(period_queue, &period, period);
    }
}

static void monitor_task(void *led_task_handle)
{
    while (1)
    {
        led_stack_free = uxTaskGetStackHighWaterMark((TaskHandle_t)led_task_handle);
        monitor_stack_free = uxTaskGetStackHighWaterMark(NULL);
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}

static void speed_timer_callback(TimerHandle_t timer)
{
    static TickType_t period = pdMS_TO_TICKS(500);

    (void)timer;
    period = (period == pdMS_TO_TICKS(500)) ? pdMS_TO_TICKS(100) : pdMS_TO_TICKS(500);
    xQueueSend(period_queue, &period, 0);
}

/* The kernel asks for the memory of its own two tasks. */
void vApplicationGetIdleTaskMemory(StaticTask_t **task, StackType_t **stack, uint32_t *stack_size)
{
    static StaticTask_t idle_task_buffer;
    static StackType_t idle_stack[configMINIMAL_STACK_SIZE];

    *task = &idle_task_buffer;
    *stack = idle_stack;
    *stack_size = configMINIMAL_STACK_SIZE;
}

void vApplicationGetTimerTaskMemory(StaticTask_t **task, StackType_t **stack, uint32_t *stack_size)
{
    static StaticTask_t timer_task_buffer;
    static StackType_t timer_stack[configTIMER_TASK_STACK_DEPTH];

    *task = &timer_task_buffer;
    *stack = timer_stack;
    *stack_size = configTIMER_TASK_STACK_DEPTH;
}

void vApplicationStackOverflowHook(TaskHandle_t task, char *name)
{
    (void)task;
    (void)name;
    taskDISABLE_INTERRUPTS();
    while (1);
}

int main(void)
{
    GPIO_InitTypeDef gpio = {0};
    TaskHandle_t led;
    TimerHandle_t timer;

    SystemCoreClockUpdate();

    RCC_PB2PeriphClockCmd(LED_CLOCK, ENABLE);
    gpio.GPIO_Pin = LED_PIN;
    gpio.GPIO_Mode = GPIO_Mode_Out_PP;
    gpio.GPIO_Speed = GPIO_Speed_30MHz;
    GPIO_Init(LED_PORT, &gpio);

    period_queue = xQueueCreateStatic(2, sizeof(TickType_t), period_queue_storage, &period_queue_buffer);
    led = xTaskCreateStatic(led_task, "led", LED_STACK_SIZE, NULL, 2, led_stack, &led_task_buffer);
    xTaskCreateStatic(monitor_task, "monitor", MONITOR_STACK_SIZE, led, 1, monitor_stack, &monitor_task_buffer);
    timer = xTimerCreateStatic("speed", pdMS_TO_TICKS(3000), pdTRUE, NULL, speed_timer_callback, &speed_timer_buffer);
    xTimerStart(timer, 0);

    vTaskStartScheduler();
    while (1);
}
