#!/bin/sh
# Boot-time launcher: RetroArch menu as the only UI.
# Everything that writes often (config, saves, states, playlists, logs,
# thumbnails, downloaded cores) lives on the SD card. If no writable SD
# card is present, falls back to RAM (/tmp) so the internal flash isn't used.

SD=/mnt/sdcard
RA_SD=$SD/retroarch
RA_TMP=/tmp/retroarch
SHARE=/usr/share/libretro
CORES_ROOT=/usr/lib/libretro
LOG=/tmp/ra-launch.log
. /usr/lib/agsp/common.sh

export XDG_RUNTIME_DIR=/tmp
export HOME=/root

# HDMI out (same as stock)
echo on > /sys/class/drm/card0-HDMI-A-1/status 2>/dev/null
# restore saved speaker volume (same as stock)
[ -x /usr/bin/gbx75_spk-init.sh ] && /usr/bin/gbx75_spk-init.sh >/dev/null 2>&1

# wait up to 15s for udev to mount the SD card
i=0
while [ $i -lt 30 ]; do
    mountpoint -q $SD && break
    sleep 0.5; i=$((i+1))
done
# USB storage is only ever extra storage for games (mounted at /mnt/usb by usb-mount.sh); settings,
# saves and logs stay on the SD card (or RAM when there is none) because USB flash is slow for them.
# Give a USB disk that is still being detected a few seconds to show up.
i=0
while [ $i -lt 12 ] && [ ! -s /tmp/usbmnt/first ] && ls /sys/block 2>/dev/null | grep -q '^sd'; do
    sleep 0.5; i=$((i+1))
done

sd_ok() { mountpoint -q $SD && mkdir -p $RA_SD 2>/dev/null && touch $RA_SD/.rw_test 2>/dev/null && rm -f $RA_SD/.rw_test; }
STORAGE=sd
sd_ok || STORAGE=ram
echo $STORAGE > /tmp/storage.mode

if sd_ok; then
    H=$RA_SD; SDMODE=1
else
    H=$RA_TMP; SDMODE=0
fi
echo "$(date) mode sd=$SDMODE storage=$STORAGE home=$H usb=$(ls /tmp/usbmnt 2>/dev/null | tr '\n' ' ')" > $LOG

mkdir -p $H/config $H/saves $H/states $H/system $H/screenshots $H/playlists \
         $H/thumbnails $H/logs $H/cheats $H/shaders $H/overlays $H/downloads \
         $H/cores $H/info $H/autoconfig $H/assets $H/database $H/recordings
[ $SDMODE = 1 ] && mkdir -p $SD/Games
# read further ahead on the SD card: faster loading, smoother CD-image streaming
for q in /sys/block/mmcblk*/queue/read_ahead_kb; do [ -w $q ] && echo 512 > $q 2>/dev/null; done

[ -f $H/retroarch.cfg ] || cp $SHARE/retroarch.cfg $H/retroarch.cfg
# Per-port input settings (joypad index, reserved device, binds) saved by earlier sessions go stale as
# soon as the set/order of connected pads changes; autoconfig rebuilds them on every boot, so drop them.
if [ $SDMODE = 1 ] && [ -f $H/retroarch.cfg ]; then
    mkdir -p $H/logs
    sed -i '/^input_player[0-9]*_/d;/^input_remap_port_map/d' $H/retroarch.cfg 2>/dev/null
fi

# menu sounds on by default; applied once per user config (can be switched off in Settings > Audio > Menu Sounds)
if [ $SDMODE = 1 ] && [ ! -f $H/.menusounds1 ]; then
    sed -i '/^audio_enable_menu\(_ok\|_cancel\|_notice\|_bgm\|_scroll\)\? *=/d' $H/retroarch.cfg 2>/dev/null
    cat >> $H/retroarch.cfg <<'EOS'
audio_enable_menu = "true"
audio_enable_menu_ok = "true"
audio_enable_menu_cancel = "true"
audio_enable_menu_notice = "true"
audio_enable_menu_bgm = "false"
audio_enable_menu_scroll = "true"
EOS
    touch $H/.menusounds1
