#ifndef PANEL_H
#define PANEL_H

#include <stdint.h>

void panel_draw(uint16_t x, uint16_t y, uint16_t w, uint16_t h,
                uint8_t border_r, uint8_t border_g, uint8_t border_b);

void panel_fill(uint16_t x, uint16_t y, uint16_t w, uint16_t h,
                uint8_t fill_r, uint8_t fill_g, uint8_t fill_b);

#endif

