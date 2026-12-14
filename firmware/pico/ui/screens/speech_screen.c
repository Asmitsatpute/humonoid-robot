#include "speech_screen.h"

#include "graphics.h"
#include "label.h"
#include "panel.h"
#include "robot_state.h"

#include <stdio.h>
#include <string.h>

static bool last_output_connected = false;
static bool last_tts_ready = false;
static bool last_playing = false;

static uint8_t last_volume = 0;

static char last_device[32] = "";
static char last_phrase[64] = "";

static void draw_status_row(
    int y,
    const char *title,
    const char *value,
    bool good
)
{
    label_draw(
        35,
        y,
        title,
        2,
        255,
        255,
        255
    );

    label_draw(
        250,
        y,
        value,
        2,
        good ? 0 : 255,
        good ? 255 : 60,
        good ? 80 : 60
    );
}

void speech_screen_draw(void)
{
    robot_state_t *state = robot_state_get();

    char volume_text[16];

    gfx_fill_screen(0, 0, 0);

    panel_draw(
        10,
        10,
        460,
        300,
        0,
        188,
        212
    );

    label_draw(
        25,
        25,
        "< BACK",
        2,
        255,
        255,
        255
    );

    label_draw_center(
        40,
        "SPEECH",
        4,
        0,
        188,
        212
    );

    gfx_draw_hline(
        20,
        75,
        440,
        0,
        188,
        212
    );

    draw_status_row(
        95,
        "AUDIO OUTPUT",
        state->speech_output_connected ?
            "CONNECTED" :
            "OFFLINE",
        state->speech_output_connected
    );

    draw_status_row(
        125,
        "TTS ENGINE",
        state->speech_tts_ready ?
            "READY" :
            "LOADING",
        state->speech_tts_ready
    );

    draw_status_row(
        155,
        "PLAYBACK",
        state->speech_playing ?
            "SPEAKING" :
            "IDLE",
        !state->speech_playing
    );

    label_draw(
        35,
        190,
        "DEVICE",
        2,
        255,
        255,
        255
    );

    label_draw(
        180,
        190,
        state->speech_device,
        2,
        0,
        188,
        212
    );

    snprintf(
        volume_text,
        sizeof(volume_text),
        "%u%%",
        state->speech_volume
    );

    label_draw(
        35,
        220,
        "VOLUME",
        2,
        255,
        255,
        255
    );

    label_draw(
        180,
        220,
        volume_text,
        2,
        0,
        188,
        212
    );

    label_draw(
        35,
        250,
        "LAST PHRASE",
        2,
        255,
        255,
        255
    );

    label_draw(
        180,
        250,
        state->speech_last_phrase,
        2,
        0,
        188,
        212
    );

    last_output_connected =
        state->speech_output_connected;

    last_tts_ready =
        state->speech_tts_ready;

    last_playing =
        state->speech_playing;

    last_volume =
        state->speech_volume;

    strncpy(
        last_device,
        state->speech_device,
        sizeof(last_device) - 1
    );

    last_device[
        sizeof(last_device) - 1
    ] = '\0';

    strncpy(
        last_phrase,
        state->speech_last_phrase,
        sizeof(last_phrase) - 1
    );

    last_phrase[
        sizeof(last_phrase) - 1
    ] = '\0';
}

void speech_screen_update(void)
{
    robot_state_t *state = robot_state_get();

    if (
        last_output_connected !=
            state->speech_output_connected ||
        last_tts_ready !=
            state->speech_tts_ready ||
        last_playing !=
            state->speech_playing ||
        last_volume !=
            state->speech_volume ||
        strcmp(
            last_device,
            state->speech_device
        ) != 0 ||
        strcmp(
            last_phrase,
            state->speech_last_phrase
        ) != 0
    ) {
        speech_screen_draw();
    }
}
