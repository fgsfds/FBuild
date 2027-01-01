#
# FBuild Makefile for GNU Make
#

### Platform and Toolchain Configuration
include Common.mak

### File Extensions
asm := nasm
o := o

### Directories
source := source
output := output
obj := $(output)/obj
ifeq ($(RELEASE),0)
    obj := $(obj)/debug
endif

### Functions
# Some of this still needs work--"getfiltered" takes a list of files and strips the paths off of them,
# while the other functions end up expanding the result later by adding the paths back.
# This is inefficient, but it was a better use of time than reworking all of this at the moment.
define parent
$(word 1,$(subst _, ,$1))
endef
define expandobjs
$$(addprefix $$($$(call parent,$1)_obj)/,$$(addsuffix .$$o,$$(basename $$($1_objs) $$($1_rsrc_objs) $$($1_gen_objs))))
endef
define sourcepath
$(if $(and $($1_shared),$(wildcard $($1_shared)/$2)),$($1_shared),$($1_src))/$2
endef
define expandsrcs
$(foreach file,$($1_objs),$(call sourcepath,$(call parent,$1),$(file))) $(addprefix $($(call parent,$1)_rsrc)/,$($1_rsrc_objs)) $(addprefix $($(call parent,$1)_obj)/,$($1_gen_objs))
endef
define expanddeps
$(strip $1 $(foreach j,$1,$(call $0,$($j_deps))))
endef
define getdeps
$(call expanddeps,$1_$2 $(common_$2_deps) engine)
endef
define getfiltered
$(filter-out $(strip $($1_excl)), $(subst $($1_src)/, ,$(wildcard $($1_src)/$2)))
endef

##### External Library Definitions

#### libxmp-lite

libxmplite := libxmp-lite

libxmplite_root := $(source)/$(libxmplite)
libxmplite_src := $(libxmplite_root)/src
libxmplite_inc := $(libxmplite_root)/include
libxmplite_obj := $(obj)/$(libxmplite)

libxmplite_excl :=
libxmplite_objs := $(call getfiltered,libxmplite,*.c)

libxmplite_cflags := -DHAVE_ROUND -DLIBXMP_CORE_PLAYER -DLIBXMP_NO_PROWIZARD -DLIBXMP_NO_DEPACKERS -DBUILDING_STATIC -I$(libxmplite_inc)/libxmp-lite -Wno-unused-parameter -Wno-unused-variable -Wno-sign-compare -Wno-cast-qual


#### glad

glad := glad

glad_root := $(source)/$(glad)
glad_src := $(glad_root)/src
glad_inc := $(glad_root)/include
glad_obj := $(obj)/$(glad)

glad_excl :=

ifneq ($(RENDERTYPE),WIN)
    glad_excl += glad_wgl.c
endif

ifneq (0,$(USE_OPENGL))
    glad_objs := $(call getfiltered,glad,*.c)
else
    glad_objs :=
endif

glad_cflags :=


#### mimalloc

mimalloc := mimalloc

mimalloc_root := $(source)/$(mimalloc)
mimalloc_src := $(mimalloc_root)/src
mimalloc_inc := $(mimalloc_root)/include
mimalloc_obj := $(obj)/$(mimalloc)

mimalloc_excl := \
    alloc-override.c \
    arena-abandon.c \
    free.c \
    page-queue.c \
    static.c \

mimalloc_objs := $(call getfiltered,mimalloc,*.c)
mimalloc_objs += prim/prim.c

mimalloc_cflags := -D_WIN32_WINNT=0x0600 -DMI_USE_RTLGENRANDOM -DMI_SHOW_ERRORS -fexceptions -Wno-cast-qual -Wno-unknown-pragmas -Wno-array-bounds -Wno-null-dereference -Wno-missing-field-initializers

ifeq (,$(filter 1 2 3 4 5 6 7,$(GCC_MAJOR)))
    mimalloc_cflags += -Wno-class-memaccess
endif


#### imgui

imgui := imgui

imgui_root := $(source)/$(imgui)
imgui_src := $(imgui_root)/src
imgui_inc := $(imgui_root)/include
imgui_obj := $(obj)/$(imgui)

imgui_excl :=

ifneq ($(RENDERTYPE),SDL)
    imgui_excl += imgui_impl_sdl2.cpp
