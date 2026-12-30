# DOSBox Pure source for local verification

[dosbox-pure-1.0-preview6.tar.xz](dosbox-pure-1.0-preview6.tar.xz) contains the unmodified build sources for DOSBox Pure 1.0-preview6 at revision `a4a0bab7f8931433588f2fcad9045c85b277373d`. Its SHA-256 is `5ec361e8b5edf02fda018165b87e215b6c51d81f52e1ac7f1290e3aca433a6ce`.

The archive contains the Makefile, core and keyboard sources, headers, `src`, `include`, `libretro-common`, the upstream README, `LICENSE`, `DOSBOX-AUTHORS` and `DOSBOX-THANKS`. The original copyright notices and license terms are in those files. It omits IDE projects, screenshots, CI files and Android build files.

The build verifies the archive, unpacks a temporary tree and applies one of the two observer patches in `tests/demos/engine/`. The demo and keyboard observers use separate builds. Nothing is downloaded during setup or playback.
