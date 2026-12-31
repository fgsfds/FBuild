    // Inject one SDL event per transition. Use the normal event queue, even
    // during modal confirmations which run their own frame loop.
    {
        static unsigned next;
        static int held;
        static FILE *input;
        unsigned const now = SDL_GetTicks();
        const char *path = getenv("FB_MENU_SCRIPT");
        if (path && now >= next)
        {
            auto emit = [](int key, bool down) {
                SDL_Event event = {};
                event.type = down ? SDL_KEYDOWN : SDL_KEYUP;
                event.key.state = down ? SDL_PRESSED : SDL_RELEASED;
                event.key.keysym.scancode = (SDL_Scancode)key;
                event.key.keysym.sym = SDL_GetKeyFromScancode((SDL_Scancode)key);
                SDL_PushEvent(&event);
                if (down && key >= 4 && key <= 29 && SDL_IsTextInputActive())
                {
                    SDL_Event text = {};
                    text.type = SDL_TEXTINPUT;
                    text.text.text[0] = 'a' + key - 4;
                    SDL_PushEvent(&text);
                }
            };
            if (held)
            {
                emit(held, false);
                held = 0;
                next = now + 104;
            }
            else
            {
                if (!input) input = fopen(path, "r");
                int key = 0;
                if (input && fscanf(input, "%d", &key) == 1)
                {
                    if (key == -1)
                    {
                        if (FILE *log = fopen("screens.txt", "a"))
                        {
                            fprintf(log, "%s\n", testScreen);
                            fclose(log);
                        }
                        videoCaptureScreen("menu0000.png", 0);
                        next = now + 140;
                    }
                    else if (key < 0) next = now - key;
                    else if (key > 0)
                    {
                        emit(key, true);
                        held = key;
                        next = now + 50;
                    }
                }
                else if (input)
                {
                    fclose(input);
                    input = nullptr;
                    remove(path);
                }
            }
        }
    }
