#ifndef ROBOT_STATE_H
#define ROBOT_STATE_H

#include <stdint.h>
#include <stdbool.h>

typedef enum
{
    STATUS_OFFLINE,
    STATUS_LOADING,
    STATUS_ONLINE,
    STATUS_ERROR
} module_status_t;

typedef struct
{
    uint8_t battery_percent;

    uint8_t hour;
    uint8_t minute;

    bool wifi_connected;
    bool can_connected;

    module_status_t motion;
    module_status_t vision;
    module_status_t speech;
    module_status_t navigation;

    char greeting[32];
    char subtitle[40];
    char system_status[48];

    char wifi_ssid[40];
    char ip_address[24];
    char jetson_status[20];
    char usb_status[20];
    char firmware_version[16];

    /* Vision diagnostics */
    bool camera_detected;
    bool camera_frames_active;
    bool recognition_ready;
    bool face_detected;

    uint16_t vision_database_count;
    char vision_last_guest[48];

    /* Motion diagnostics */
    bool motion_controller_connected;
    bool motion_driver_ready;
    bool motion_servos_enabled;

    char motion_active[48];
    char motion_sequence_status[24];
    char motion_last_command[48];

    /* Speech diagnostics */
    bool speech_output_connected;
    bool speech_tts_ready;
    bool speech_playing;

    uint8_t speech_volume;

    char speech_device[32];
    char speech_last_phrase[64];

} robot_state_t;

void robot_state_init(void);
robot_state_t *robot_state_get(void);

void robot_state_set_time(uint8_t hour, uint8_t minute);
void robot_state_set_wifi(const char *ssid);
void robot_state_set_ip(const char *ip);
void robot_state_set_jetson(const char *status);
void robot_state_set_usb(const char *status);

/* Vision diagnostics setters */
void robot_state_set_camera_detected(bool detected);
void robot_state_set_camera_frames_active(bool active);
void robot_state_set_recognition_ready(bool ready);
void robot_state_set_face_detected(bool detected);
void robot_state_set_vision_database_count(uint16_t count);
void robot_state_set_vision_last_guest(const char *name);

/* Motion diagnostics setters */
void robot_state_set_motion_controller_connected(bool connected);
void robot_state_set_motion_driver_ready(bool ready);
void robot_state_set_motion_servos_enabled(bool enabled);
void robot_state_set_motion_active(const char *motion_name);
void robot_state_set_motion_sequence_status(const char *status);
void robot_state_set_motion_last_command(const char *command);

/* Speech diagnostics setters */
void robot_state_set_speech_output_connected(bool connected);
void robot_state_set_speech_tts_ready(bool ready);
void robot_state_set_speech_playing(bool playing);
void robot_state_set_speech_volume(uint8_t volume);
void robot_state_set_speech_device(const char *device);
void robot_state_set_speech_last_phrase(const char *phrase);

#endif
