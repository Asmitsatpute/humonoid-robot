#include "ui_manager.h"

#include "pico/stdlib.h"

#include "boot_screen.h"
#include "home_screen.h"
#include "guest_screen.h"
#include "motion_screen.h"
#include "vision_screen.h"
#include "speech_screen.h"
#include "navigation_screen.h"
#include "debug_screen.h"
#include "maintenance_screen.h"

static ui_screen_t current_screen = SCREEN_BOOT;
static ui_screen_t last_screen = (ui_screen_t)-1;

static int boot_progress = 0;
static int boot_complete = 0;

static bool maintenance_hold_active = false;
static uint64_t maintenance_hold_start = 0;
static bool maintenance_entered = false;

#define MAINTENANCE_HOLD_US 5000000ULL

static bool is_logo_area(uint16_t x, uint16_t y)
{
    return (
        x >= 20 &&
        x <= 180 &&
        y >= 10 &&
        y <= 50
    );
}

void ui_init(void)
{
    current_screen = SCREEN_BOOT;
    last_screen = (ui_screen_t)-1;

    boot_progress = 0;
    boot_complete = 0;

    maintenance_hold_active = false;
    maintenance_hold_start = 0;
    maintenance_entered = false;
}

void ui_show(ui_screen_t screen)
{
    current_screen = screen;
    last_screen = (ui_screen_t)-1;

    maintenance_hold_active = false;
    maintenance_hold_start = 0;
    maintenance_entered = false;
}

void ui_update(void)
{
    if (
        current_screen == SCREEN_HOME &&
        maintenance_hold_active &&
        !maintenance_entered
    ) {
        if (
            (time_us_64() - maintenance_hold_start) >=
            MAINTENANCE_HOLD_US
        ) {
            maintenance_entered = true;
            ui_show(SCREEN_MAINTENANCE);
            return;
        }
    }

    switch (current_screen)
    {
        case SCREEN_BOOT:
            if (last_screen != SCREEN_BOOT) {
                boot_screen_draw_static();
                last_screen = SCREEN_BOOT;
            }

            if (!boot_complete) {
                boot_screen_update_progress(boot_progress);
                boot_progress += 10;

                if (boot_progress > 100) {
                    boot_complete = 1;
                    ui_show(SCREEN_HOME);
                }
            }
            break;

        case SCREEN_HOME:
            if (last_screen != SCREEN_HOME) {
                home_screen_draw();
                last_screen = SCREEN_HOME;
            } else {
                home_screen_update();
            }
            break;

        case SCREEN_GUEST:
            if (last_screen != SCREEN_GUEST) {
                guest_screen_draw();
                last_screen = SCREEN_GUEST;
            }
            break;

	case SCREEN_MOTION:
	    if (last_screen != SCREEN_MOTION) {
        	motion_screen_draw();
	        last_screen = SCREEN_MOTION;
	    } else {
	        motion_screen_update();
	    }
	    break;
	
	case SCREEN_VISION:
	    if (last_screen != SCREEN_VISION) {
       		vision_screen_draw();
    		last_screen = SCREEN_VISION;
	    } else {
        	vision_screen_update();
	    }
	    break;

	case SCREEN_SPEECH:
	    if (last_screen != SCREEN_SPEECH) {
	        speech_screen_draw();
	        last_screen = SCREEN_SPEECH;
	    } else {
	        speech_screen_update();
	    }
	    break;

        case SCREEN_NAVIGATION:
            if (last_screen != SCREEN_NAVIGATION) {
                navigation_screen_draw();
                last_screen = SCREEN_NAVIGATION;
            }
            break;

        case SCREEN_DEBUG:
            if (last_screen != SCREEN_DEBUG) {
                debug_screen_draw();
                last_screen = SCREEN_DEBUG;
            }
            break;

        case SCREEN_MAINTENANCE:
            if (last_screen != SCREEN_MAINTENANCE) {
                maintenance_screen_draw();
                last_screen = SCREEN_MAINTENANCE;
            }
            break;

        default:
            ui_show(SCREEN_HOME);
            break;
    }
}

void ui_touch(uint16_t x, uint16_t y)
{
    if (current_screen == SCREEN_GUEST) {
        return;
    }

    if (current_screen == SCREEN_HOME)
    {
        if (is_logo_area(x, y)) {
            if (!maintenance_hold_active) {
                maintenance_hold_active = true;
                maintenance_hold_start = time_us_64();
                maintenance_entered = false;
            }

            return;
        } else {
            maintenance_hold_active = false;
            maintenance_entered = false;
        }

        if (
            x >= 260 &&
            x <= 330 &&
            y >= 15 &&
            y <= 55
        ) {
            ui_show(SCREEN_DEBUG);
            return;
        }

        if (
            x >= 25 &&
            x <= 215 &&
            y >= 155 &&
            y <= 210
        ) {
            ui_show(SCREEN_MOTION);
            return;
        }

        if (
            x >= 245 &&
            x <= 435 &&
            y >= 155 &&
            y <= 210
        ) {
            ui_show(SCREEN_VISION);
            return;
        }

        if (
            x >= 25 &&
            x <= 215 &&
            y >= 225 &&
            y <= 280
        ) {
            ui_show(SCREEN_SPEECH);
            return;
        }

        if (
            x >= 245 &&
            x <= 435 &&
            y >= 225 &&
            y <= 280
        ) {
            ui_show(SCREEN_NAVIGATION);
            return;
        }
    }
    else
    {
        if (
            x >= 20 &&
            x <= 120 &&
            y >= 15 &&
            y <= 55
        ) {
            ui_show(SCREEN_HOME);
            return;
        }
    }
}

void ui_touch_release(void)
{
    maintenance_hold_active = false;
    maintenance_hold_start = 0;
    maintenance_entered = false;
}
