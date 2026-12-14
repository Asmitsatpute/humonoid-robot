#include "boot_screen.h"
#include "graphics.h"
#include "label.h"
#include "panel.h"
#include <stdio.h>

static int last_progress = -1;

static void draw_progress_outline(void)
{
    gfx_draw_rect(90, 190, 300, 26, 0, 188, 212);
}

void boot_screen_draw_static(void)
{
    gfx_fill_screen(0, 0, 0);

    panel_draw(10, 10, 460, 300, 0, 188, 212);

    label_draw(335, 28, "SIMUSOFT", 2, 255, 255, 255);
    label_draw(335, 48, "TECH PVT LTD", 1, 0, 188, 212);

    label_draw_center(90, "SIMU-ONE", 5, 0, 188, 212);
    label_draw_center(145, "INITIALIZING...", 2, 255, 255, 255);

    draw_progress_outline();

    label_draw_center(270, "PLEASE WAIT...", 2, 255, 255, 255);

    last_progress = -1;
}

void boot_screen_update_progress(int progress)
{
    if (progress < 0) progress = 0;
    if (progress > 100) progress = 100;
    if (progress == last_progress) return;

    char percent_text[8];

    gfx_fill_rect(92, 192, 296, 22, 0, 0, 0);

    uint16_t fill_w = 296 * progress / 100;
    gfx_fill_rect(92, 192, fill_w, 22, 0, 188, 212);

    gfx_fill_rect(200, 225, 90, 30, 0, 0, 0);
    snprintf(percent_text, sizeof(percent_text), "%d%%", progress);
    label_draw_center(230, percent_text, 3, 0, 188, 212);

    last_progress = progress;
}