endif
ifneq ($(RENDERTYPE),WIN)
    imgui_excl += imgui_impl_win32.cpp
endif

imgui_objs := $(call getfiltered,imgui,*.cpp)

imgui_cflags := -I$(imgui_inc) -Wno-cast-qual -Wno-cast-function-type -Wno-null-dereference -Wno-stringop-overflow


#### libsmackerdec

libsmackerdec := libsmackerdec

libsmackerdec_objs := \
    BitReader.cpp \
    FileStream.cpp \
    HuffmanVLC.cpp \
    LogError.cpp \
    SmackerDecoder.cpp \

libsmackerdec_root := $(source)/$(libsmackerdec)
libsmackerdec_src := $(libsmackerdec_root)/src
libsmackerdec_inc := $(libsmackerdec_root)/include
libsmackerdec_obj := $(obj)/$(libsmackerdec)

libsmackerdec_cflags :=


#### hmpplay

hmpplay := hmpplay

hmpplay_objs := \
    hmpplay.cpp \
    fmmidi3.cpp \

hmpplay_root := $(source)/$(hmpplay)
hmpplay_src := $(hmpplay_root)/src
hmpplay_inc := $(hmpplay_root)/include
hmpplay_obj := $(obj)/$(hmpplay)

hmpplay_cflags :=


##### Component Definitions

#### BUILD Engine

engine := build

engine_root := $(source)/$(engine)
engine_src := $(engine_root)/src
engine_inc := $(engine_root)/include
engine_obj := $(obj)/$(engine)

engine_cflags :=

engine_deps :=

ifneq (1,$(SDL_TARGET))
    engine_deps += imgui
endif

ifneq (0,$(USE_MIMALLOC))
    engine_deps += mimalloc
endif

engine_excl := \
    a-c.cpp \
    sdlayer12.cpp \
    sdlkeytrans.cpp \

ifeq (1,$(USE_OPENGL))
    engine_deps += glad
else
    engine_excl += \
        glbuild.cpp \
        glsurface.cpp \
        mdsprite.cpp \
        polymer.cpp \
        polymost.cpp \
        tilepacker.cpp \
        voxmodel.cpp \

endif

ifneq ($(PLATFORM),WINDOWS)
    engine_excl += winbits.cpp
endif

ifneq ($(RENDERTYPE),SDL)
    engine_excl += sdlayer.cpp
endif
ifneq ($(RENDERTYPE),WIN)
    engine_excl += winlayer.cpp rawinput.cpp
endif

ifneq (1,$(HAVE_GTK2))
    engine_excl += gtkbits.cpp dynamicgtk.cpp
endif

ifeq ($(USE_LIBVPX),0)
    engine_excl += animvpx.cpp
endif

engine_objs := \
    $(call getfiltered,engine,*.c) \
    $(call getfiltered,engine,*.cpp) \
    polymost1Frag.glsl \
    polymost1Vert.glsl \

ifeq (0,$(NOASM))
  engine_objs += a.nasm
else
  engine_objs += a-c.cpp
endif

#### mact

mact := mact

mact_root := $(source)/$(mact)
mact_src := $(mact_root)/src
mact_inc := $(mact_root)/include
mact_obj := $(obj)/$(mact)

mact_excl :=
mact_objs := $(call getfiltered,mact,*.cpp)

mact_cflags :=

#### AudioLib

audiolib := audiolib

audiolib_root := $(source)/$(audiolib)
audiolib_src := $(audiolib_root)/src
audiolib_inc := $(audiolib_root)/include
audiolib_obj := $(obj)/$(audiolib)

audiolib_deps :=

audiolib_excl :=

ifneq ($(PLATFORM),WINDOWS)
    audiolib_excl += driver_directsound.cpp driver_winmm.cpp
endif
ifneq ($(PLATFORM),LINUX)
    audiolib_excl += driver_alsa.cpp
endif
ifneq ($(RENDERTYPE),SDL)
    audiolib_excl += driver_sdl.cpp
endif

audiolib_objs := $(call getfiltered,audiolib,*.cpp)

audiolib_cflags :=

ifneq (0,$(HAVE_XMP))
    audiolib_cflags += -I$(libxmplite_inc)
    audiolib_deps += libxmplite
endif


#### TekWar

tekwar := tekwar

