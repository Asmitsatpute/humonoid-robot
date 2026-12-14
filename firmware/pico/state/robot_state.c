#include "robot_state.h"

#include <string.h>

static robot_state_t robot_state;

static void copy_text(char *destination, size_t destination_size, const char *source)
{
    if (source == NULL) {
        source = "";
    }

    strncpy(destination, source, destination_size - 1);
    destination[destination_size - 1] = '\0';
}

void robot_state_init(void)
{
    robot_state.battery_percent = 100;

    robot_state.hour = 0;
    robot_state.minute = 0;

    robot_state.wifi_connected = true;
    robot_state.can_connected = true;

    robot_state.motion = STATUS_LOADING;
    robot_state.vision = STATUS_LOADING;
    robot_state.speech = STATUS_LOADING;
    robot_state.navigation = STATUS_ONLINE;

    copy_text(
        robot_state.greeting,
        sizeof(robot_state.greeting),
        "GOOD MORNING"
    );

    copy_text(
        robot_state.subtitle,
        sizeof(robot_state.subtitle),
        "READY TO ASSIST"
    );

    copy_text(
        robot_state.system_status,
        sizeof(robot_state.system_status),
        "STATUS : READY"
    );

    copy_text(
        robot_state.wifi_ssid,
        sizeof(robot_state.wifi_ssid),
        "UNKNOWN"
    );

    copy_text(
        robot_state.ip_address,
        sizeof(robot_state.ip_address),
        "0.0.0.0"
    );

    copy_text(
        robot_state.jetson_status,
        sizeof(robot_state.jetson_status),
        "WAITING"
    );

    copy_text(
        robot_state.usb_status,
        sizeof(robot_state.usb_status),
        "READY"
    );

    copy_text(
        robot_state.firmware_version,
        sizeof(robot_state.firmware_version),
        "V1.0"
    );

    /* Vision diagnostics */
    robot_state.camera_detected = false;
    robot_state.camera_frames_active = false;
    robot_state.recognition_ready = false;
    robot_state.face_detected = false;
    robot_state.vision_database_count = 0;

    copy_text(
        robot_state.vision_last_guest,
        sizeof(robot_state.vision_last_guest),
        "NONE"
    );

    /* Motion diagnostics */
    robot_state.motion_controller_connected = false;
    robot_state.motion_driver_ready = false;
    robot_state.motion_servos_enabled = false;

    copy_text(
        robot_state.motion_active,
        sizeof(robot_state.motion_active),
        "IDLE"
    );

    copy_text(
        robot_state.motion_sequence_status,
        sizeof(robot_state.motion_sequence_status),
        "IDLE"
    );

    copy_text(
        robot_state.motion_last_command,
        sizeof(robot_state.motion_last_command),
        "NONE"
    );

    /* Speech diagnostics */
    robot_state.speech_output_connected = false;
    robot_state.speech_tts_ready = false;
    robot_state.speech_playing = false;
    robot_state.speech_volume = 100;

    copy_text(
        robot_state.speech_device,
        sizeof(robot_state.speech_device),
        "NONE"
    );

    copy_text(
        robot_state.speech_last_phrase,
        sizeof(robot_state.speech_last_phrase),
        "NONE"
    );
}

robot_state_t *robot_state_get(void)
{
    return &robot_state;
}

void robot_state_set_time(uint8_t hour, uint8_t minute)
{
    robot_state.hour = hour;
    robot_state.minute = minute;
}

void robot_state_set_wifi(const char *ssid)
{
    copy_text(
        robot_state.wifi_ssid,
        sizeof(robot_state.wifi_ssid),
        ssid
    );

    robot_state.wifi_connected =
        strcmp(robot_state.wifi_ssid, "DISCONNECTED") != 0;
}

void robot_state_set_ip(const char *ip)
{
    copy_text(
        robot_state.ip_address,
        sizeof(robot_state.ip_address),
        ip
    );
}

void robot_state_set_jetson(const char *status)
{
    copy_text(
        robot_state.jetson_status,
        sizeof(robot_state.jetson_status),
        status
    );
}

void robot_state_set_usb(const char *status)
{
    copy_text(
        robot_state.usb_status,
        sizeof(robot_state.usb_status),
        status
    );
}

/* Vision setters */

void robot_state_set_camera_detected(bool detected)
{
    robot_state.camera_detected = detected;
}

void robot_state_set_camera_frames_active(bool active)
{
    robot_state.camera_frames_active = active;
}

void robot_state_set_recognition_ready(bool ready)
{
    robot_state.recognition_ready = ready;
    robot_state.vision = ready ? STATUS_ONLINE : STATUS_LOADING;
}

void robot_state_set_face_detected(bool detected)
{
    robot_state.face_detected = detected;
}

void robot_state_set_vision_database_count(uint16_t count)
{
    robot_state.vision_database_count = count;
}

void robot_state_set_vision_last_guest(const char *name)
{
    if (name == NULL || name[0] == '\0') {
        name = "NONE";
    }

    copy_text(
        robot_state.vision_last_guest,
        sizeof(robot_state.vision_last_guest),
        name
    );
}

/* Motion setters */

void robot_state_set_motion_controller_connected(bool connected)
{
    robot_state.motion_controller_connected = connected;

    if (!connected) {
        robot_state.motion = STATUS_OFFLINE;
    }
}

void robot_state_set_motion_driver_ready(bool ready)
{
    robot_state.motion_driver_ready = ready;

    if (ready && robot_state.motion_controller_connected) {
        robot_state.motion = STATUS_ONLINE;
    } else if (!ready) {
        robot_state.motion = STATUS_LOADING;
    }
}

void robot_state_set_motion_servos_enabled(bool enabled)
{
    robot_state.motion_servos_enabled = enabled;
}

void robot_state_set_motion_active(const char *motion_name)
{
    copy_text(
        robot_state.motion_active,
        sizeof(robot_state.motion_active),
        motion_name
    );
}

void robot_state_set_motion_sequence_status(const char *status)
{
    copy_text(
        robot_state.motion_sequence_status,
        sizeof(robot_state.motion_sequence_status),
        status
    );
}

void robot_state_set_motion_last_command(const char *command)
{
    copy_text(
        robot_state.motion_last_command,
        sizeof(robot_state.motion_last_command),
        command
    );
}

/* Speech setters */

void robot_state_set_speech_output_connected(bool connected)
{
    robot_state.speech_output_connected = connected;

    if (!connected) {
        robot_state.speech = STATUS_OFFLINE;
    }
}

void robot_state_set_speech_tts_ready(bool ready)
{
    robot_state.speech_tts_ready = ready;

    if (ready && robot_state.speech_output_connected) {
        robot_state.speech = STATUS_ONLINE;
    } else if (!ready) {
        robot_state.speech = STATUS_LOADING;
    }
}

void robot_state_set_speech_playing(bool playing)
{
    robot_state.speech_playing = playing;
}

void robot_state_set_speech_volume(uint8_t volume)
{
    if (volume > 100) {
        volume = 100;
    }

    robot_state.speech_volume = volume;
}

void robot_state_set_speech_device(const char *device)
{
    copy_text(
        robot_state.speech_device,
        sizeof(robot_state.speech_device),
        device
    );
}

void robot_state_set_speech_last_phrase(const char *phrase)
{
    if (phrase == NULL || phrase[0] == '\0') {
        phrase = "NONE";
    }

    copy_text(
        robot_state.speech_last_phrase,
        sizeof(robot_state.speech_last_phrase),
        phrase
    );
}