fi
# the first sound set (bgm/notice/unlock) is dropped; keep the music off in configs that already got it
if [ $SDMODE = 1 ] && [ ! -f $H/.menusounds2 ]; then
    sed -i 's/^audio_enable_menu_bgm *=.*/audio_enable_menu_bgm = "false"/' $H/retroarch.cfg 2>/dev/null
    touch $H/.menusounds2
fi

# menu sounds: the "Mixer" on/off entry is gone, so make sure it is on; clear any mute / odd gain left in the config
if [ $SDMODE = 1 ] && [ ! -f $H/.menusounds3 ]; then
    sed -i '/^audio_enable_menu *=/d;/^audio_mixer_mute_enable *=/d;/^audio_mixer_volume *=/d' $H/retroarch.cfg 2>/dev/null
    printf 'audio_enable_menu = "true"\naudio_mixer_mute_enable = "false"\naudio_mixer_volume = "0.000000"\n' >> $H/retroarch.cfg
    touch $H/.menusounds3
fi

# remove leftover debug files written by older builds
[ $SDMODE = 1 ] && rm -f $H/logs/knob.log $H/logs/menuinput.log $H/logs/usbrescue.log $H/logs/lightmode.log \
    $H/knob.log $H/menuinput.log $H/usbrescue.log $H/retroarch.cfg.prev $H/logs/retroarch.cfg.prev \
    $H/logs/net.log $H/logs/wifi.log $H/logs/bt.log $H/logs/commander.log $H/logs/shutdown.log $H/logs/kmsg_net_*.txt 2>/dev/null

# seed bundled cores onto the SD card once (core updater needs a writable dir)
CORES=$CORES_ROOT
if [ $SDMODE = 1 ]; then
    CORES=$H/cores
    for c in $CORES_ROOT/*_libretro.so; do
        [ -f "$CORES/${c##*/}" ] || cp "$c" "$CORES/" 2>/dev/null
    done
    cp -f $CORES_ROOT/nativelaunch_libretro.so $CORES/ 2>/dev/null   # tiny launcher core: always keep the bundled copy
    rm -f $CORES/sm64launch_libretro.so $CORES/ge007launch_libretro.so 2>/dev/null   # replaced by the Native launcher
fi

# PCSX ReARMed: refresh the SD copy once (older copies lack the screen-centering options) and default to Borderless
# so the empty black bars the game leaves above and below the picture are cropped away
if [ $SDMODE = 1 ] && [ ! -f $H/.pcsxcrop1 ]; then
    cp -f $CORES_ROOT/pcsx_rearmed_libretro.so $CORES/ 2>/dev/null
    mkdir -p "$H/config/PCSX-ReARMed" 2>/dev/null
    for f in "$H/config/PCSX-ReARMed/PCSX-ReARMed.opt" "$H/retroarch-core-options.cfg"; do
        if [ -f "$f" ] && grep -q '^pcsx_rearmed_screen_centering = ' "$f"; then
            sed -i 's/^\(pcsx_rearmed_screen_centering *= *\).*/\1"borderless"/' "$f" 2>/dev/null
        elif [ "$f" != "$H/retroarch-core-options.cfg" ] || [ -f "$f" ]; then
            echo 'pcsx_rearmed_screen_centering = "borderless"' >> "$f" 2>/dev/null
        fi
    done
    touch $H/.pcsxcrop1
fi

# MAME 2003: hide the copyright/warning screens once (stock behaviour); an options file saved earlier would keep "disabled"
if [ $SDMODE = 1 ] && [ ! -f $H/.m03skip ]; then
    for f in "$H/config/MAME 2003/MAME 2003.opt" "$H/retroarch-core-options.cfg"; do
        [ -f "$f" ] && sed -i -e 's/^\(mame2003_skip_disclaimer *= *\)"disabled"/\1"enabled"/' -e 's/^\(mame2003_skip_warnings *= *\)"disabled"/\1"enabled"/' "$f" 2>/dev/null
    done
    touch $H/.m03skip
fi

