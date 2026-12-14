#include "pca9685.h"

#include "hardware/i2c.h"
#include "pico/stdlib.h"

#define PCA9685_ADDR       0x40
#define PCA9685_MODE1      0x00
#define PCA9685_PRESCALE   0xFE
#define PCA9685_LED0_ON_L  0x06

#define PCA9685_I2C_PORT   i2c0
#define PCA9685_I2C_SDA    4
#define PCA9685_I2C_SCL    5

static bool pca9685_ready = false;

static bool write_reg(uint8_t reg, uint8_t value)
{
    uint8_t data[2] = {
        reg,
        value
    };

    int result = i2c_write_blocking(
        PCA9685_I2C_PORT,
        PCA9685_ADDR,
        data,
        2,
        false
    );

    return result == 2;
}

bool pca9685_is_connected(void)
{
    uint8_t reg = PCA9685_MODE1;
    uint8_t value = 0;

    int result = i2c_write_blocking(
        PCA9685_I2C_PORT,
        PCA9685_ADDR,
        &reg,
        1,
        true
    );

    if (result != 1) {
        return false;
    }

    result = i2c_read_blocking(
        PCA9685_I2C_PORT,
        PCA9685_ADDR,
        &value,
        1,
        false
    );

    return result == 1;
}

bool pca9685_init(void)
{
    pca9685_ready = false;

    i2c_init(
        PCA9685_I2C_PORT,
        100000
    );

    gpio_set_function(
        PCA9685_I2C_SDA,
        GPIO_FUNC_I2C
    );

    gpio_set_function(
        PCA9685_I2C_SCL,
        GPIO_FUNC_I2C
    );

    gpio_pull_up(PCA9685_I2C_SDA);
    gpio_pull_up(PCA9685_I2C_SCL);

    sleep_ms(20);

    if (!pca9685_is_connected()) {
        return false;
    }

    /*
     * Enter sleep mode before changing prescale.
     */
    if (!write_reg(PCA9685_MODE1, 0x10)) {
        return false;
    }

    /*
     * Prescale 121 gives approximately 50 Hz.
     */
    if (!write_reg(PCA9685_PRESCALE, 121)) {
        return false;
    }

    /*
     * Restart using auto-increment mode.
     */
    if (!write_reg(PCA9685_MODE1, 0x20)) {
        return false;
    }

    sleep_ms(20);

    pca9685_ready = pca9685_is_connected();

    return pca9685_ready;
}

void pca9685_set_pwm(
    uint8_t channel,
    uint16_t on,
    uint16_t off
)
{
    if (!pca9685_ready) {
        return;
    }

    if (channel >= 16) {
        return;
    }

    uint8_t reg =
        PCA9685_LED0_ON_L + (4 * channel);

    uint8_t data[5];

    data[0] = reg;
    data[1] = on & 0xFF;
    data[2] = (on >> 8) & 0x0F;
    data[3] = off & 0xFF;
    data[4] = (off >> 8) & 0x0F;

    int result = i2c_write_blocking(
        PCA9685_I2C_PORT,
        PCA9685_ADDR,
        data,
        5,
        false
    );

    if (result != 5) {
        pca9685_ready = false;
    }
}

void pca9685_set_servo_angle(
    uint8_t channel,
    uint8_t angle
)
{
    if (!pca9685_ready) {
        return;
    }

    if (angle > 180) {
        angle = 180;
    }

    const uint16_t min_pulse = 120;
    const uint16_t max_pulse = 520;

    uint16_t pulse =
        min_pulse +
        (
            (uint32_t)angle *
            (max_pulse - min_pulse)
        ) / 180;

    pca9685_set_pwm(
        channel,
        0,
        pulse
    );
}
