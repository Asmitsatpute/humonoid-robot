#include "guest_screen.h"

#include "graphics.h"
#include "label.h"
#include "panel.h"

#include <string.h>

static char guest_greeting[48] = "NAMASTE";
static char guest_name[48] = "";

void guest_screen_set(const char *greeting, const char *name)
{
    if (greeting == NULL || greeting[0] == '\0')
        greeting = "NAMASTE";

    if (name == NULL)
        name = "";

    strncpy(guest_greeting, greeting, sizeof(guest_greeting) - 1);
    guest_greeting[sizeof(guest_greeting) - 1] = '\0';

    strncpy(guest_name, name, sizeof(guest_name) - 1);
    guest_name[sizeof(guest_name) - 1] = '\0';
}

void guest_screen_draw(void)
{
    gfx_fill_screen(0, 0, 0);

    panel_draw(10, 10, 460, 300, 0, 188, 212);

    label_draw_center(40, "SIMU-ONE", 3, 0, 188, 212);

    gfx_draw_hline(20, 75, 440, 0, 188, 212);

    label_draw_center(120, guest_greeting, 4, 255, 255, 255);

    if (guest_name[0] != '\0')
    {
        label_draw_center(185, guest_name, 3, 0, 255, 80);
    }

    label_draw_center(
        255,
        "To Simusoft Technologies Pvt.Ltd.",
        2,
        0,
        188,
        212
    );
}