tekwar_root := $(source)/$(tekwar)
tekwar_src := $(tekwar_root)/src
tekwar_rsrc := $(tekwar_root)/rsrc
tekwar_obj := $(obj)/$(tekwar)

tekwar_cflags := -I$(tekwar_src)

tekwar_game := etekwar


tekwar_game_deps := audiolib mact libsmackerdec hmpplay

tekwar_game_objs := \
    b5compat.cpp \
    common.cpp \
    config.cpp \
    grpscan.cpp \
    osdcmds.cpp \
    tekcdr.cpp \
    tekchng.cpp \
    tekgame.cpp \
    tekgun.cpp \
    tekldsv.cpp \
    tekmap.cpp \
    tekmsc.cpp \
    tekprep.cpp \
    teksmk.cpp \
    teksnd.cpp \
    tekspr.cpp \
    tekstat.cpp \
    tektag.cpp \
    tektxt.cpp \
    tekver.cpp \

tekwar_game_rsrc_objs :=
tekwar_game_gen_objs :=

ifeq (11,$(HAVE_GTK2)$(STARTUP_WINDOW))
    tekwar_game_objs += startgtk.game.cpp
    tekwar_game_gen_objs += game_banner.c
endif
ifeq ($(RENDERTYPE),SDL)
    tekwar_game_rsrc_objs += game_icon.c
endif
ifeq ($(PLATFORM),WINDOWS)
    tekwar_game_objs += startwin.game.cpp
    tekwar_game_rsrc_objs += gameres.rc
endif


#### Platform libraries

ifeq ($(PLATFORM),LINUX)
    LIBS += -lFLAC -lasound
endif

ifeq ($(PLATFORM),WINDOWS)
    LIBS += -lFLAC -ldsound
endif


#### Blood

blood := blood

blood_game_ldflags :=

blood_game_stripflags :=

blood_root := $(source)/$(blood)
blood_src := $(blood_root)/src
blood_rsrc := $(blood_root)/rsrc
blood_obj := $(obj)/$(blood)

blood_shared := $(blood_root)/common
blood_cflags := -I$(blood_src) -I$(blood_shared)

blood_game_deps := audiolib mact libsmackerdec

ifneq (0,$(NETCODE))
    blood_game_deps += enet
endif

blood_game := nblood
blood_pk3 := nblood.pk3

ifneq (,$(APPBASENAME))
    blood_game := $(APPBASENAME)
endif


blood_game_objs := \
	blood.cpp \
	actor.cpp \
	ai.cpp \
	aibat.cpp \
	aibeast.cpp \
	aiboneel.cpp \
	aiburn.cpp \
	aicaleb.cpp \
	aicerber.cpp \
	aicult.cpp \
	aigarg.cpp \
	aighost.cpp \
	aigilbst.cpp \
	aihand.cpp \
	aihound.cpp \
	aiinnoc.cpp \
	aipod.cpp \
	airat.cpp \
	aispid.cpp \
	aitchern.cpp \
	aizomba.cpp \
	aizombf.cpp \
	asound.cpp \
	barf.cpp \
	callback.cpp \
	choke.cpp \
	campaign.cpp \
	savemenu.cpp \
	common.cpp \
	config.cpp \
	controls.cpp \
	credits.cpp \
	db.cpp \
	demo.cpp \
	dude.cpp \
	endgame.cpp \
	eventq.cpp \
	fire.cpp \
	fx.cpp \
	gamemenu.cpp \
	gameutil.cpp \
	getopt.cpp \
	gfx.cpp \
	gib.cpp \
	globals.cpp \
	gui.cpp \
	inifile.cpp \
	iob.cpp \
	levels.cpp \
	loadsave.cpp \
	map2d.cpp \
	menu.cpp \
	messages.cpp \
	mirrors.cpp \
	misc.cpp \
	network.cpp \
	osdcmd.cpp \
	player.cpp \
	qav.cpp \
	qheap.cpp \
	replace.cpp \
	resource.cpp \
	screen.cpp \
	sectorfx.cpp \
	seq.cpp \
	sfx.cpp \
	sound.cpp \
	tile.cpp \
	trig.cpp \
	triggers.cpp \
	view.cpp \
	warp.cpp \
	weapon.cpp \