# core info lives in a writable dir (RetroArch writes a cache file there);
# seed it once from the bundled copy, then use it from SD (or RAM in fallback mode)
[ -n "$(ls $H/info/*.info 2>/dev/null | head -1)" ] || cp $SHARE/info/*.info $H/info/ 2>/dev/null
# info files added after the first seeding
rm -f $H/info/sm64launch_libretro.info $H/info/ge007launch_libretro.info 2>/dev/null
for n in stelladaptor nativelaunch; do
    cmp -s $SHARE/info/${n}_libretro.info $H/info/${n}_libretro.info || cp -f $SHARE/info/${n}_libretro.info $H/info/ 2>/dev/null
done
INFO=$H/info

# prefer SD copies of assets/autoconfig if the user installed them
ASSETS=$SHARE/assets;       [ -d $H/assets/xmb ] && ASSETS=$H/assets
# menu sounds (ok/cancel/up/down/notice/notice_back/unlock/bgm): keep the SD-card asset copy in step
if [ "$ASSETS" = "$H/assets" ]; then
    mkdir -p $H/assets/sounds
    rm -f $H/assets/sounds/*.ogg $H/assets/sounds/*.mp3 2>/dev/null
    for f in $SHARE/assets/sounds/*.wav; do
        [ -f "$f" ] && ! cmp -s "$f" "$H/assets/sounds/${f##*/}" && cp -f "$f" "$H/assets/sounds/" 2>/dev/null
    done
fi
# firmware-managed icons: keep an SD-card copy of the XMB icon set in step with them
if [ "$ASSETS" = "$H/assets" ]; then
    for f in $SHARE/assets-managed/xmb/monochrome/png/*.png; do
        [ -f "$f" ] || continue
        t=$H/assets/xmb/monochrome/png/${f##*/}
        [ -d "${t%/*}" ] && ! cmp -s "$f" "$t" && cp -f "$f" "$t" 2>/dev/null
    done
fi

# controller profiles live in a writable copy so "Save Controller Profile" works and you can
# drop in your own .cfg files. Firmware-managed profiles are refreshed every boot; the large
# bundled set is copied once per firmware version (existing files are never overwritten).
AUTOC=$H/autoconfig
mkdir -p $AUTOC/udev
for f in $SHARE/autoconfig-managed/udev/*.cfg; do   # only write what differs: no SD card writes on a normal boot
    cmp -s "$f" "$AUTOC/udev/${f##*/}" || cp -f "$f" $AUTOC/udev/ 2>/dev/null
done
if [ -f $SHARE/autoconfig-managed/remove.txt ]; then
    while IFS= read -r n; do [ -n "$n" ] && rm -f "$AUTOC/udev/$n"; done < $SHARE/autoconfig-managed/remove.txt
fi
STAMP=$(cat $SHARE/autoconfig/.stamp 2>/dev/null)
if [ "$(cat $AUTOC/.stamp 2>/dev/null)" != "$STAMP" ]; then
    (
        for f in $SHARE/autoconfig/udev/*; do
            b=${f##*/}
            [ -e "$AUTOC/udev/$b" ] || cp "$f" "$AUTOC/udev/" 2>/dev/null
        done
        echo "$STAMP" > $AUTOC/.stamp
        sync
    ) &
fi

CONTENT=$SD/Games
[ -d $CONTENT ] || { U=$(cat /tmp/usbmnt/first 2>/dev/null); if [ -n "$U" ] && mountpoint -q "$U"; then CONTENT=$U; else CONTENT=$H; fi; }

cat > /tmp/ra-paths.cfg <<EOF
libretro_directory = "$CORES"
libretro_info_path = "$INFO"
assets_directory = "$ASSETS"
joypad_autoconfig_dir = "$AUTOC"
all_users_control_menu = "true"
wifi_driver = "nmcli"
input_exit_emulator = "nul"
input_player1_b = "x"
input_player1_a = "z"
input_player1_y = "a"
input_player1_x = "s"
input_player1_start = "enter"
input_player1_select = "rshift"
input_player1_l = "q"
input_player1_r = "w"
input_player1_up = "up"
input_player1_down = "down"
input_player1_left = "left"
input_player1_right = "right"
input_max_users = "8"
system_directory = "$H/system"
savefile_directory = "$H/saves"
savestate_directory = "$H/states"
screenshot_directory = "$H/screenshots"
playlist_directory = "$H/playlists"
thumbnails_directory = "$H/thumbnails"
log_dir = "$H/logs"
cheat_database_path = "$H/cheats"
video_shader_dir = "$H/shaders"
overlay_directory = "$H/overlays"
core_assets_directory = "$H/downloads"
rgui_config_directory = "$H/config"
content_database_path = "$H/database"
rgui_browser_directory = "$CONTENT"
recording_output_directory = "$H/recordings"
content_favorites_path = "$H/content_favorites.lpl"
content_history_path = "$H/content_history.lpl"
EOF

