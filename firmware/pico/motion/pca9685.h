#ifndef PCA9685_H
#define PCA9685_H

#include <stdbool.h>
#include <stdint.h>

/*
 * Initializes I2C and the PCA9685.
 *
 * Returns true only when the PCA9685 responds
 * correctly after initialization.
 */
bool pca9685_init(void);

bool pca9685_is_connected(void);

void pca9685_set_pwm(
    uint8_t channel,
    uint16_t on,
    uint16_t off
);

void pca9685_set_servo_angle(
    uint8_t channel,
    uint8_t angle
);

#endif
