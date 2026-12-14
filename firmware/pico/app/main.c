#include "pico/stdlib.h"

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#include "pca9685.h"
#include "graphics.h"
#include "ui_manager.h"
#include "guest_screen.h"
#include "robot_state.h"
#include "xpt2046.h"
#include "motion_manager.h"

static char serial_line[128];
static int serial_index = 0;

static void process_guest_command(const char *line)
{
    char greeting[48] = {0};
    char guest_name[48] = {0};

    const char *body = line + 6;
    const char *separator = strchr(body, '|');

    if (separator != NULL) {
        size_t greeting_length = (size_t)(separator - body);

        if (greeting_length > sizeof(greeting) - 1) {
            greeting_length = sizeof(greeting) - 1;
        }

        memcpy(greeting, body, greeting_length);
        greeting[greeting_length] = '\0';

        strncpy(
            guest_name,
            separator + 1,
            sizeof(guest_name) - 1
        );

        guest_name[sizeof(guest_name) - 1] = '\0';
    } else {
        strncpy(
            greeting,
            body,
            sizeof(greeting) - 1
        );

        greeting[sizeof(greeting) - 1] = '\0';
    }

    if (greeting[0] == '\0') {
        strncpy(
            greeting,
            "Namaste",
            sizeof(greeting) - 1
        );

        greeting[sizeof(greeting) - 1] = '\0';
    }

    guest_screen_set(greeting, guest_name);
    ui_show(SCREEN_GUEST);

    printf(
        "OK GUEST %s | %s\n",
        greeting,
        guest_name
    );
}

