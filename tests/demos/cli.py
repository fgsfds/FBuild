from importlib import import_module

from formats import G4

MODULES = "motion.movement arms.weapons items.pickups actors.enemies vehicles.vehicles water.water multi.versus mechanics.mechanisms temple.temple exitcases.exits scenery.scenery edges.edges".split()


def suite(modules=None, games=G4):
    for module in modules or MODULES:
        m, f = module.split(".")
        for g in games:
            yield from getattr(import_module("scenarios." + m), f)(g)
