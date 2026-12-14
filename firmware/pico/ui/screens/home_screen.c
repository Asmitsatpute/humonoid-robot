#include "home_screen.h"

#include "graphics.h"
#include "label.h"
#include "panel.h"
#include "status_card.h"
#include "robot_state.h"

#include <stdio.h>

static int hello_state = 0;
static int update_counter = 0;
static int last_hour = -1;
static int last_minute = -1;

static const char *time_greeting(uint8_t hour)
{
    if (hour >= 5 && hour < 12) return "GOOD MORNING";
    if (hour >= 12 && hour < 17) return "GOOD AFTERNOON";
    if (hour >= 17 && hour < 21) return "GOOD EVENING";
    return "GOOD NIGHT";
}

static void draw_time(robot_state_t *state)
{
    char time_text[8];

    gfx_fill_rect(185, 20, 80, 30, 0, 0, 0);

    snprintf(time_text, sizeof(time_text), "%02d:%02d",
             state->hour, state->minute);

    label_draw(190, 25, time_text, 2, 255, 255, 255);
}

static void draw_top_bar(robot_state_t *state)
{
    char battery[16];

    label_draw(20, 20, "SIMU-ONE", 3, 0, 188, 212);

    draw_time(state);

    label_draw(280, 25, "WIFI", 1,
               state->wifi_connected ? 0 : 255,
               state->wifi_connected ? 255 : 40,
               state->wifi_connected ? 80 : 40);

    label_draw(330, 25, "CAN", 1,
               state->can_connected ? 0 : 255,
               state->can_connected ? 255 : 40,
               state->can_connected ? 80 : 40);

    snprintf(battery, sizeof(battery), "BAT %d%%",
             state->battery_percent);

    label_draw(360, 20, battery, 2, 0, 255, 80);

    gfx_draw_hline(20, 60, 440, 0, 188, 212);

    last_hour = state->hour;
    last_minute = state->minute;
}

static void draw_greeting(void)
{
    robot_state_t *state = robot_state_get();
    const char *greeting = time_greeting(state->hour);

    gfx_fill_rect(85, 82, 320, 42, 0, 0, 0);

    label_draw_center(85, greeting, 3, 255, 255, 255);

    uint16_t marks_x = 335;
    uint16_t marks_y = 85;

    if (hello_state == 0) {
        label_draw(marks_x, marks_y, "!", 3, 255, 255, 255);
    } else if (hello_state == 1) {
        label_draw(marks_x, marks_y, "!!", 3, 255, 255, 255);
    } else {
        label_draw(marks_x, marks_y, "!!!", 3, 255, 255, 255);
    }

    label_draw_center(125, state->subtitle, 2, 0, 188, 212);
}

void home_screen_draw(void)
{
    robot_state_t *state = robot_state_get();

    gfx_fill_screen(0, 0, 0);

    panel_draw(10, 10, 460, 300, 0, 188, 212);

    draw_top_bar(state);
    draw_greeting();

    status_card_draw(25, 155, "MOTION", state->motion, "ONLINE");
    status_card_draw(245, 155, "VISION", state->vision, "READY");

    status_card_draw(25, 225, "SPEECH", state->speech, "IDLE");
    status_card_draw(245, 225, "NAV", state->navigation, "READY");

    label_draw(20, 292, state->system_status, 2, 255, 255, 255);
}

void home_screen_update(void)
{
    robot_state_t *state = robot_state_get();

    if (state->hour != last_hour || state->minute != last_minute) {
        draw_time(state);

        gfx_fill_rect(70, 75, 360, 50, 0, 0, 0);

        const char *greeting = time_greeting(state->hour);
        label_draw_center(85, greeting, 3, 255, 255, 255);
        label_draw_center(125, state->subtitle, 2, 0, 188, 212);

        last_hour = state->hour;
        last_minute = state->minute;
    }
}
