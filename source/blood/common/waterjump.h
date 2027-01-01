#pragma once

#include "blood.h"
#include "gameutil.h"

// The underwater ledge can cancel all horizontal momentum. Once the player
// surfaces, the distance to the pool bottom can disable air control entirely.
// Keep directional input while rising over the water, without changing gravity,
// the jump impulse, collision clearance or the height used for landing.
inline bool CanSteerWaterJump(int sectorNum, int velocityZ, bool jumpLatched)
{
    if (!jumpLatched || velocityZ >= 0 || (unsigned)sectorNum >= (unsigned)numsectors)
        return false;

    int const link = gUpperLink[sectorNum];
    return link >= 0 && sprite[link].type == kMarkerUpWater && !VanillaMode();
}
