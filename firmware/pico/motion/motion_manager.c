#include "motion_manager.h"
#include "pca9685.h"
#include "pico/stdlib.h"

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define POSE_COUNT 7
#define POSE_NAME_LEN 20

#define SERVO_DEADBAND 2
#define SERVO_STEP_DELAY_MS 15

#define SEQUENCE_MOVE_TIMEOUT_MS 5000

typedef struct {
    char name[POSE_NAME_LEN];
    uint8_t angle[MOTION_SERVO_COUNT];
    bool saved;
} motion_pose_t;

typedef enum {
    SEQUENCE_NONE = 0,
    SEQUENCE_HII,
    SEQUENCE_BYE,
    SEQUENCE_NAMASTE
} motion_sequence_type_t;

typedef enum {
    SEQUENCE_PHASE_IDLE = 0,
    SEQUENCE_PHASE_MOVING,
    SEQUENCE_PHASE_HOLDING
} motion_sequence_phase_t;

static motion_pose_t poses[POSE_COUNT];

static const char *pose_names[POSE_COUNT] = {
    "home",
    "namaste",
    "namaste_mid",
    "hii1",
    "hii2",
    "bye1",
    "bye2"
};

static uint8_t current_angle[MOTION_SERVO_COUNT];
static uint8_t target_angle[MOTION_SERVO_COUNT];

static uint8_t min_angle[MOTION_SERVO_COUNT] = {
    0, 0, 0, 0,
    0, 0, 0, 0,
    0, 0, 0, 0,
    0, 0, 0, 0
};

static uint8_t max_angle[MOTION_SERVO_COUNT] = {
    180, 180, 180, 180,
    180, 180, 180, 180,
    180, 180, 180, 180,
    180, 180, 180, 180
};

static motion_sequence_type_t active_sequence = SEQUENCE_NONE;
static motion_sequence_phase_t sequence_phase = SEQUENCE_PHASE_IDLE;

static uint8_t sequence_step = 0;
static uint32_t sequence_phase_start_ms = 0;
static uint32_t sequence_hold_duration_ms = 0;

static char active_sequence_name[POSE_NAME_LEN] = {0};


static int find_pose(const char *name)
{
    for (int i = 0; i < POSE_COUNT; i++) {
        if (strcmp(name, poses[i].name) == 0) {
            return i;
        }
    }

    return -1;
}


static bool motion_all_reached(void)
{
    for (int ch = 0; ch < MOTION_SERVO_COUNT; ch++) {
        int diff =
            (int)target_angle[ch]
            - (int)current_angle[ch];

        if (abs(diff) > SERVO_DEADBAND) {
            return false;
        }
    }

    return true;
}


static bool pose_is_saved(const char *name)
{
    int index = find_pose(name);

    if (index < 0) {
        return false;
    }

    return poses[index].saved;
}


static bool sequence_required_poses_ready(
    motion_sequence_type_t sequence
)
{
    if (sequence == SEQUENCE_HII) {
        return (
            pose_is_saved("home")
            && pose_is_saved("hii1")
            && pose_is_saved("hii2")
        );
    }

    if (sequence == SEQUENCE_BYE) {
        return (
            pose_is_saved("home")
            && pose_is_saved("bye1")
            && pose_is_saved("bye2")
        );
    }

    if (sequence == SEQUENCE_NAMASTE) {
        return (
            pose_is_saved("home")
            && pose_is_saved("namaste_mid")
            && pose_is_saved("namaste")
        );
    }

    return false;
}


static void sequence_finish(void)
{
    if (active_sequence != SEQUENCE_NONE) {
        printf(
            "OK sequence %s\n",
            active_sequence_name
        );
    }

    active_sequence = SEQUENCE_NONE;
    sequence_phase = SEQUENCE_PHASE_IDLE;
    sequence_step = 0;
    sequence_phase_start_ms = 0;
    sequence_hold_duration_ms = 0;
    active_sequence_name[0] = '\0';
}


static void sequence_cancel(void)
{
    active_sequence = SEQUENCE_NONE;
    sequence_phase = SEQUENCE_PHASE_IDLE;
    sequence_step = 0;
    sequence_phase_start_ms = 0;
    sequence_hold_duration_ms = 0;
    active_sequence_name[0] = '\0';
}


