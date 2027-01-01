#include "../source/notblood/src/bulletsteps.h"
#include <cassert>

int main()
{
    // The initial step missed. A hit on the next step must not be processed twice.
    for (int speed = 0; speed <= 5; ++speed)
    {
        int steps = 0;
        MoveExtraBulletSteps(speed, [&] { ++steps; return true; });
        assert(steps == (speed >= 4 ? 1 : 0));

        steps = 0;
        MoveExtraBulletSteps(speed, [&] { ++steps; return false; });
        assert(steps == (speed >= 4 ? speed - 3 : 0));
    }
}
