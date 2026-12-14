#ifndef BOOT_SCREEN_H
#define BOOT_SCREEN_H

void boot_screen_draw_static(void);
void boot_screen_update_progress(int progress);
void boot_screen_set_status(const char *status);

#endif
