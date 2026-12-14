#ifndef GRAPHICS_H
#define GRAPHICS_H

#include <stdint.h>

void gfx_init(void);

void gfx_fill_screen(uint8_t r, uint8_t g, uint8_t b);

void gfx_draw_pixel(uint16_t x, uint16_t y,
                    uint8_t r, uint8_t g, uint8_t b);

void gfx_draw_hline(uint16_t x, uint16_t y, uint16_t w,
                    uint8_t r, uint8_t g, uint8_t b);

void gfx_draw_vline(uint16_t x, uint16_t y, uint16_t h,
                    uint8_t r, uint8_t g, uint8_t b);

void gfx_draw_rect(uint16_t x, uint16_t y,
                   uint16_t w, uint16_t h,
                   uint8_t r, uint8_t g, uint8_t b);

void gfx_fill_rect(uint16_t x, uint16_t y,
                   uint16_t w, uint16_t h,
                   uint8_t r, uint8_t g, uint8_t b);

void gfx_draw_char(uint16_t x, uint16_t y,
                   char c, uint8_t scale,
                   uint8_t r, uint8_t g, uint8_t b);

void gfx_draw_text(uint16_t x, uint16_t y,
                   const char *text, uint8_t scale,
                   uint8_t r, uint8_t g, uint8_t b);

#endif
