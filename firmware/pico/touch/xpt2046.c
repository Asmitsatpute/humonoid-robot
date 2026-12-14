#include "xpt2046.h"
#include "pico/stdlib.h"
#include "hardware/spi.h"

#define TOUCH_SPI spi0

#define LCD_CS     17
#define TOUCH_CS   22
#define TOUCH_IRQ  14

#define SCREEN_W 480
#define SCREEN_H 320

#define SPI_TOUCH_SPEED 1000000
#define SPI_LCD_SPEED   40000000

#define TOUCH_X_MIN 360
#define TOUCH_X_MAX 3746
#define TOUCH_Y_MIN 357
#define TOUCH_Y_MAX 3839

static uint16_t xpt2046_read_channel(uint8_t command)
{
    uint8_t tx[3] = {command, 0x00, 0x00};
    uint8_t rx[3] = {0};

    spi_set_baudrate(TOUCH_SPI, SPI_TOUCH_SPEED);
    spi_set_format(TOUCH_SPI, 8, SPI_CPOL_0, SPI_CPHA_0, SPI_MSB_FIRST);

    gpio_put(LCD_CS, 1);
    gpio_put(TOUCH_CS, 0);
    sleep_us(20);

    spi_write_read_blocking(TOUCH_SPI, tx, rx, 3);

    sleep_us(20);
    gpio_put(TOUCH_CS, 1);

    spi_set_baudrate(TOUCH_SPI, SPI_LCD_SPEED);

    return ((rx[1] << 8) | rx[2]) >> 3;
}

static int clamp_int(int value, int min, int max)
{
    if (value < min) return min;
    if (value > max) return max;
    return value;
}

void xpt2046_init(void)
{
    gpio_init(LCD_CS);
    gpio_set_dir(LCD_CS, GPIO_OUT);
    gpio_put(LCD_CS, 1);

    gpio_init(TOUCH_CS);
    gpio_set_dir(TOUCH_CS, GPIO_OUT);
    gpio_put(TOUCH_CS, 1);

    gpio_init(TOUCH_IRQ);
    gpio_set_dir(TOUCH_IRQ, GPIO_IN);
    gpio_pull_up(TOUCH_IRQ);
}

bool xpt2046_read(touch_data_t *data)
{
    if (gpio_get(TOUCH_IRQ)) {
        data->pressed = false;
        return false;
    }

    uint16_t raw_x = xpt2046_read_channel(0xD0);
    sleep_us(100);
    uint16_t raw_y = xpt2046_read_channel(0x90);

    int x = ((int)raw_x - TOUCH_X_MIN) * SCREEN_W / (TOUCH_X_MAX - TOUCH_X_MIN);
    int y = ((int)raw_y - TOUCH_Y_MIN) * SCREEN_H / (TOUCH_Y_MAX - TOUCH_Y_MIN);

    x = clamp_int(x, 0, SCREEN_W - 1);
    y = clamp_int(y, 0, SCREEN_H - 1);

    data->raw_x = raw_x;
    data->raw_y = raw_y;
    int tx = (y * SCREEN_W) / SCREEN_H;
    int ty = (x * SCREEN_H) / SCREEN_W;

    tx = clamp_int(tx, 0, SCREEN_W - 1);
    ty = clamp_int(ty, 0, SCREEN_H - 1);

    data->x = tx;
    data->y = ty;
    data->pressed = true;

    return true;
}