static bool sequence_get_step(
    const char **pose_name,
    uint32_t *hold_ms
)
{
    if (pose_name == NULL || hold_ms == NULL) {
        return false;
    }

    /*
     * HII sequence:
     *
     * hii1 -> hii2
     * repeated three times,
     * then HOME.
     */
    if (active_sequence == SEQUENCE_HII) {
        switch (sequence_step) {
            case 0:
                *pose_name = "hii1";
                *hold_ms = 250;
                return true;

            case 1:
                *pose_name = "hii2";
                *hold_ms = 250;
                return true;

            case 2:
                *pose_name = "hii1";
                *hold_ms = 250;
                return true;

            case 3:
                *pose_name = "hii2";
                *hold_ms = 250;
                return true;

            case 4:
                *pose_name = "hii1";
                *hold_ms = 250;
                return true;

            case 5:
                *pose_name = "hii2";
                *hold_ms = 250;
                return true;

            case 6:
                *pose_name = "home";
                *hold_ms = 0;
                return true;

            default:
                return false;
        }
    }

    /*
     * BYE sequence:
     *
     * bye1 -> bye2
     * repeated three times,
     * then HOME.
     */
    if (active_sequence == SEQUENCE_BYE) {
        switch (sequence_step) {
            case 0:
                *pose_name = "bye1";
                *hold_ms = 250;
                return true;

            case 1:
                *pose_name = "bye2";
                *hold_ms = 250;
                return true;

            case 2:
                *pose_name = "bye1";
                *hold_ms = 250;
                return true;

            case 3:
                *pose_name = "bye2";
                *hold_ms = 250;
                return true;

            case 4:
                *pose_name = "bye1";
                *hold_ms = 250;
                return true;

            case 5:
                *pose_name = "bye2";
                *hold_ms = 250;
                return true;

            case 6:
                *pose_name = "home";
                *hold_ms = 0;
                return true;

            default:
                return false;
        }
    }

    /*
     * NAMASTE sequence:
     *
     * HOME
     * -> namaste_mid
     * -> namaste
     * -> namaste_mid
     * -> HOME
     */
    if (active_sequence == SEQUENCE_NAMASTE) {
        switch (sequence_step) {
            case 0:
                *pose_name = "home";
                *hold_ms = 300;
                return true;

            case 1:
                *pose_name = "namaste_mid";
                *hold_ms = 300;
                return true;

            case 2:
                *pose_name = "namaste";
                *hold_ms = 1500;
                return true;

            case 3:
                *pose_name = "namaste_mid";
                *hold_ms = 300;
                return true;

            case 4:
                *pose_name = "home";
                *hold_ms = 0;
                return true;

            default:
                return false;
        }
    }

    return false;
}


static bool sequence_start_current_step(void)
{
    const char *pose_name = NULL;
    uint32_t hold_ms = 0;

    if (!sequence_get_step(&pose_name, &hold_ms)) {
        sequence_finish();
        return false;
    }

    if (!motion_play_pose(pose_name)) {
        printf(
            "ERR sequence pose unavailable %s\n",
            pose_name
        );

        sequence_cancel();
        return false;
    }

    sequence_hold_duration_ms = hold_ms;
    sequence_phase_start_ms =
        to_ms_since_boot(get_absolute_time());

    sequence_phase = SEQUENCE_PHASE_MOVING;

    return true;
}


static void sequence_advance(void)
{
    sequence_step++;

    if (!sequence_start_current_step()) {
        return;
    }
}


static void sequence_update(void)
{
    if (active_sequence == SEQUENCE_NONE) {
        return;
    }

    uint32_t now =
        to_ms_since_boot(get_absolute_time());

    if (sequence_phase == SEQUENCE_PHASE_MOVING) {
        bool reached = motion_all_reached();

        bool timed_out =
            (now - sequence_phase_start_ms)
            >= SEQUENCE_MOVE_TIMEOUT_MS;

        if (!reached && !timed_out) {
            return;
        }

        if (timed_out && !reached) {
            printf(
                "WARN sequence step timeout %s step %u\n",
                active_sequence_name,
                sequence_step
            );
        }

        if (sequence_hold_duration_ms == 0) {
            sequence_advance();
            return;
        }

        sequence_phase = SEQUENCE_PHASE_HOLDING;
        sequence_phase_start_ms = now;
        return;
    }

    if (sequence_phase == SEQUENCE_PHASE_HOLDING) {
        if (
            (now - sequence_phase_start_ms)
            < sequence_hold_duration_ms
        ) {
            return;
        }

        sequence_advance();
    }
}


