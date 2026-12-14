#ifndef LABEL_H
#define LABEL_H

#include <stdint.h>

void label_draw(uint16_t x, uint16_t y, const char *text, uint8_t scale,
                uint8_t r, uint8_t g, uint8_t b);

void label_draw_center(uint16_t y, const char *text, uint8_t scale,
                       uint8_t r, uint8_t g, uint8_t b);

#endif
