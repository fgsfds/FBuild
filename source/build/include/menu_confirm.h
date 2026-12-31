#pragma once

// A null question selects the video rollback countdown.
bool menuConfirmChange(const char *question);

using MenuPromptRenderer = void (*)(const char *message);
extern MenuPromptRenderer menuDrawPrompt;
