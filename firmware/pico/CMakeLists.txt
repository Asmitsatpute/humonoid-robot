cmake_minimum_required(VERSION 3.13)

set(PICO_BOARD pico2)

include($ENV{PICO_SDK_PATH}/external/pico_sdk_import.cmake)

project(simuone_pico C CXX ASM)

pico_sdk_init()

add_executable(simuone_pico
    app/main.c

    lib/simuone_gfx/drivers/ili9488.c
    lib/simuone_gfx/core/graphics.c

    ui/ui_manager.c

    ui/screens/boot_screen.c
    ui/screens/home_screen.c
    ui/screens/guest_screen.c
    ui/screens/motion_screen.c
    ui/screens/vision_screen.c
    ui/screens/speech_screen.c
    ui/screens/navigation_screen.c
    ui/screens/debug_screen.c
    ui/screens/maintenance_screen.c

    ui/widgets/label.c
    ui/widgets/panel.c
    ui/widgets/status_card.c

    state/robot_state.c

    touch/xpt2046.c

    motion/pca9685.c
    motion/motion_manager.c
)

target_include_directories(simuone_pico PRIVATE
    app
    ui
    ui/screens
    ui/widgets
    lib/simuone_gfx/drivers
    lib/simuone_gfx/core
    ${CMAKE_CURRENT_SOURCE_DIR}
    state
    touch
    motion
)

target_link_libraries(simuone_pico
    pico_stdlib
    hardware_spi
    hardware_gpio
    hardware_i2c
)

pico_enable_stdio_usb(simuone_pico 1)
pico_enable_stdio_uart(simuone_pico 0)

pico_add_extra_outputs(simuone_pico)
