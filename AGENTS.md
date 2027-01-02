# Working on FBuild

FBuild is an AI-assisted fork of NBlood. NBlood, NotBlood, Rednukem and PCExhumed are released ports. Witchaven and TekWar are experimental. Windows x64 and Linux are the build targets.

## Before editing

- Start with the [target and source map](./docs/development.md#find-the-right-code), [launch arguments](./docs/launch-options.md), [console commands](./docs/console.md), [resource loading order](./docs/resources.md) and [compatibility checklist](./docs/compatibility.md). Check both Blood ports for shared changes and every affected game in Rednukem.
- For changes to mod loading, consult the [ordered resource implementation plan](./docs/ordered-resources-plan.md). It describes proposed behavior. Use [resource loading order](./docs/resources.md) for current behavior.
- Keep original game data, existing saves, mods and launchers working. Keep profile paths independent of the working directory. Never delete `output/` wholesale. It can contain user saves.
- Keep DOS and [World Tour](./tests/demos/README.md#world-tour) references immutable. Vanilla means the original DOS executable for DOS games and the original Gearbox game for World Tour. Run the World Tour suite after Rednukem gameplay changes. Preserve both vanilla simulations and keep gameplay enhancements behind `!VanillaMode()`. Enhanced demos follow the port’s rules. Preserve the intentional difference in how Rides Again handles vehicles in sprite slot zero between the two modes.
- See the [player guide](./README.md), [NBlood issue triage](./docs/NBlood-triage.md), [EDuke32 issues and upstream branch review](./docs/EDuke32-review.md) and [code review](./docs/review.md) for context.

## Verification and delivery

- For every code change, review the affected documentation. Update any outdated instructions, examples, compatibility notes, testing guidance or issue statuses in the same change. Verify all affected links and headings.

- Follow the [build guide](./docs/development.md#build-and-smoke-test) and [test matrix](./docs/testing.md). Build affected targets and all six after shared engine changes. Run games in the background on an isolated desktop with disposable profiles.
- Validate demos locally in FBuild fast-forward only. Never rerun DOS on a failure or regenerate DOS references from FBuild. Establish new DOS references only when explicitly requested. See the [harness guide](./tests/demos/README.md).
- Keep licensed data in `tests/demos/local/` and generated evidence in `tests/demos/_work/`. Keep both out of Git and demo playback out of CI.
- Check `git status -sb`, `git diff --check` and the staged diff. Preserve unrelated work. Keep fixes separate and include issue references when applicable. Verify remotes before any requested push. Local master may track upstream instead of the fork.
