"""Two independent sources of expectations for the replay harness."""

import blood_actions
import catalog
import controls
import demo_paths
import ordinary
import recording
import scripted
import writers
from enhanced import cases
from kit import GAMES

DOS = ("custom", "retail", "blood", "sequences", "batches", "reported", "scripted")
ENHANCED = ("gameplay", "recording", "controls")
PORTS = (*GAMES, "notblood")
ALL = (*PORTS, *scripted.GAMES)


def suite(kind):
    if kind in DOS:
        return "dos"
    if kind in ENHANCED:
        return "enhanced"
    raise ValueError(f"Unknown set {kind}")


def entries(game, selection="both", *, shared=True):
    if selection != "enhanced":
        if game in scripted.GAMES:
            yield from (e for e in scripted.entries() if e[0] == game)
        elif game == "notblood":
            # One immutable Blood corpus, two independent consumers. The
            # offline audit needs to check the common data only once.
            if shared:
                for _, kind, name, row in catalog.entries("blood"):
                    yield game, kind, name, row
        else:
            yield from catalog.entries(game)
    if selection != "dos" and game not in scripted.GAMES:
        yield from cases.entries(game)
        yield from ordinary.entries(game)
        yield from writers.entries(game)
        yield from demo_paths.entries(game)
        if game == "notblood":
            yield game, "recording", "dos-writer", {"case": "ONE.DEM"}
        else:
            yield from recording.entries(game)
            yield from controls.entries(game)


def source(entry):
    """Resolve NotBlood's shared inputs while retaining distinct report IDs."""
    game, kind, name, row = entry
    if game != "notblood" or kind in ("gameplay", "controls") or "writer" in row:
        return entry
    if kind == "recording":
        data = blood_actions.manifest()["demos"][row["case"]]
        return "blood", "blood", row["case"], dict(data, probe=True)
    return "blood", kind, name, row


def recipes():
    return {"/".join(e[:3]): e for game in PORTS for e in cases.entries(game)}
