#ifndef UI_FONT_H
#define UI_FONT_H

#include <stdint.h>

typedef enum
{
    FONT_SMALL = 1,
    FONT_MEDIUM = 2,
    FONT_LARGE = 3,
    FONT_TITLE = 5
} ui_font_size_t;

void ui_font_draw_text(uint16_t x, uint16_t y,
                       const char *text,
                       ui_font_size_t size,
                       uint8_t r, uint8_t g, uint8_t b);

void ui_font_draw_center(uint16_t y,
                         const char *text,
                         ui_font_size_t size,
                         uint8_t r, uint8_t g, uint8_t b);

#endif
