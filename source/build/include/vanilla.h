#pragma once

// The recording format fixes simulation rules for both the writer and reader.
// Keep the player's preference separate so a demo never changes the next game.
enum class DemoRules { NoDemo, Dos, Enhanced };

constexpr bool UseVanillaRules(DemoRules demo, bool preference, bool singlePlayer)
{
    return demo == DemoRules::Dos || (demo == DemoRules::NoDemo && preference && singlePlayer);
}