void motion_manager_init(void)
{
    /*
     * Exact physical HOME angles.
     *
     * Active channels:
     * Right arm: 0, 1, 2, 3, 4
     * Left arm:  11, 12, 13, 14, 15
     *
     * Channels 5-10 are unused.
     */
    static const uint8_t home_angle[MOTION_SERVO_COUNT] = {
        8,      /* CH0  Right shoulder pitch */
        8,      /* CH1  Right shoulder roll  */
        115,    /* CH2  Right elbow yaw      */
        71,     /* CH3  Right elbow roll     */
        90,     /* CH4  Right wrist yaw      */

        90,     /* CH5  Unused */
        90,     /* CH6  Unused */
        90,     /* CH7  Unused */
        90,     /* CH8  Unused */
        90,     /* CH9  Unused */
        90,     /* CH10 Unused */

        90,     /* CH11 Left wrist yaw       */
        180,    /* CH12 Left elbow roll      */
        100,    /* CH13 Left elbow yaw       */
        115,    /* CH14 Left shoulder roll   */
        72      /* CH15 Left shoulder pitch  */
    };

    static const bool active_channel[MOTION_SERVO_COUNT] = {
        true, true, true, true, true,
        false, false, false, false, false, false,
        true, true, true, true, true
    };

    for (int i = 0; i < POSE_COUNT; i++) {
        strncpy(
            poses[i].name,
            pose_names[i],
            POSE_NAME_LEN - 1
        );

        poses[i].name[POSE_NAME_LEN - 1] = '\0';
        poses[i].saved = false;
    }

    for (int ch = 0; ch < MOTION_SERVO_COUNT; ch++) {
        current_angle[ch] = home_angle[ch];
        target_angle[ch] = home_angle[ch];

        if (active_channel[ch]) {
            pca9685_set_servo_angle(
                (uint8_t)ch,
                home_angle[ch]
            );
        }
    }

    int home_index = find_pose("home");

    if (home_index >= 0) {
        for (
            int ch = 0;
            ch < MOTION_SERVO_COUNT;
            ch++
        ) {
            poses[home_index].angle[ch] =
                home_angle[ch];
        }

        poses[home_index].saved = true;
    }

    sequence_cancel();

    printf("Motion manager ready at HOME\n");
}


void motion_manager_update(void)
{
    static uint32_t last_servo_update_ms = 0;

    uint32_t now =
        to_ms_since_boot(get_absolute_time());

    /*
     * The sequence state machine must be checked on
     * every main-loop iteration.
     */
    sequence_update();

    if (
        (now - last_servo_update_ms)
        < SERVO_STEP_DELAY_MS
    ) {
        return;
    }

    last_servo_update_ms = now;

    for (int ch = 0; ch < MOTION_SERVO_COUNT; ch++) {
        int diff =
            (int)target_angle[ch]
            - (int)current_angle[ch];

        if (abs(diff) <= SERVO_DEADBAND) {
            continue;
        }

        if (diff > 0) {
            current_angle[ch]++;
        } else {
            current_angle[ch]--;
        }

        pca9685_set_servo_angle(
            (uint8_t)ch,
            current_angle[ch]
        );
    }

    /*
     * Check again after updating servo positions so that
     * completed steps advance without unnecessary delay.
     */
    sequence_update();
}


bool motion_set_servo(uint8_t channel, uint8_t angle)
{
    if (channel >= MOTION_SERVO_COUNT) {
        return false;
    }

    if (angle < min_angle[channel]) {
        angle = min_angle[channel];
    }

    if (angle > max_angle[channel]) {
        angle = max_angle[channel];
    }

    if (
        abs(
            (int)angle
            - (int)target_angle[channel]
        ) <= SERVO_DEADBAND
    ) {
        return true;
    }

    target_angle[channel] = angle;

    return true;
}


bool motion_load_pose(
    const char *name,
    const uint8_t *angles,
    size_t count
)
{
    int index = find_pose(name);

    if (
        index < 0
        || angles == NULL
        || count != MOTION_SERVO_COUNT
    ) {
        return false;
    }

    for (
        size_t ch = 0;
        ch < MOTION_SERVO_COUNT;
        ch++
    ) {
        uint8_t angle = angles[ch];

        if (angle < min_angle[ch]) {
            angle = min_angle[ch];
        }

        if (angle > max_angle[ch]) {
            angle = max_angle[ch];
        }

        poses[index].angle[ch] = angle;
    }

    poses[index].saved = true;

    printf("Loaded pose %s\n", name);

    return true;
}


bool motion_stop(void)
{
    bool sequence_was_running =
        active_sequence != SEQUENCE_NONE;

    sequence_cancel();

    for (
        int ch = 0;
        ch < MOTION_SERVO_COUNT;
        ch++
    ) {
        target_angle[ch] = current_angle[ch];
    }

    if (sequence_was_running) {
        printf("ERR sequence stopped\n");
    }

    printf("Motion stopped\n");

    return true;
}