# Nintendo Switch Pro Controller (USB): the kernel has no driver for it, so load our minimal one and
# keep rebinding the pad to it whenever it is plugged in (hid-generic grabs it first).
# console RGB lighting: load driver, re-apply saved mode (1=white 2=orange 3=rgb)
if [ -f /lib/modules/lightmode.ko ]; then
    [ -d /sys/module/lightmode ] || insmod /lib/modules/lightmode.ko >> $LOG 2>&1
[ -d /sys/module/psrumble ] || insmod /lib/modules/psrumble.ko >> $LOG 2>&1   # rumble for PlayStation pads / Xbox BLE
    if [ "$SDMODE" = 1 ] && [ -f "$H/lightmode" ]; then
        lm=$(cat "$H/lightmode" 2>/dev/null)
        case "$lm" in 1|2|3) echo $lm > /sys/module/lightmode/parameters/mode 2>/dev/null;; esac
    fi
fi
# GPU clock 304 -> 400 MHz (setting: Settings > GPU Boost; default off, flag file $H/gpuboost = 1 turns it on)
if [ "$SDMODE" = 1 ] && [ -x /usr/bin/gpuclk ] && [ "$(cat $H/gpuboost 2>/dev/null)" = 1 ]; then
    /usr/bin/gpuclk on >> $LOG 2>&1
fi
[ -f /lib/modules/procon_min.ko ] && [ ! -d /sys/module/procon_min ] && insmod /lib/modules/procon_min.ko >> $LOG 2>&1
# 8BitDo SN30 Pro in D-input mode (USB): firmware only sends vendor report 4, decode it with our own driver.
[ -f /lib/modules/sn30d_min.ko ] && [ ! -d /sys/module/sn30d_min ] && insmod /lib/modules/sn30d_min.ko >> $LOG 2>&1
(
    while true; do
        for d in /sys/bus/hid/devices/0003:057E:2009.* /sys/bus/hid/devices/0003:2DC8:6001.*; do
            [ -e "$d" ] || continue
            n=${d##*/}
            case $n in *057E*) drv=procon_min;; *) drv=sn30d_min;; esac
            [ -d /sys/bus/hid/drivers/$drv ] || continue
            [ -e /sys/bus/hid/drivers/$drv/$n ] && continue      # already ours
            cur=$(readlink $d/driver 2>/dev/null); cur=${cur##*/}
            [ -n "$cur" ] && echo $n > /sys/bus/hid/drivers/$cur/unbind 2>/dev/null
            echo $n > /sys/bus/hid/drivers/$drv/bind 2>/dev/null
        done
        nap 1
    done
) &

