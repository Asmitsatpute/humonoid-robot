#include "status_card.h"
#include "graphics.h"
#include "label.h"
#include "panel.h"

static void status_color(module_status_t status,
                         uint8_t *r, uint8_t *g, uint8_t *b)
{
    switch(status)
    {
        case STATUS_ONLINE:
            *r = 0; *g = 255; *b = 80;
            break;

        case STATUS_LOADING:
            *r = 255; *g = 160; *b = 0;
            break;

        case STATUS_ERROR:
            *r = 255; *g = 40; *b = 40;
            break;

        default:
            *r = 120; *g = 120; *b = 120;
            break;
    }
}

void status_card_draw(uint16_t x,
                      uint16_t y,
                      const char *title,
                      module_status_t status,
                      const char *subtitle)
{
    uint8_t r, g, b;
    status_color(status, &r, &g, &b);

    panel_draw(x, y, 190, 55, 0, 188, 212);

    gfx_fill_rect(x + 12, y + 18, 10, 10, r, g, b);

    label_draw(x + 32, y + 10, title, 2, 255, 255, 255);
    label_draw(x + 32, y + 32, subtitle, 1, r, g, b);
}
