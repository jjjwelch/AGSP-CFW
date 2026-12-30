# Recovered RetroArch source

The original modified source was lost. It is being rebuilt from the v277 binary: stock RetroArch 1.22.2 compiled with the
same compiler (zig 0.17.1 = Clang 22.1.8, `-target arm-linux-gnueabihf.2.29 -mcpu=cortex_a7 -O2`) gives instruction-identical
functions, so every difference left is a customisation, which is rewritten in C until its function matches too.

- `patches/` - apply in order to upstream tag `v1.22.2` (`git am`)
- `tools/walk.py <original> <rebuild> <rebuild tree>` - lists the functions that still differ
- `tools/enums.py`, `align.py` - read every text and message ID out of the binary