ifeq ($(NOONE_EXTENSIONS),1)
    blood_game_objs += nnextsif.cpp
    blood_game_objs += nnexts.cpp
    blood_game_objs += nnextstr.cpp
    blood_game_objs += nnextcitem.cpp
    blood_game_objs += nnextslaser.cpp
    blood_game_objs += nnextcdud.cpp cdudfile.cpp
    blood_game_objs += aicdud.cpp
    blood_game_objs += aipatrol.cpp
endif

blood_game_rsrc_objs :=
blood_game_gen_objs :=

blood_game_miscdeps :=


ifeq ($(PLATFORM),WINDOWS)
    blood_game_rsrc_objs += gameres.rc
    ifeq ($(STARTUP_WINDOW),1)
        blood_game_objs += startwin.game.cpp
    endif
endif

ifeq (11,$(HAVE_GTK2)$(STARTUP_WINDOW))
    blood_game_objs += startgtk.game.cpp
    blood_game_gen_objs += game_banner.c
endif
ifeq ($(RENDERTYPE),SDL)
    blood_game_rsrc_objs += game_icon.c
endif


#### NotBlood

notblood_root := $(source)/notblood
notblood_src := $(notblood_root)/src
notblood_rsrc := $(notblood_root)/rsrc
notblood_obj := $(obj)/notblood

notblood_shared := $(blood_shared)
notblood_cflags := -I$(notblood_src) -I$(notblood_shared)
ifeq ($(PLATFORM),WINDOWS)
    # Saves, network inputs and custom enemy data use upstream's GCC layout.
    notblood_cflags += -mno-ms-bitfields
endif
notblood_game := notblood
notblood_pk3 := notblood.pk3
notblood_game_deps := $(blood_game_deps)
notblood_game_objs := $(blood_game_objs) chatpipe.cpp weather.cpp
notblood_game_rsrc_objs := $(blood_game_rsrc_objs)
notblood_game_gen_objs := $(blood_game_gen_objs)

#### Redneck Rampage

rr := rr

rr_game_ldflags :=

rr_game_stripflags :=

rr_root := $(source)/$(rr)
rr_src := $(rr_root)/src
rr_rsrc := $(rr_root)/rsrc
rr_obj := $(obj)/$(rr)

rr_cflags := -I$(rr_src)


rr_game_deps := audiolib mact

ifneq (0,$(NETCODE))
    rr_game_deps += enet
endif

rr_game := rednukem
rr_pk3 := dn64widescreen.pk3

ifneq (,$(APPBASENAME))
    rr_game := $(APPBASENAME)
endif


rr_game_objs := \
    game.cpp \
    global.cpp \
    actors.cpp \
    gamedef.cpp \
    gameexec.cpp \
    gamevars.cpp \
    player.cpp \
    premap.cpp \
    sector.cpp \
    anim.cpp \
    common.cpp \
    config.cpp \
    demo.cpp \
    input.cpp \
    menus.cpp \
    namesdyn.cpp \
    net.cpp \
    savegame.cpp \
    rts.cpp \
    osdfuncs.cpp \
    osdcmds.cpp \
    grpscan.cpp \
    sounds.cpp \
    soundsdyn.cpp \
    cheats.cpp \
    sbar.cpp \
    screentext.cpp \
    screens.cpp \
    cmdline.cpp \
    rrdh.cpp \
    filestream.cpp \
    playmve.cpp \

rr_game_rsrc_objs :=
rr_game_gen_objs :=

rr_game_miscdeps :=


ifeq ($(PLATFORM),WINDOWS)
    rr_game_rsrc_objs += gameres.rc
    ifeq ($(STARTUP_WINDOW),1)
        rr_game_objs += startwin.game.cpp
    endif
endif

ifeq (11,$(HAVE_GTK2)$(STARTUP_WINDOW))
    rr_game_objs += startgtk.game.cpp
    rr_game_gen_objs += game_banner.c
endif
ifeq ($(RENDERTYPE),SDL)
    rr_game_rsrc_objs += game_icon.c
endif

n64 := n64
n64_src := $(rr_src)/$(n64)
n64_obj := $(rr_obj)/$(n64)
n64_objs := \
    reality.cpp \
    reality_music.cpp \
    reality_player.cpp \
    reality_render.cpp \
    reality_sbar.cpp \
    reality_screens.cpp \
    reality_sound.cpp \
    reality_util.cpp \

