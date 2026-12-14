#ifndef XPT2046_H
#define XPT2046_H

#include <stdint.h>
#include <stdbool.h>

typedef struct {
    uint16_t raw_x;
    uint16_t raw_y;
    uint16_t x;
    uint16_t y;
    bool pressed;
} touch_data_t;

void xpt2046_init(void);
bool xpt2046_read(touch_data_t *data);

#endif
