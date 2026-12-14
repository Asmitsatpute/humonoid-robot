#include "navigation_screen.h"
#include "graphics.h"
#include "label.h"
#include "panel.h"

void navigation_screen_draw(void)
{
    gfx_fill_screen(0, 0, 0);
    panel_draw(10, 10, 460, 300, 0, 188, 212);

    label_draw(25, 25, "< BACK", 2, 255, 255, 255);
    label_draw_center(40, "NAVIGATION", 4, 0, 188, 212);

    gfx_draw_hline(20, 75, 440, 0, 188, 212);

    label_draw_center(145, "NAVIGATION SYSTEM", 3, 255, 255, 255);
    label_draw_center(190, "SLAM READY", 2, 0, 255, 80);
}
