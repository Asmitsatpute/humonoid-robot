#include "vision_screen.h"

#include "graphics.h"
#include "label.h"
#include "panel.h"
#include "robot_state.h"

#include <stdio.h>
#include <string.h>

static bool last_camera_detected = false;
static bool last_frames_active = false;
static bool last_recognition_ready = false;
static bool last_face_detected = false;

static uint16_t last_database_count = 0;

static char last_guest[48] = "";

static void draw_status_row(
    int y,
    const char *label,
    const char *value,
    bool good
)
{
    label_draw(
        35,
        y,
        label,
        2,
        255,
        255,
        255
    );

    label_draw(
        260,
        y,
        value,
        2,
        good ? 0 : 255,
        good ? 255 : 60,
        good ? 80 : 60
    );
}

void vision_screen_draw(void)
{
    robot_state_t *state = robot_state_get();

    char database_text[32];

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
        "VISION",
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
        "CAMERA",
        state->camera_detected ?
            "CONNECTED" :
            "OFFLINE",
        state->camera_detected
    );

    draw_status_row(
        125,
        "FRAMES",
        state->camera_frames_active ?
            "ACTIVE" :
            "STOPPED",
        state->camera_frames_active
    );

    draw_status_row(
        155,
        "RECOGNITION",
        state->recognition_ready ?
            "READY" :
            "LOADING",
        state->recognition_ready
    );

    snprintf(
        database_text,
        sizeof(database_text),
        "%u FACES",
        state->vision_database_count
    );

    draw_status_row(
        185,
        "DATABASE",
        database_text,
        state->vision_database_count > 0
    );

    draw_status_row(
        215,
        "FACE",
        state->face_detected ?
            "DETECTED" :
            "NO FACE",
        state->face_detected
    );

    label_draw(
        35,
        245,
        "LAST GUEST",
        2,
        255,
        255,
        255
    );

    label_draw(
        205,
        245,
        state->vision_last_guest,
        2,
        0,
        188,
        212
    );

    last_camera_detected =
        state->camera_detected;

    last_frames_active =
        state->camera_frames_active;

    last_recognition_ready =
        state->recognition_ready;

    last_face_detected =
        state->face_detected;

    last_database_count =
        state->vision_database_count;

    strncpy(
        last_guest,
        state->vision_last_guest,
        sizeof(last_guest) - 1
    );

    last_guest[
        sizeof(last_guest) - 1
    ] = '\0';
}

void vision_screen_update(void)
{
    robot_state_t *state = robot_state_get();

    if (
        last_camera_detected !=
            state->camera_detected ||
        last_frames_active !=
            state->camera_frames_active ||
        last_recognition_ready !=
            state->recognition_ready ||
        last_face_detected !=
            state->face_detected ||
        last_database_count !=
            state->vision_database_count ||
        strcmp(
            last_guest,
            state->vision_last_guest
        ) != 0
    ) {
        vision_screen_draw();
    }
}
