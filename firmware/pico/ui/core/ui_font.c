#include "ui_font.h"
#include "label.h"
#include "graphics.h"

#define SCREEN_WIDTH 480

void ui_font_draw_text(uint16_t x, uint16_t y,
                       const char *text,
                       ui_font_size_t size,
                       uint8_t r, uint8_t g, uint8_t b)
{
    gfx_draw_text(x, y, text, (uint8_t)size, r, g, b);
}

void ui_font_draw_center(uint16_t y,
                         const char *text,
                         ui_font_size_t size,
                         uint8_t r, uint8_t g, uint8_t b)
{
    uint16_t text_width = 0;
    const char *p = text;

    while (*p) {
        text_width += 6 * (uint8_t)size;
        p++;
    }

    uint16_t x = 0;

    if (text_width < SCREEN_WIDTH) {
        x = (SCREEN_WIDTH - text_width) / 2;
    }

    gfx_draw_text(x, y, text, (uint8_t)size, r, g, b);
}
