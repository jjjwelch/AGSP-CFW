# AGSP-CFW

Custom firmware for the Atari GameStation Pro (Rockchip RK3036, 2x Cortex-A7, Mali-400): RetroArch 1.22.2 as the only UI.

This repository holds what turns one firmware image into the next. Images themselves are too large for GitHub.

## Building

    sudo apt install squashfs-tools gcc-arm-linux-gnueabihf
    sudo tools/build.sh Firmware_retroarch_v277.img Firmware_retroarch_v278.img

Only the root filesystem partition is rewritten. Bootloader, kernel, device tree and data partition stay byte-identical.

| Path | What it is |
|---|---|
| `overlay/` | files copied over the base image's root filesystem |
| `tools/remove.txt` | dead files removed from it, with the reason |
| `retroarch-patches/` | patches for the RetroArch binary; `apply.py` refuses any other binary |
| `tools/test_fastcopy.c` | test for the copy routine: `arm-linux-gnueabihf-gcc -static -O2 -mfpu=neon tools/test_fastcopy.c retroarch-patches/fastcopy.S -o t && qemu-arm-static t <original retroarch>` |
| `tools/emu/` | stand-in for libmali/KMS that runs the real RetroArch binary under qemu, counts GL work per frame, takes frame-exact screenshots |

**The modified RetroArch source is not here.** It could not be found when v278 was made, so RetroArch is patched as a
binary. If the source turns up, commit it: `retroarch-patches/menuskip.S` and `fastcopy.S` describe the two changes to port.

## v278 (from v277) - performance

RetroArch
- Menu: with no game loaded, two full-screen layers were painted under the opaque background every frame (the dummy
  core's blank frame and a black quad). Both are skipped: 11 -> 9 draws, about 1.6 million fewer pixels per 720p frame.
  Screenshots match v277 pixel for pixel, apart from the clock and the moving ribbon.
- Memory copies (every game frame goes through one with Threaded Video) use a 64-byte, prefetching, aligned NEON loop
  instead of the compiler's generic 16-byte one.

Background load during games
- Network and Wi-Fi watchers no longer start processes to poll: about 400 a minute before, about none now with no adapter.
- One controller-binding loop instead of two, without a process launch per second.
- USB rescue skips ports that already work.
- The `sync` every 2 seconds during native games is gone (see the write-back settings below).
- RetroArch runs at a higher priority, the network watchers at a lower one.

System (`etc/init.d/S02tune`)
- Kernel messages stay off the slow serial console (`dmesg` still has them).
- Data reaches the SD card within about 2.5 s instead of up to 30 s, in small batches: the power button cuts power without
  a shutdown, so this also protects saves.
- 512 KB SD read-ahead, no access-time writes on exFAT cards, fixed CPU governor (there is only one CPU speed).
- syslogd/klogd and 40-odd dead stock files removed.

Not changed: menu look and entries, cores, RetroArch settings, GPU Boost default (Off), kernel, boot partition.

## Known issues
- `S50dropbear` starts SSH with password login before `net-up.sh` gets to start it key-only as intended.
- RetroArch crashes at start if no audio device can be opened (menu sounds are resampled for a device that is not there).
