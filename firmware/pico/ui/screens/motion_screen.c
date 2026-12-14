#include "motion_screen.h"

#include "graphics.h"
#include "label.h"
#include "panel.h"
#include "robot_state.h"

#include <string.h>

static bool last_controller_connected = false;
static bool last_driver_ready = false;
static bool last_servos_enabled = false;

static char last_active_motion[48] = "";
static char last_sequence_status[24] = "";
static char last_command[48] = "";

static void draw_status_row(
    int y,
    const char *title,
    const char *value,
    bool good
)
{
    label_draw(
        35,
        y,
        title,
        2,
        255,
        255,
        255
    );

    label_draw(
        250,
        y,
        value,
        2,
        good ? 0 : 255,
        good ? 255 : 60,
        good ? 80 : 60
    );
}

void motion_screen_draw(void)
{
    robot_state_t *state = robot_state_get();

    gfx_fill_screen(0, 0, 0);

    panel_draw(
        10,
        10,
        460,
        300,
        0,
        188,
        212
    );

    label_draw(
        25,
        25,
        "< BACK",
        2,
        255,
        255,
        255
    );

    label_draw_center(
        40,
        "MOTION",
        4,
        0,
        188,
        212
    );

    gfx_draw_hline(
        20,
        75,
        440,
        0,
        188,
        212
    );

    draw_status_row(
        95,
        "CONTROLLER",
        state->motion_controller_connected ?
            "CONNECTED" :
            "OFFLINE",
        state->motion_controller_connected
    );

    draw_status_row(
        125,
        "PCA9685",
        state->motion_driver_ready ?
            "READY" :
            "NOT READY",
        state->motion_driver_ready
    );

    draw_status_row(
        155,
        "SERVOS",
        state->motion_servos_enabled ?
            "ENABLED" :
            "DISABLED",
        state->motion_servos_enabled
    );

    label_draw(
        35,
        190,
        "ACTIVE",
        2,
        255,
        255,
        255
    );

    label_draw(
        180,
        190,
        state->motion_active,
        2,
        0,
        188,
        212
    );

    label_draw(
        35,
        220,
        "SEQUENCE",
        2,
        255,
        255,
        255
    );

    label_draw(
        180,
        220,
        state->motion_sequence_status,
        2,
        0,
        188,
        212
    );

    label_draw(
        35,
        250,
        "LAST CMD",
        2,
        255,
        255,
        255
    );

    label_draw(
        180,
        250,
        state->motion_last_command,
        2,
        0,
        188,
        212
    );

    last_controller_connected =
        state->motion_controller_connected;

    last_driver_ready =
        state->motion_driver_ready;

    last_servos_enabled =
        state->motion_servos_enabled;

    strncpy(
        last_active_motion,
        state->motion_active,
        sizeof(last_active_motion) - 1
    );

    last_active_motion[
        sizeof(last_active_motion) - 1
    ] = '\0';

    strncpy(
        last_sequence_status,
        state->motion_sequence_status,
        sizeof(last_sequence_status) - 1
    );

    last_sequence_status[
        sizeof(last_sequence_status) - 1
    ] = '\0';

    strncpy(
        last_command,
        state->motion_last_command,
        sizeof(last_command) - 1
    );

    last_command[
        sizeof(last_command) - 1
    ] = '\0';
}

void motion_screen_update(void)
{
    robot_state_t *state = robot_state_get();

    if (
        last_controller_connected !=
            state->motion_controller_connected ||
        last_driver_ready !=
            state->motion_driver_ready ||
        last_servos_enabled !=
            state->motion_servos_enabled ||
        strcmp(
            last_active_motion,
            state->motion_active
        ) != 0 ||
        strcmp(
            last_sequence_status,
            state->motion_sequence_status
        ) != 0 ||
        strcmp(
            last_command,
            state->motion_last_command
        ) != 0
    ) {
        motion_screen_draw();
    }
}
