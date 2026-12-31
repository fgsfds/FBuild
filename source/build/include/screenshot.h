#pragma once

#ifndef screenshot_h__
#define screenshot_h__

extern char screenshot_dir[BMAX_PATH];
extern char screenshot_game[64];
void G_TakeScreenshot(bool tga = false);
const char *videoScreenshot(bool tga);

int videoCaptureScreen(const char* filename, char inverseit) ATTRIBUTE((nonnull(1)));
int videoCaptureScreenTGA(const char* filename, char inverseit) ATTRIBUTE((nonnull(1)));

#endif // screenshot_h__
