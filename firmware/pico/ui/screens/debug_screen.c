#include "debug_screen.h"
#include "graphics.h"
#include "label.h"
#include "panel.h"
#include "robot_state.h"

void debug_screen_draw(void)
{
    robot_state_t *state = robot_state_get();

    gfx_fill_screen(0, 0, 0);
    panel_draw(10, 10, 460, 300, 0, 188, 212);

    label_draw(25, 25, "< BACK", 2, 255, 255, 255);
    label_draw_center(40, "NETWORK", 4, 0, 188, 212);

    gfx_draw_hline(20, 75, 440, 0, 188, 212);

    label_draw(55, 120, "CONNECTED WIFI", 2, 255, 255, 255);
    label_draw(55, 155, state->wifi_ssid, 2, 0, 255, 80);

    label_draw(55, 205, "STATUS : CONNECTED", 2, 0, 255, 80);
    label_draw(55, 235, "INTERNET : AVAILABLE", 2, 0, 188, 212);
}