n64_cflags :=

rr_game_deps += n64


#### Exhumed

exhumed := exhumed

exhumed_root := $(source)/$(exhumed)
exhumed_src := $(exhumed_root)/src
exhumed_rsrc := $(exhumed_root)/rsrc
exhumed_obj := $(obj)/$(exhumed)

exhumed_cflags := -I$(exhumed_src)

exhumed_game_deps := audiolib mact

exhumed_game := pcexhumed
exhumed_pk3 := pcexhumed.pk3


exhumed_game_objs := \
    aistuff.cpp \
    anims.cpp \
    anubis.cpp \
    bubbles.cpp \
    bullet.cpp \
    cd.cpp \
    common.cpp \
    config.cpp \
    enginesubs.cpp \
    exhumed.cpp \
    exscript.cpp \
    fish.cpp \
    grenade.cpp \
    grpscan.cpp \
    gun.cpp \
    init.cpp \
    input.cpp \
    items.cpp \
    lavadude.cpp \
    light.cpp \
    lighting.cpp \
    lion.cpp \
    map.cpp \
    memorystream.cpp \
    menu.cpp \
    mono.cpp \
    move.cpp \
    movie.cpp \
    mummy.cpp \
    network.cpp \
    object.cpp \
    osdcmds.cpp \
    player.cpp \
    queen.cpp \
    ra.cpp \
    ramses.cpp \
    random.cpp \
    rat.cpp \
    record.cpp \
    rex.cpp \
    roach.cpp \
    runlist.cpp \
    save.cpp \
    scorp.cpp \
    sequence.cpp \
    serial.cpp \
    set.cpp \
    snake.cpp \
    sound.cpp \
    spider.cpp \
    status.cpp \
    stream.cpp \
    switch.cpp \
    text2.cpp \
    timer.cpp \
    trigdat.cpp \
    version.cpp \
    view.cpp \
    wasp.cpp \


exhumed_game_rsrc_objs :=
exhumed_game_gen_objs :=

ifeq (11,$(HAVE_GTK2)$(STARTUP_WINDOW))
    exhumed_game_objs += startgtk.game.cpp
    exhumed_game_gen_objs += game_banner.c
endif
ifeq ($(RENDERTYPE),SDL)
    exhumed_game_rsrc_objs += game_icon.c
endif
ifeq ($(PLATFORM),WINDOWS)
    exhumed_game_objs += startwin.game.cpp
    exhumed_game_rsrc_objs += gameres.rc
endif


#### Witchaven

witchaven := witchaven

witchaven_root := $(source)/$(witchaven)
witchaven_src := $(witchaven_root)/src
witchaven_rsrc := $(witchaven_root)/rsrc
witchaven_obj := $(obj)/$(witchaven)

witchaven_cflags := -I$(witchaven_src)

witchaven_game_deps := audiolib mact hmpplay

witchaven_game := ewitchaven


witchaven_game_objs := \
    animation.cpp \
    common.cpp \
    config.cpp \
    effects.cpp \
    enginesubs.cpp \
    grpscan.cpp \
    input.cpp \
    menu.cpp \
    network.cpp \
    objects.cpp \
    osdcmds.cpp \
    player.cpp \
    sound.cpp \
    tags.cpp \
    view.cpp \
    witchaven.cpp \


witchaven_game_rsrc_objs :=
witchaven_game_gen_objs :=

ifeq (11,$(HAVE_GTK2)$(STARTUP_WINDOW))
    witchaven_game_objs += startgtk.game.cpp
    witchaven_game_gen_objs += game_banner.c
endif
ifeq ($(RENDERTYPE),SDL)
    witchaven_game_rsrc_objs += game_icon.c
endif
ifeq ($(PLATFORM),WINDOWS)
    witchaven_game_objs += startwin.game.cpp
    witchaven_game_rsrc_objs += gameres.rc
endif


#### Includes

COMPILERFLAGS += \
    -MP -MMD \
    -I$(engine_inc) \
    -I$(mact_inc) \
    -I$(audiolib_inc) \
    -I$(glad_inc) \
    -I$(imgui_inc) \
    -I$(libsmackerdec_inc) \
    -I$(hmpplay_inc) \

ifneq (0,$(USE_MIMALLOC))
    COMPILERFLAGS += -I$(mimalloc_inc)
