from importlib import import_module

from formats import DUKE, DUKE_VARIANTS, GENERATED_GAMES

MODULES = "motion.movement arms.weapons items.pickups actors.enemies vehicles.vehicles water.water multi.versus mechanics.mechanisms temple.temple exitcases.exits scenery.scenery edges.edges".split()


def base(modules, games):
    for g in games:
        if g in DUKE_VARIANTS:
            from scenarios.editions import adapt, extra

            # Always adapt newly generated rooms, never the cached Duke fixtures.
            for q in base(modules, [DUKE]):
                case = adapt(g, q)
                if case is not None:
                    yield case
            if modules is None:
                yield from extra(g)
            continue
        for module in modules or MODULES:
            m, f = module.split(".")
            yield from getattr(import_module("scenarios." + m), f)(g)


def suite(modules=None, games=GENERATED_GAMES):
    # Playlists select their original modules and observation layout. Extend
    # the standalone cases after adaptation so add-ons never inherit test-only
    # scripts or commands intended for a different release.
    if modules is not None:
        yield from base(modules, games)
        return
    from scenarios.boundaries import boundaries
    from scenarios.combined import combined
    from scenarios.encounters import encounters, strengthen
    from scenarios.finales import finales
    from scenarios.packets import vcr
    from scenarios.paired import pairs
    from scenarios.progression import progression
    from scenarios.riding import vehicles
    from scenarios.routes import routes
    from scenarios.terminals import terminals
    from scenarios.weapon_checks import weapons

    for g in games:
        yield from (strengthen(q) for q in base(None, [g]))
        yield from pairs(g)
        yield from progression(g)
        yield from weapons(g)
        yield from vehicles(g)
        yield from vcr(g)
        yield from encounters(g)
        yield from routes(g)
        yield from terminals(g)
        yield from boundaries(g)
        yield from finales(g)
        yield from combined(g)