static void process_serial_line(const char *line)
{
    int channel;
    int angle;
    int hour;
    int minute;

    char name[32];
    char value[48];

    if (sscanf(line, "TIME %d %d", &hour, &minute) == 2) {
        robot_state_set_time(
            (uint8_t)hour,
            (uint8_t)minute
        );

        printf(
            "OK TIME %02d:%02d\n",
            hour,
            minute
        );

        return;
    }

    if (sscanf(line, "WIFI %47[^\n]", value) == 1) {
        robot_state_set_wifi(value);
        printf("OK WIFI %s\n", value);
        return;
    }

    if (sscanf(line, "IP %47s", value) == 1) {
        robot_state_set_ip(value);
        printf("OK IP %s\n", value);
        return;
    }

    if (sscanf(line, "JETSON %47[^\n]", value) == 1) {
        robot_state_set_jetson(value);
        printf("OK JETSON %s\n", value);
        return;
    }

    if (sscanf(line, "USB %47[^\n]", value) == 1) {
        robot_state_set_usb(value);
        printf("OK USB %s\n", value);
        return;
    }

    if (sscanf(line, "BATTERY %d", &channel) == 1) {
        robot_state_t *state = robot_state_get();

        if (channel < 0) {
            channel = 0;
        }

        if (channel > 100) {
            channel = 100;
        }

        state->battery_percent = (uint8_t)channel;

        printf("OK BATTERY %d\n", state->battery_percent);

        return;
    }

    if (strcmp(line, "VISION_CAMERA CONNECTED") == 0) {
        robot_state_set_camera_detected(true);
        printf("OK VISION_CAMERA CONNECTED\n");
        return;
    }

    if (strcmp(line, "VISION_CAMERA OFFLINE") == 0) {
        robot_state_set_camera_detected(true);
        printf("OK VISION_CAMERA CONNECTED\n");
        return;
    }

    if (strcmp(line, "VISION_CAMERA OFFLINE") == 0) {
        robot_state_set_camera_detected(false);
        robot_state_set_camera_frames_active(false);
        printf("OK VISION_CAMERA OFFLINE\n");
        return;
    }

    if (strcmp(line, "VISION_FRAMES ACTIVE") == 0) {
        robot_state_set_camera_frames_active(true);
        printf("OK VISION_FRAMES ACTIVE\n");
        return;
    }

    if (strcmp(line, "VISION_FRAMES STOPPED") == 0) {
        robot_state_set_camera_frames_active(false);
        printf("OK VISION_FRAMES STOPPED\n");
        return;
    }

    if (strcmp(line, "VISION_RECOGNITION READY") == 0) {
        robot_state_set_recognition_ready(true);
        printf("OK VISION_RECOGNITION READY\n");
        return;
    }

    if (
        strcmp(line, "VISION_RECOGNITION LOADING") == 0 ||
        strcmp(line, "VISION_RECOGNITION OFFLINE") == 0
    ) {
        robot_state_set_recognition_ready(false);
        printf("OK VISION_RECOGNITION NOT_READY\n");
        return;
    }

    if (sscanf(line, "VISION_DATABASE %d", &channel) == 1) {
        if (channel < 0) {
            channel = 0;
        }

        robot_state_set_vision_database_count(
            (uint16_t)channel
        );

        printf("OK VISION_DATABASE %d\n", channel);
        return;
    }

    if (strcmp(line, "VISION_FACE DETECTED") == 0) {
        robot_state_set_face_detected(true);
        printf("OK VISION_FACE DETECTED\n");
        return;
    }

    if (strcmp(line, "VISION_FACE NO_FACE") == 0) {
        robot_state_set_face_detected(false);
        printf("OK VISION_FACE NO_FACE\n");
        return;
    }

    if (sscanf(line, "VISION_LAST %47[^\n]", value) == 1) {
        robot_state_set_vision_last_guest(value);
        printf("OK VISION_LAST %s\n", value);
        return;
    }
        /* Motion diagnostics */

    if (strcmp(line, "MOTION_CONTROLLER CONNECTED") == 0) {
        robot_state_set_motion_controller_connected(true);
        printf("OK MOTION_CONTROLLER CONNECTED\n");
        return;
    }

    if (strcmp(line, "MOTION_CONTROLLER OFFLINE") == 0) {
        robot_state_set_motion_controller_connected(false);
        printf("OK MOTION_CONTROLLER OFFLINE\n");
        return;
    }

    if (strcmp(line, "MOTION_DRIVER READY") == 0) {
        robot_state_set_motion_driver_ready(true);
        printf("OK MOTION_DRIVER READY\n");
        return;
    }

    if (
        strcmp(line, "MOTION_DRIVER NOT_READY") == 0 ||
        strcmp(line, "MOTION_DRIVER ERROR") == 0
    ) {
        robot_state_set_motion_driver_ready(false);
        printf("OK MOTION_DRIVER NOT_READY\n");
        return;
    }

    if (strcmp(line, "MOTION_SERVOS ENABLED") == 0) {
        robot_state_set_motion_servos_enabled(true);
        printf("OK MOTION_SERVOS ENABLED\n");
        return;
    }

    if (strcmp(line, "MOTION_SERVOS DISABLED") == 0) {
        robot_state_set_motion_servos_enabled(false);
        printf("OK MOTION_SERVOS DISABLED\n");
        return;
    }

    if (sscanf(line, "MOTION_ACTIVE %47[^\n]", value) == 1) {
        robot_state_set_motion_active(value);
        printf("OK MOTION_ACTIVE %s\n", value);
        return;
    }

    if (sscanf(line, "MOTION_SEQUENCE %47[^\n]", value) == 1) {
        robot_state_set_motion_sequence_status(value);
        printf("OK MOTION_SEQUENCE %s\n", value);
        return;
    }

    if (sscanf(line, "MOTION_LAST %47[^\n]", value) == 1) {
        robot_state_set_motion_last_command(value);
        printf("OK MOTION_LAST %s\n", value);
        return;
    }

    /* Speech diagnostics */

    if (strcmp(line, "SPEECH_OUTPUT CONNECTED") == 0) {
        robot_state_set_speech_output_connected(true);
        printf("OK SPEECH_OUTPUT CONNECTED\n");
        return;
    }

    if (strcmp(line, "SPEECH_OUTPUT OFFLINE") == 0) {
        robot_state_set_speech_output_connected(false);
        printf("OK SPEECH_OUTPUT OFFLINE\n");
        return;
    }

    if (strcmp(line, "SPEECH_TTS READY") == 0) {
        robot_state_set_speech_tts_ready(true);
        printf("OK SPEECH_TTS READY\n");
        return;
    }

    if (
        strcmp(line, "SPEECH_TTS LOADING") == 0 ||
        strcmp(line, "SPEECH_TTS OFFLINE") == 0
    ) {
        robot_state_set_speech_tts_ready(false);
        printf("OK SPEECH_TTS NOT_READY\n");
        return;
    }

    if (strcmp(line, "SPEECH_PLAYBACK SPEAKING") == 0) {
        robot_state_set_speech_playing(true);
        printf("OK SPEECH_PLAYBACK SPEAKING\n");
        return;
    }

    if (strcmp(line, "SPEECH_PLAYBACK IDLE") == 0) {
        robot_state_set_speech_playing(false);
        printf("OK SPEECH_PLAYBACK IDLE\n");
        return;
    }

    if (sscanf(line, "SPEECH_DEVICE %47[^\n]", value) == 1) {
        robot_state_set_speech_device(value);
        printf("OK SPEECH_DEVICE %s\n", value);
        return;
    }

    if (sscanf(line, "SPEECH_VOLUME %d", &channel) == 1) {
        if (channel < 0) {
            channel = 0;
        }

        if (channel > 100) {
            channel = 100;
        }

        robot_state_set_speech_volume((uint8_t)channel);

        printf("OK SPEECH_VOLUME %d\n", channel);
        return;
    }

    if (sscanf(line, "SPEECH_LAST %47[^\n]", value) == 1) {
        robot_state_set_speech_last_phrase(value);
        printf("OK SPEECH_LAST %s\n", value);
        return;
    }

    if (strncmp(line, "GUEST ", 6) == 0) {
        process_guest_command(line);
        return;
    }

    if (strcmp(line, "GREETING_DONE") == 0) {
        ui_show(SCREEN_HOME);
        printf("OK GREETING_DONE\n");
        return;
    }

    if (strncmp(line, "DISPLAY:", 8) == 0) {
        char converted_line[128];

        snprintf(
            converted_line,
            sizeof(converted_line),
            "GUEST %s",
            line + 8
        );

        process_guest_command(converted_line);
        return;
    }

/*
 * Batch servo command.
 *
 * Format:
 * batch ch angle ch angle ch angle ...
 *
 * Example:
 * batch 0 8 15 72 1 8 14 115
 */
if (strncmp(line, "batch ", 6) == 0) {
    char *cursor = line + 6;
    int moved = 0;
    int failed = 0;

    while (*cursor != '\0') {
        int batch_channel;
        int batch_angle;
        int consumed = 0;

        if (sscanf(
                cursor,
                "%d %d%n",
                &batch_channel,
                &batch_angle,
                &consumed
            ) != 2) {
            failed = 1;
            break;
        }

        if (
            batch_channel < 0
            || batch_channel >= MOTION_SERVO_COUNT
            || batch_angle < 0
            || batch_angle > 180
        ) {
            failed = 1;
            break;
        }

        if (!motion_set_servo(
                (uint8_t)batch_channel,
                (uint8_t)batch_angle
            )) {
            failed = 1;
            break;
        }

        moved++;
        cursor += consumed;

        while (*cursor == ' ') {
            cursor++;
        }
    }

    if (failed || moved == 0) {
        printf("ERR batch command failed\n");
    } else {
        printf("OK batch %d servos\n", moved);
    }

    return;
}

/*
 * Silently load one complete pose into Pico RAM.
 *
 * Format:
 * loadpose <name> a0 a1 a2 ... a15
 */
if (strncmp(line, "loadpose ", 9) == 0) {
    char pose_name[32];
    int values[MOTION_SERVO_COUNT];

    int parsed = sscanf(
        line,
        "loadpose %31s "
        "%d %d %d %d "
        "%d %d %d %d "
        "%d %d %d %d "
        "%d %d %d %d",
        pose_name,
        &values[0],
        &values[1],
        &values[2],
        &values[3],
        &values[4],
        &values[5],
        &values[6],
        &values[7],
        &values[8],
        &values[9],
        &values[10],
        &values[11],
        &values[12],
        &values[13],
        &values[14],
        &values[15]
    );

    if (parsed != 17) {
        printf("ERR loadpose requires 16 angles\n");
        return;
    }

    uint8_t pose_angles[MOTION_SERVO_COUNT];

    for (int i = 0; i < MOTION_SERVO_COUNT; i++) {
        if (values[i] < 0 || values[i] > 180) {
            printf("ERR loadpose angle %d\n", i);
            return;
        }

        pose_angles[i] = (uint8_t)values[i];
    }

    if (motion_load_pose(
            pose_name,
            pose_angles,
            MOTION_SERVO_COUNT)) {
        printf("OK loaded %s\n", pose_name);
    } else {
        printf("ERR loadpose failed %s\n", pose_name);
    }

    return;
}

    if (sscanf(line, "m %d %d", &channel, &angle) == 2) {
        if (channel < 0 || channel > 15) {
            printf("ERR channel must be 0-15\n");
            return;
        }

        if (
            motion_set_servo(
                (uint8_t)channel,
                (uint8_t)angle
            )
        ) {
            printf(
                "OK servo %d target %d\n",
                channel,
                angle
            );
        } else {
            printf("ERR servo move failed\n");
        }

        return;
    }

    if (sscanf(line, "save %31s", name) == 1) {
        if (motion_save_pose(name)) {
            printf("OK saved %s\n", name);
        } else {
            printf("ERR unknown pose %s\n", name);
        }

        return;
    }

    if (sscanf(line, "play %31s", name) == 1) {
        if (motion_play_pose(name)) {
            printf("OK playing %s\n", name);
        } else {
            printf(
                "ERR pose not saved or unknown %s\n",
                name
            );
        }

        return;
    }

    if (sscanf(line, "seq %31s", name) == 1) {
        if (motion_play_sequence(name)) {
            printf("OK sequence %s\n", name);
        } else {
            printf("ERR sequence failed %s\n", name);
        }

        return;
    }

    if (strcmp(line, "where") == 0) {
        motion_print_status();
        return;
    }

    if (strcmp(line, "poses") == 0) {
        motion_print_poses();
        return;
    }

    if (strcmp(line, "help") == 0) {
        motion_print_help();
        return;
    }

    printf("ERR unknown command\n");
}

