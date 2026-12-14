#include "panel.h"
#include "graphics.h"

void panel_draw(uint16_t x, uint16_t y,
                uint16_t w, uint16_t h,
                uint8_t border_r,
                uint8_t border_g,
                uint8_t border_b)
{
    gfx_draw_rect(x, y, w, h,
                  border_r,
                  border_g,
                  border_b);
}

void panel_fill(uint16_t x, uint16_t y,
                uint16_t w, uint16_t h,
                uint8_t fill_r,
                uint8_t fill_g,
                uint8_t fill_b)
{
    gfx_fill_rect(x, y, w, h,
                  fill_r,
                  fill_g,
                  fill_b);
}
