"""Shared demo command-line and profile contracts on the released ports."""

import blood
import catalog
import controls
import ordinary
import ports
from enhanced import edm
from live import environment
from porttrace import compare
from reference import require

APPS = {**edm.PORT, "duke": "rednukem"}


def entries(game):
    if game in APPS:
        for case in ("profile", "directory", "existing", "extension", "conflict", "truncated"):
            yield game, "controls", "demo-" + case, dict(startup=case)
    if game in ("blood", "notblood"):
        yield game, "controls", "demo-other-port", dict(startup="other-port")


def check(mode, entry, stage, wd):
    game, _, _, row = entry
    case = row["startup"]
    app = APPS[game]
    if game in ("blood", "notblood"):
        source = next(e for e in blood.reported() if e[2] == "explicit-playback")
    else:
        source = game, "custom", "walk-stop", catalog.baselines(game)["walk-stop"]
    catalog.audit(source)
    if mode == "audit":
        return "checked", 0, ""
    if case in ("profile", "directory"):
        return selection(source, stage, wd, app, case)

    args = ordinary.install(stage, wd, app)
    directory = wd / "My demos"
    directory.mkdir()
    args[args.index("-demodir")+1] = directory.name
    filename = "Sample file.EDM"
    env = environment(CC_CONTROL="guard", CC_RATE=400)
    if case in ("extension", "conflict"):
        invalid = ["-record", "invalid.xyz"] if case == "extension" else ["-record", filename, "-playback", filename]
        reason = ports.execute(wd, args + invalid, env)
        expected = "exit 5" if case == "extension" else "exit 2"
        require(reason == expected and not list(directory.iterdir()), ("Invalid arguments", reason))
        return "pass", 1, ""

    protect = case == "existing"
    if protect:
        data = b"keep the previous recording"
        args += ["-record", filename]
        if game == "duke":
            args += ["-gamegrp", "DUKE3D.GRP", "-episode", "1", "-level", "1", "-skill", "2"]
            env["CC_CONTROL"] = "protect"
    else:
        if game == "duke":
            filename = "SHORT.DMO"
            data = catalog.native_files(source)[0][:32]
            args += ["-gamegrp", "DUKE3D.GRP"]
        else:
            other = "notblood" if game == "blood" else "blood"
            target = other if case == "other-port" else game
            sample = "fractional-turns" if game == "ps" else "last-shot"
            data = edm.path(f"{target}/gameplay/{sample}").read_bytes()
            if case == "truncated":
                data = data[:-1]
        args += ["-nodemo", "-playback", filename]
    path = directory / filename
    path.write_bytes(data)
    if game in ("blood", "notblood"):
        # Both games can wait for a message box after logging a refusal.
        message = ("Cannot record demo: " if protect else "Cannot play demo: ") + filename
        reason = ports.execute(wd, args, env, rejection=message)
        log = (wd / "logs" / (app + ".log")).read_text(errors="replace")
        require(message in log and reason in ("", "rejected", "exit 1"), ("Missing Blood diagnostic", reason))
    elif game == "ps":
        reason = ports.execute(wd, args + ["-nosound"], env)
        require(reason == "exit 5", ("PowerSlave accepted a bad recording", reason))
    else:
        raw, events = ordinary.files(wd, args + ["-nosound", "-nomusic"], env)
        if protect:
            require(controls.only(events, "newgame")[3] == 4, "Rednukem did not start the game")
        else:
            require(controls.only(events, "selected")[0] == 0 and "attempt " + filename in events,
                    "Rednukem accepted or ignored a short DMO")
        require(not raw, "Unexpected updates after rejected demo")
    require(list(directory.iterdir()) == [path] and path.read_bytes() == data and not (wd / filename).exists(),
            "Overwrote or relocated a protected recording")
    return "pass", 1, ""


def selection(source, stage, wd, app, case):
    """Select a verified demo beside a conflicting local file with -nodemo enabled."""
    args, env = ports.prepare(source, stage, wd, blood_port=app)
    index = args.index("-demodir")
    if case == "profile":
        del args[index:index+2]
        directory = wd / "demos" / app
    else:
        directory = wd / "My demos"
        args[index+1] = directory.name
    directory.mkdir(parents=True)
    name = args[args.index("-playback")+1].split(":")[0]
    target = (wd / name).read_bytes()
    (directory / name).write_bytes(target)
    (wd / name).write_bytes(b"wrong search directory")
    if source[0] == "blood":
        (wd / "BLOOD000.DEM").write_bytes(blood.recording("TEST019.DEM"))
    raw, events = ordinary.files(wd, args + ["-nodemo"], env)
    require((wd / name).read_bytes() == b"wrong search directory" and (directory / name).read_bytes() == target,
            "Playback modified a demo")
    if source[0] == "blood":
        return ports.check_blood(source, wd, raw, events)
    return compare(source, raw, events)
