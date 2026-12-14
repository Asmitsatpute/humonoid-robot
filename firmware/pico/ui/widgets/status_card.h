#ifndef STATUS_CARD_H
#define STATUS_CARD_H

#include "robot_state.h"
#include <stdint.h>

void status_card_draw(
    uint16_t x,
    uint16_t y,
    const char *title,
    module_status_t status,
    const char *subtitle
);

#endif