endif

##### Recipes

games := \
    blood \
    notblood \
    rr \
    exhumed \
    witchaven \
    tekwar \

libraries := \
    audiolib \
    engine \
    glad \
    imgui \
    libxmplite \
    mact \
    libsmackerdec \
    hmpplay \
    n64 \

ifneq (0,$(USE_MIMALLOC))
    libraries += mimalloc
endif

components := $(games) $(libraries)
binary_aliases := $(filter-out $(games),$(foreach game,$(games),$($(game)_game)$(EXESUFFIX)))

ifeq ($(PRETTY_OUTPUT),1)
.SILENT:
endif
.PHONY: \
    $(games) $(binary_aliases) \
    $(addprefix clean,$(games)) \
    $(engine_obj)/rev.$o \
    all \
    clang-tools \
    clean \
    rev \
    start \
    veryclean \

.SUFFIXES:
.SECONDEXPANSION:


#### Targets

all: \
    blood \
    notblood \
    rr \
    exhumed \

start:
	$(BUILD_STARTED)

$(games): $(output)/$$($$@_game)$(EXESUFFIX) | start
	@$(call LL,$^)

# Keep direct targets such as "make nblood.exe" and "make rednukem".
$(binary_aliases): %: $(output)/%

$(output)/%.pk3: %.pk3 | $(output)
	$(call COPY,$<,$@)

define BUILDRULE

# Copy runtime data even for direct binary builds, without linking it into the executable.
$(output)/$$($1_$2)$$(EXESUFFIX): $$(foreach i,$(call getdeps,$1,$2),$$(call expandobjs,$$i)) \
        $$($1_$2_miscdeps) | $(output) $$(addprefix $(output)/,$$($1_pk3))
	$$(LINK_STATUS)
	$$(call MKDIR,"$$(obj)/$$($1_$2)_dump")
	$$(RECIPE_IF) $$(LINKER) $$(call LF,$$(obj)/$$($1_$2)_dump) -o $$@ $$^ $$(GUI_LIBS) $$($1_$2_ldflags) $$(LIBDIRS) $$(LIBS) $$(RECIPE_RESULT_LINK)
ifneq ($$(STRIP),)
	$$(STRIP) $$@ $$($1_$2_stripflags)
endif
	$$(call RMDIR,"$$(obj)/$$($1_$2)_dump")

endef

$(foreach i,$(games),$(eval $(call BUILDRULE,$i,game)))


### Main Rules

define OBJECTRULES

