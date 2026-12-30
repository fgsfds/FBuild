# ensure dinput.h can be found before running

%.o: %.c
	$(PREFIX)gcc -I../../include -Wall -Wextra -c $< -o $@

lib%.a: %.def %.o
	$(PREFIX)dlltool -k --output-lib $@ -d $*.def
	$(PREFIX)ar r $@ $*.o
	$(PREFIX)ranlib $@

lib%.a: %.def
	$(PREFIX)dlltool -k --output-lib $@ -d $<

all : libdsound.a libdxguid.a libdxguid_sdl.a
	@ls -l $^

libdxguid_sdl.a : dxguid_sdl.o
	$(PREFIX)ar -r libdxguid_sdl.a dxguid_sdl.o
	$(PREFIX)ranlib libdxguid_sdl.a

libdxguid.a : dxguid.o
	$(PREFIX)ar -r libdxguid.a dxguid.o
	$(PREFIX)ranlib libdxguid.a

clean:
	-rm -f *.a *.o
