#include "graphics.h"
#include "ili9488.h"
#include "font5x7.h"

void gfx_init(void) {
    ili9488_init();
}

void gfx_fill_screen(uint8_t r, uint8_t g, uint8_t b) {
    ili9488_fill_color(r, g, b);
}

void gfx_draw_pixel(uint16_t x, uint16_t y, uint8_t r, uint8_t g, uint8_t b) {
    ili9488_draw_pixel(x, y, r, g, b);
}

void gfx_draw_hline(uint16_t x, uint16_t y, uint16_t w, uint8_t r, uint8_t g, uint8_t b) {
    ili9488_fill_rect(x, y, w, 1, r, g, b);
}

void gfx_draw_vline(uint16_t x, uint16_t y, uint16_t h, uint8_t r, uint8_t g, uint8_t b) {
    ili9488_fill_rect(x, y, 1, h, r, g, b);
}

void gfx_draw_rect(uint16_t x, uint16_t y, uint16_t w, uint16_t h, uint8_t r, uint8_t g, uint8_t b) {
    gfx_draw_hline(x, y, w, r, g, b);
    gfx_draw_hline(x, y + h - 1, w, r, g, b);
    gfx_draw_vline(x, y, h, r, g, b);
    gfx_draw_vline(x + w - 1, y, h, r, g, b);
}

void gfx_fill_rect(uint16_t x, uint16_t y, uint16_t w, uint16_t h, uint8_t r, uint8_t g, uint8_t b) {
    ili9488_fill_rect(x, y, w, h, r, g, b);
}

void gfx_draw_char(uint16_t x, uint16_t y, char c, uint8_t scale,
                   uint8_t r, uint8_t g, uint8_t b) {
    if (c < 32 || c > 90) c = ' ';

    const uint8_t *bitmap = font5x7[c - 32];

    for (uint8_t col = 0; col < 5; col++) {
        uint8_t line = bitmap[col];

        for (uint8_t row = 0; row < 7; row++) {
            if (line & (1 << row)) {
                if (scale <= 1) {
                    gfx_draw_pixel(x + col, y + row, r, g, b);
                } else {
                    gfx_fill_rect(x + col * scale, y + row * scale,
                                  scale, scale, r, g, b);
                }
            }
        }
    }
}

void gfx_draw_text(uint16_t x, uint16_t y, const char *text, uint8_t scale,
                   uint8_t r, uint8_t g, uint8_t b) {
    uint16_t cursor_x = x;
    uint16_t cursor_y = y;

    while (*text) {
        if (*text == '\n') {
            cursor_x = x;
            cursor_y += 8 * scale;
        } else {
            gfx_draw_char(cursor_x, cursor_y, *text, scale, r, g, b);
            cursor_x += 6 * scale;
        }

        text++;
    }
}

