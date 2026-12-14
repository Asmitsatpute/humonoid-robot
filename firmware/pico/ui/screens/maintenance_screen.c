#include "maintenance_screen.h"
#include "graphics.h"
#include "label.h"
#include "panel.h"
#include "robot_state.h"

void maintenance_screen_draw(void)
{
    robot_state_t *state = robot_state_get();

    gfx_fill_screen(0, 0, 0);
    panel_draw(10, 10, 460, 300, 255, 160, 0);

    label_draw(25, 25, "< BACK", 2, 255, 255, 255);
    label_draw_center(35, "MAINTENANCE", 3, 255, 160, 0);

    gfx_draw_hline(20, 70, 440, 255, 160, 0);

    label_draw_center(88, "MOTION LOCKED", 3, 255, 40, 40);

    label_draw(35, 125, "IP:", 2, 255, 255, 255);
    label_draw(155, 125, state->ip_address, 2, 0, 255, 80);

    label_draw(35, 150, "USER:", 2, 255, 255, 255);
    label_draw(155, 150, "VIVEK", 2, 255, 255, 255);

    label_draw(35, 175, "JETSON:", 2, 255, 255, 255);
    label_draw(155, 175, state->jetson_status, 2, 0, 255, 80);

    label_draw(35, 200, "USB:", 2, 255, 255, 255);
    label_draw(155, 200, state->usb_status, 2, 0, 255, 80);

    label_draw(35, 225, "SERVO:", 2, 255, 255, 255);
    label_draw(155, 225, "DISABLED", 2, 255, 40, 40);

    label_draw(35, 250, "FW:", 2, 255, 255, 255);
    label_draw(155, 250, state->firmware_version, 2, 0, 188, 212);
}
