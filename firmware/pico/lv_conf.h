#ifndef LV_CONF_H
#define LV_CONF_H

/*=================================================
 * COLOR SETTINGS
 *================================================*/

#define LV_COLOR_DEPTH 24

/*=================================================
 * MEMORY
 *================================================*/

#define LV_USE_STDLIB_MALLOC    LV_STDLIB_BUILTIN
#define LV_USE_STDLIB_STRING    LV_STDLIB_BUILTIN
#define LV_USE_STDLIB_SPRINTF   LV_STDLIB_BUILTIN

#define LV_MEM_SIZE (64 * 1024U)

/*=================================================
 * OPERATING SYSTEM
 *================================================*/

#define LV_USE_OS LV_OS_NONE

/*=================================================
 * DISPLAY
 *================================================*/

#define LV_DEF_REFR_PERIOD 16
#define LV_DPI_DEF 130

/*=================================================
 * LOGGING
 *================================================*/

#define LV_USE_LOG 0

/*=================================================
 * ASSERTS
 *================================================*/

#define LV_USE_ASSERT_NULL          0
#define LV_USE_ASSERT_MALLOC        0
#define LV_USE_ASSERT_STYLE         0
#define LV_USE_ASSERT_MEM_INTEGRITY 0
#define LV_USE_ASSERT_OBJ           0

/*=================================================
 * DRAW ENGINE
 *================================================*/

#define LV_USE_DRAW_SW 1

/*=================================================
 * WIDGETS
 *================================================*/

#define LV_USE_OBJ       1
#define LV_USE_LABEL     1
#define LV_USE_BUTTON    1
#define LV_USE_BAR       1
#define LV_USE_ARC       1
#define LV_USE_SLIDER    1
#define LV_USE_IMAGE     1

/*=================================================
 * FONTS
 *================================================*/

#define LV_FONT_MONTSERRAT_12 1
#define LV_FONT_MONTSERRAT_14 1
#define LV_FONT_MONTSERRAT_16 1
#define LV_FONT_MONTSERRAT_18 1
#define LV_FONT_MONTSERRAT_20 1
#define LV_FONT_MONTSERRAT_22 1
#define LV_FONT_MONTSERRAT_24 1
#define LV_FONT_MONTSERRAT_26 1
#define LV_FONT_MONTSERRAT_28 1
#define LV_FONT_MONTSERRAT_30 1
#define LV_FONT_MONTSERRAT_32 1

#define LV_FONT_DEFAULT &lv_font_montserrat_20

/*=================================================
 * THEMES
 *================================================*/

#define LV_USE_THEME_DEFAULT 1
#define LV_THEME_DEFAULT_DARK 1

/*=================================================
 * DEMOS
 *================================================*/

#define LV_USE_DEMO_WIDGETS   0
#define LV_USE_DEMO_BENCHMARK 0
#define LV_USE_DEMO_STRESS    0
#define LV_USE_DEMO_MUSIC     0

#endif
