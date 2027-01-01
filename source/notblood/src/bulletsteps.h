#pragma once

// The first step is taken at every speed. Settings 4 and 5 add one or two
// shorter steps so the collision test cannot skip an intervening target.
template <typename Move>
inline void MoveExtraBulletSteps(int speed, Move move)
{
    for (int i = 4; i <= speed; ++i)
        if (move())
            break;
}