bool motion_save_pose(const char *name)
{
    int index = find_pose(name);

    if (index < 0) {
        return false;
    }

    for (
        int ch = 0;
        ch < MOTION_SERVO_COUNT;
        ch++
    ) {
        poses[index].angle[ch] =
            target_angle[ch];
    }

    poses[index].saved = true;

    printf("Saved pose %s\n", name);

    return true;
}


bool motion_play_pose(const char *name)
{
    int index = find_pose(name);

    if (
        index < 0
        || !poses[index].saved
    ) {
        return false;
    }

    for (
        int ch = 0;
        ch < MOTION_SERVO_COUNT;
        ch++
    ) {
        motion_set_servo(
            (uint8_t)ch,
            poses[index].angle[ch]
        );
    }

    printf("Playing pose %s\n", name);

    return true;
}


bool motion_play_sequence(const char *name)
{
    motion_sequence_type_t requested_sequence =
        SEQUENCE_NONE;

    if (name == NULL) {
        return false;
    }

    if (active_sequence != SEQUENCE_NONE) {
        printf(
            "ERR sequence busy %s\n",
            active_sequence_name
        );

        return false;
    }

    if (strcmp(name, "hii") == 0) {
        requested_sequence = SEQUENCE_HII;
    } else if (strcmp(name, "bye") == 0) {
        requested_sequence = SEQUENCE_BYE;
    } else if (
        strcmp(name, "namaste_motion") == 0
    ) {
        requested_sequence = SEQUENCE_NAMASTE;
    } else {
        return false;
    }

    if (
        !sequence_required_poses_ready(
            requested_sequence
        )
    ) {
        printf(
            "ERR sequence poses not ready %s\n",
            name
        );

        return false;
    }

    active_sequence = requested_sequence;
    sequence_phase = SEQUENCE_PHASE_IDLE;
    sequence_step = 0;

    strncpy(
        active_sequence_name,
        name,
        POSE_NAME_LEN - 1
    );

    active_sequence_name[POSE_NAME_LEN - 1] =
        '\0';

    if (!sequence_start_current_step()) {
        sequence_cancel();
        return false;
    }

    printf(
        "STARTED sequence %s\n",
        active_sequence_name
    );

    return true;
}


void motion_print_status(void)
{
    printf("\nServo Status:\n");
    printf("------------------------\n");

    for (
        int ch = 0;
        ch < MOTION_SERVO_COUNT;
        ch++
    ) {
        printf(
            "CH%02d current:%3d target:%3d limit:%3d-%3d\n",
            ch,
            current_angle[ch],
            target_angle[ch],
            min_angle[ch],
            max_angle[ch]
        );
    }

    if (active_sequence == SEQUENCE_NONE) {
        printf("Sequence: IDLE\n");
    } else {
        printf(
            "Sequence: %s step:%u phase:%u\n",
            active_sequence_name,
            sequence_step,
            (unsigned int)sequence_phase
        );
    }

    printf("------------------------\n\n");
}


void motion_print_poses(void)
{
    int saved_count = 0;

    printf("\n==============================\n");
    printf("   SIMU-ONE POSE STUDIO\n");
    printf("==============================\n\n");

    printf("Name             Status\n");
    printf("------------------------------\n");

    for (int i = 0; i < POSE_COUNT; i++) {
        printf(
            "%-16s %s\n",
            poses[i].name,
            poses[i].saved
                ? "SAVED"
                : "NOT SAVED"
        );

        if (poses[i].saved) {
            saved_count++;
        }
    }

    printf("------------------------------\n");
    printf(
        "Total Saved : %d / %d\n\n",
        saved_count,
        POSE_COUNT
    );
}


void motion_print_help(void)
{
    printf("\nCommands:\n");
    printf(
        "m <ch> <angle>        Move servo smoothly\n"
    );
    printf(
        "save <pose>           Save current pose\n"
    );
    printf(
        "play <pose>           Play saved pose\n"
    );
    printf(
        "seq <name>            Start non-blocking sequence\n"
    );
    printf(
        "stop                  Stop current motion\n"
    );
    printf(
        "poses                 List pose names\n"
    );
    printf(
        "where                 Show motion status\n"
    );

    printf("\nSequence names:\n");
    printf(
        "hii bye namaste_motion\n"
    );

    printf("\nPose names:\n");
    printf(
        "home namaste namaste_mid "
        "hii1 hii2 bye1 bye2\n\n"
    );
}
