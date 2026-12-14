#ifndef UI_MANAGER_H
#define UI_MANAGER_H

#include <stdint.h>

typedef enum
{
    SCREEN_BOOT,
    SCREEN_HOME,
    SCREEN_GUEST,

    SCREEN_CALIBRATION,

    SCREEN_MOTION,
    SCREEN_VISION,
    SCREEN_SPEECH,
    SCREEN_NAVIGATION,

    SCREEN_MAINTENANCE,
    SCREEN_DEBUG,
    SCREEN_ERROR

} ui_screen_t;

void ui_init(void);
void ui_show(ui_screen_t screen);
void ui_update(void);

void ui_boot_set_progress(int progress);
void ui_boot_set_status(const char *status);
void ui_boot_complete(void);

void ui_touch(uint16_t x, uint16_t y);
void ui_touch_release(void);

#endif