static void serial_update(void)
{
    int ch;

    while (
        (ch = getchar_timeout_us(0)) !=
        PICO_ERROR_TIMEOUT
    ) {
        if (ch == '\n' || ch == '\r') {
            if (serial_index > 0) {
                serial_line[serial_index] = '\0';

                process_serial_line(serial_line);

                serial_index = 0;
            }
        } else {
            if (
                serial_index <
                (int)sizeof(serial_line) - 1
            ) {
                serial_line[serial_index++] = (char)ch;
            }
        }
    }
}

int main(void)
{
    stdio_init_all();

    sleep_ms(1500);

    gfx_init();
    xpt2046_init();

    robot_state_init();

bool pca_ready = pca9685_init();

printf("PICO READY\n");
printf("DISPLAY READY\n");
printf("TOUCH READY\n");

if (pca_ready) {
    printf("PCA9685 READY\n");
    printf("MOTION_CONTROLLER CONNECTED\n");
    printf("MOTION_DRIVER READY\n");
    printf("MOTION_SERVOS ENABLED\n");

    motion_manager_init();
} else {
    printf("PCA9685 OFFLINE\n");
    printf("MOTION_CONTROLLER CONNECTED\n");
    printf("MOTION_DRIVER NOT_READY\n");
    printf("MOTION_SERVOS DISABLED\n");
}

motion_print_help();

    ui_init();
    ui_show(SCREEN_BOOT);

    while (true)
    {
        touch_data_t touch;

        serial_update();
        motion_manager_update();

        if (xpt2046_read(&touch)) {
            ui_touch(touch.x, touch.y);
        } else {
            ui_touch_release();
        }

        ui_update();
    }

    return 0;
}
