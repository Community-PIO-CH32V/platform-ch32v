#include <zephyr/kernel.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/sys/printk.h>

/* 1000 msec = 1 sec */
#define SLEEP_TIME_MS 1000

/*
 * The LED of the Zephyr board (the "led0" alias of its devicetree). To use
 * another pin, add a devicetree overlay in zephyr/boards/<Zephyr board>.overlay,
 * e.g. zephyr/boards/ch32v003evt.overlay.
 */
static const struct gpio_dt_spec led = GPIO_DT_SPEC_GET(DT_ALIAS(led0), gpios);

int main(void)
{
	unsigned int count = 0;

	if (!gpio_is_ready_dt(&led)) {
		return 0;
	}
	if (gpio_pin_configure_dt(&led, GPIO_OUTPUT_ACTIVE) < 0) {
		return 0;
	}
	while (1) {
		gpio_pin_toggle_dt(&led);
		/* on the console UART of the Zephyr board, at 115200 baud */
		printk("Toggled LED! %u\n", count++);
		k_msleep(SLEEP_TIME_MS);
	}
	return 0;
}