include $(wildcard $($1_obj)/*.d)

$$($1_obj)/%.$$o: $$($1_src)/%.nasm | $$($1_obj)
	$$(COMPILE_STATUS)
	$$(RECIPE_IF) $$(AS) $$(ASFLAGS) $$< -o $$@ $$(RECIPE_RESULT_COMPILE)

$$($1_obj)/%.$$o: $$($1_src)/%.c | $$($1_obj)
	$$(COMPILE_STATUS)
	$$(call MKDIR,$$(dir $$@))
	$$(RECIPE_IF) $$(COMPILER_C) $$($1_cflags) -c $$< -o $$@ $$(RECIPE_RESULT_COMPILE)

$$($1_obj)/%.$$o: $$($1_src)/%.cpp | $$($1_obj)
	$$(COMPILE_STATUS)
	$$(call MKDIR,$$(dir $$@))
	$$(RECIPE_IF) $$(COMPILER_CXX) $$($1_cflags) -c $$< -o $$@ $$(RECIPE_RESULT_COMPILE)

# Shared implementations still use the target's game headers and object directory.
ifneq (,$($1_shared))
$$($1_obj)/%.$$o: $$($1_shared)/%.cpp | $$($1_obj)
	$$(COMPILE_STATUS)
	$$(call MKDIR,$$(dir $$@))
	$$(RECIPE_IF) $$(COMPILER_CXX) $$($1_cflags) -c $$< -o $$@ $$(RECIPE_RESULT_COMPILE)
endif

$$($1_obj)/%.$$o: $$($1_obj)/%.c | $$($1_obj)
	$$(COMPILE_STATUS)
	$$(call MKDIR,$$(dir $$@))
	$$(RECIPE_IF) $$(COMPILER_C) $$($1_cflags) -c $$< -o $$@ $$(RECIPE_RESULT_COMPILE)

$$($1_obj)/%.$$o: $$($1_src)/%.glsl | $$($1_obj)
	@echo Creating $$($1_obj)/$$(<F).cpp from $$<
	@$$(call RAW_ECHO,extern char const *$$(basename $$(<F));) > $$($1_obj)/$$(<F).cpp
	@$$(call RAW_ECHO,char const *$$(basename $$(<F)) = R"shader$$(paren_open)) >> $$($1_obj)/$$(<F).cpp
	@$$(call CAT,$$<) >> $$($1_obj)/$$(<F).cpp
	@$$(call RAW_ECHO,$$(paren_close)shader";) >> $$($1_obj)/$$(<F).cpp
	$$(COMPILE_STATUS)
	$$(call MKDIR,$$(dir $$@))
	$$(RECIPE_IF) $$(COMPILER_CXX) $$($1_cflags) -c $$($1_obj)/$$(<F).cpp -o $$@ $$(RECIPE_RESULT_COMPILE)

## Cosmetic stuff

$$($1_obj)/%.$$o: $$($1_rsrc)/%.rc | $$($1_obj)
	$$(COMPILE_STATUS)
	$$(call MKDIR,$$(dir $$@))
	$$(RECIPE_IF) $$(RC) -i $$< -o $$@ --include-dir=$$(engine_inc) --include-dir=$$($1_src) --include-dir=$$($1_rsrc) -DPOLYMER=$$(POLYMER) $(REVFLAG) $$(RECIPE_RESULT_COMPILE)

$$($1_obj)/%.$$o: $$($1_rsrc)/%.c | $$($1_obj)
	$$(COMPILE_STATUS)
	$$(call MKDIR,$$(dir $$@))
	$$(RECIPE_IF) $$(COMPILER_C) $$($1_cflags) -c $$< -o $$@ $$(RECIPE_RESULT_COMPILE)

$$($1_obj)/%_banner.c: $$($1_rsrc)/%.bmp | $$($1_obj)
	gdk-pixbuf-csource --extern --struct --raw --name=startbanner_pixdata $$< > $$@.tmp
	echo "#include \"gtkpixdata_shim.h\"" > $$@
	sed 's/load_inc//' $$@.tmp >> $$@
	$$(call RM,$$@.tmp)

endef

$(foreach i,$(components),$(eval $(call OBJECTRULES,$i)))


### Other special cases

ifeq ($(PLATFORM),WINDOWS)
$(blood_obj)/gameres.$o: $(blood_src)/startwin.game.h
$(notblood_obj)/gameres.$o: $(notblood_src)/startwin.game.h
endif

# Comment out the following rule to debug a-c.o
$(engine_obj)/a-c.$o: $(engine_src)/a-c.cpp | $(engine_obj)
	$(COMPILE_STATUS)
	$(RECIPE_IF) $(subst -O$(OPTLEVEL),-O2,$(subst $(ASAN_FLAGS),,$(COMPILER_CXX))) $(engine_cflags) -c $< -o $@ $(RECIPE_RESULT_COMPILE)

$(engine_obj)/rev.$o: $(engine_src)/rev.cpp | $(engine_obj)
	$(COMPILE_STATUS)
	$(RECIPE_IF) $(COMPILER_CXX) $(engine_cflags) $(REVFLAG) -c $< -o $@ $(RECIPE_RESULT_COMPILE)


### Directories

$(output):
	$(call MKDIR,$@)

$(foreach i,$(components),$($i_obj)): | $(output)
	-$(call MKDIR,$@)

### Phonies

CLANG_GAME ?= blood
clang-tools: $(filter %.c %.cpp,$(foreach i,$(call getdeps,$(CLANG_GAME),game),$(call expandsrcs,$i)))
	echo $^ -- -x c++ $(CXXONLYFLAGS) $(COMPILERFLAGS) $(CWARNS) $(foreach i,$(CLANG_GAME) $(libraries),$($i_cflags))

$(addprefix clean,$(games)): clean%:
	-$(call RM,$(addprefix $(output)/,$($*_game)$(EXESUFFIX) $($*_pk3)))
	-$(call RMDIR,$($*_obj))

clean: $(addprefix clean,$(games))
	-$(call RMDIR,$(obj))

rev: $(engine_obj)/rev.$o

veryclean: clean