# Xbox pads (xpad) that were already plugged in at power-up enumerate (after retries) but never start
# sending input until they are physically replugged. A USB reset does not help; cutting the port's power
# does the same as a replug, so power-cycle the hub port of every xpad device once, before RetroArch starts.
for l in /sys/bus/usb/drivers/xpad/[0-9]*:*; do
    [ -e "$l" ] || continue
    i=$(basename "$l"); d=${i%%:*}; hub=${d%.*}; port=${d##*.}
    [ -e /sys/bus/usb/devices/$hub/devnum ] || continue
    node=$(printf '/dev/bus/usb/%03d/%03d' $(cat /sys/bus/usb/devices/$hub/busnum) $(cat /sys/bus/usb/devices/$hub/devnum))
    echo "$(date) xpad device $d: power-cycling port $port of $hub (status $(/usr/bin/hubport $node $port status 2>&1))" >> $LOG
    /usr/bin/hubport $node $port off >> $LOG 2>&1; sleep 1
    echo "$(date)   after off: $(/usr/bin/hubport $node $port status 2>&1)" >> $LOG
    sleep 2
    /usr/bin/hubport $node $port on >> $LOG 2>&1
    w=0
    while [ $w -lt 16 ] && [ -z "$(ls /sys/bus/usb/devices/$d/$d:1.0/input 2>/dev/null)" ]; do sleep 0.5; w=$((w+1)); done
    echo "$(date)   after on: $(/usr/bin/hubport $node $port status 2>&1) input:$(ls /sys/bus/usb/devices/$d/$d:1.0/input 2>/dev/null) waited=$w" >> $LOG
done

# Rescue USB ports whose device failed to enumerate at power-up (seen with the Xbox One S pad:
# "device not accepting address ... unable to enumerate"). A replug fixes it, so power-cycle the
# hub port the same way (hub class request), for up to ~70 s, while RetroArch is already running.
(
    n=0
    while [ $n -lt 14 ]; do
        nap 5; n=$((n+1))
        for hub in /sys/bus/usb/devices/[0-9]-[0-9]*; do
            [ -e $hub/maxchild ] || continue
            rd $hub/maxchild; mc=$R; [ "$mc" -gt 0 ] 2>/dev/null || continue
            rd $hub/busnum; bn=$R; rd $hub/devnum; node=$(printf '/dev/bus/usb/%03d/%03d' $bn $R)
            p=1
            while [ $p -le $mc ]; do
                [ -d $hub.$p ] && { p=$((p+1)); continue; }      # working device: nothing to rescue
                st=$(/usr/bin/hubport $node $p status 2>/dev/null)
                if [ -n "$st" ] && [ $(( 0x$st & 1 )) -eq 1 ] && [ ! -d $hub.$p ]; then
                    echo "$(date) [$n] port $p of $hub connected (status $st) but no device: power cycling" >> $LOG
                    /usr/bin/hubport $node $p off >> $LOG 2>&1; sleep 2
                    echo "$(date)   after off: $(/usr/bin/hubport $node $p status 2>&1)" >> $LOG
                    /usr/bin/hubport $node $p on >> $LOG 2>&1; sleep 4
                    echo "$(date)   after on: $(/usr/bin/hubport $node $p status 2>&1) dev:$([ -d $hub.$p ] && echo yes || echo no)" >> $LOG
                fi
                p=$((p+1))
            done
        done
        done
) &

# Bluetooth (experimental, off unless $H/bt/enable exists)
[ -d /mnt/sdcard/retroarch ] && ( /usr/bin/bt-up.sh > /tmp/bt-up.out 2>&1 & )
[ -d /mnt/sdcard/retroarch ] && ( nice -n 10 /usr/bin/net-up.sh > /tmp/net-up.out 2>&1 & )
[ -d /mnt/sdcard/retroarch ] && ( nice -n 10 /usr/bin/wifi-up.sh > /tmp/wifi-up.out 2>&1 & )

# optional user hook: runs $H/hooks/boot.sh (if present) in the background at boot,
# like the stock firmware's agsp/runme.sh. Lets you add small test scripts without reflashing.
[ -f $H/hooks/boot.sh ] && ( sh $H/hooks/boot.sh > /tmp/hook.log 2>&1 & )

# keep RetroArch running; back off if it keeps crashing right away
fails=0
while true; do
    start=$(date +%s)
    [ -s $H/net/timezone ] && export TZ="$(cat $H/net/timezone)"   # Settings > Date/Time > Time Zone
    VB=""; OUT=/tmp/retroarch.out
    # opt-in debug: create a file named debug, debug.txt, debug.on or debug.log in the retroarch folder on the SD card
    # (or the SD card root); RetroArch then logs verbosely to retroarch/logs/retroarch-debug.log
    if [ $SDMODE = 1 ] && { [ -e $H/debug ] || [ -e $H/debug.txt ] || [ -e $H/debug.on ] || [ -e $H/debug.log ] || [ -e $SD/debug ] || [ -e $SD/debug.txt ] || [ -e $SD/debug.on ] || [ -e $SD/debug.log ]; }; then
        [ "$(wc -c < $H/logs/retroarch-debug.log 2>/dev/null || echo 0)" -gt 3000000 ] && rm -f $H/logs/retroarch-debug.log
        VB="--verbose --log-file $H/logs/retroarch-debug.log"
        cp /tmp/ra-launch.log $H/logs/launch.log 2>/dev/null
    fi
    nice -n -5 /usr/bin/retroarch --menu $VB \
        -c $H/retroarch.cfg --appendconfig /tmp/ra-paths.cfg >> $OUT 2>&1
    rc=$?
    echo "$(date) retroarch exited rc=$rc" >> $LOG
    if [ -f /tmp/run-commander ]; then
        # Main Menu > OD Commander: run the file manager, then start RetroArch again
        rm -f /tmp/run-commander
        sleep 1
        CH=/root; [ $SDMODE = 1 ] && { CH=$H/commander; mkdir -p $CH; }
        # SDL game-controller mapping for the console's bundled pad (other pads are in SDL's built-in database)
        # DualSense on this kernel (hid-generic): button codes differ from SDL's built-in map, D-pad = key events
        DSM="Sony DualSense,a:b1,b:b3,x:b14,y:b0,back:b6,start:b7,guide:b12,leftshoulder:b8,rightshoulder:b9,leftstick:b10,rightstick:b11,dpup:b15,dpleft:b16,dpright:b17,dpdown:b18,leftx:a0,lefty:a1,rightx:a2,righty:a5,lefttrigger:a3,righttrigger:a4,"
        NL='
'
        export SDL_GAMECONTROLLERCONFIG="03000000bc2000000055000011010000,Console pad,a:b1,b:b3,back:b6,x:b7,y:b12,leftshoulder:b17,rightshoulder:b0,${NL}030000004c050000e60c000011010000,$DSM${NL}030000004c050000e60c000000000000,$DSM${NL}050000004c050000e60c000011010000,$DSM${NL}050000004c050000e60c000000000000,$DSM${NL}"
        echo "$(date) starting commander" >> $LOG
        HOME=$CH SDL_VIDEODRIVER=kmsdrm SDL_NOMOUSE=1 SDL_AUDIODRIVER=dummy /usr/bin/commander > /tmp/commander.out 2>&1
        echo "$(date) commander exited rc=$?" >> $LOG
        fails=0
        continue
    fi
    if [ -f /tmp/run-native ]; then
        # Load Content > <anything>.arm (Native launcher core): run that native port from the SD card, then restart RetroArch.
        # Layout: /mnt/sdcard/Games/Native/<Game>/<name>.arm  (the game's files live next to the .arm)
        P=$(cat /tmp/run-native 2>/dev/null)
        rm -f /tmp/run-native
        D=$(dirname "$P"); B=$(basename "$P"); N=${B%.*}
        LG="$D/launch.log"
        { echo "$(date) launcher: native requested: $P"; ls -la "$D"; } > "$LG" 2>&1
        sync
        [ -f "$P" ] && chmod 755 "$P" 2>/dev/null
        if [ -x "$P" ]; then
            sleep 1
            # One layout for every native game: bottom face button (Cross / Xbox A) = A, left face button (Square / Xbox X) = B
            DSN="Sony DualSense,a:b3,b:b1,x:b0,y:b14,back:b6,start:b7,guide:b12,leftshoulder:b8,rightshoulder:b9,leftstick:b10,rightstick:b11,dpup:b15,dpleft:b16,dpright:b17,dpdown:b18,leftx:a0,lefty:a1,rightx:a2,righty:a5,lefttrigger:a3,righttrigger:a4,"
            NL='
'
            export SDL_GAMECONTROLLERCONFIG="030000004c050000e60c000011010000,$DSN${NL}030000004c050000e60c000000000000,$DSN${NL}050000004c050000e60c000011010000,$DSN${NL}050000004c050000e60c000000000000,$DSN${NL}"
            # native ports always run the GPU at 400 MHz (what SM64 does itself); log the clock before/after so a reset by RetroArch shows up
            if [ -x /usr/bin/gpuclk ]; then
                echo "gpu clock before: $(/usr/bin/gpuclk status 2>&1)" >> "$LG"
                echo "gpu clock after:  $(/usr/bin/gpuclk on 2>&1)" >> "$LG"
            fi
            ( cd "$D" && HOME="$D" SDL_VIDEODRIVER=kmsdrm SDL_NOMOUSE=1 "$P" > "$D/$N.err" 2>&1 )
            echo "$(date) $B exited rc=$?" >> "$LG"
            echo "$(date) $B exited rc=$?" >> $LOG
        else
            echo "$P not found or not executable" >> "$LG"
        fi
        sync
        fails=0
        continue
    fi
    now=$(date +%s)
    if [ $((now-start)) -lt 5 ]; then fails=$((fails+1)); else fails=0; fi
    [ $fails -ge 5 ] && { echo "too many fast exits, giving up" >> $LOG; break; }
    sleep 1
done
