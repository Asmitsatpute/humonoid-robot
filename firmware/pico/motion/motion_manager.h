#ifndef MOTION_MANAGER_H
#define MOTION_MANAGER_H

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#define MOTION_SERVO_COUNT 16

void motion_manager_init(void);
void motion_manager_update(void);

bool motion_set_servo(
    uint8_t channel,
    uint8_t angle
);

bool motion_save_pose(
    const char *name
);

bool motion_play_pose(
    const char *name
);

bool motion_play_sequence(
    const char *name
);

/* Motion Studio functions */
void motion_print_status(void);
void motion_print_poses(void);

bool motion_set_limit(
    uint8_t channel,
    uint8_t min,
    uint8_t max
);

bool motion_set_speed(
    uint16_t delay_ms
);

/* Synchronized multi-servo movement */
bool motion_move_sync(
    const uint8_t *channels,
    const uint8_t *angles,
    size_t count,
    uint32_t duration_ms
);

void motion_print_help(void);

bool motion_load_pose(
    const char *name,
    const uint8_t *angles,
    size_t count
);

bool motion_stop(void);

#endif
