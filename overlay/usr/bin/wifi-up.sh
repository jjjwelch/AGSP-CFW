#!/bin/sh
# USB Wi-Fi bring-up (AIC8800-family adapters).
# Loads the drivers when a supported adapter is plugged in (also hot-plug). Disable with an empty file retroarch/wifi/disable.
W=/mnt/sdcard/retroarch/wifi
L=/dev/null
mkdir -p $W 2>/dev/null
[ -f $W/disable ] && exit 0
mkdir /tmp/wifi-up.lock 2>/dev/null || exit 0
log() { :; }
. /usr/lib/agsp/common.sh
log "=== wifi-up start; kernel $(uname -r)"
M=/lib/modules/aic8800
# adapters this driver set knows (vendor:product). a69c/368b are AIC's own ids, 2357/2604 are TP-Link/Tenda re-brands.
known() {
    case "$1" in
    *:5721) return 1;;          # still in fake mass-storage mode - see switch_storage
    a69c:*|368b:*) return 0;;
    2604:00[12][0-9a-f]|2604:001[0-9a-f]) return 0;;
    2357:014[b-f]|2357:0147) return 0;;
    0bda:b82b|0bda:b820|0bda:c82[01ab]|0bda:c811|0bda:8811|0bda:c80c) return 0;;   # Realtek RTL8821CU/8811CU (Wi-Fi 5 + BT)
    esac
    return 1
}
find_adapter() {
    for d in /sys/bus/usb/devices/*; do
        [ -f $d/idVendor ] || continue
        rd $d/idVendor; id=$R; rd $d/idProduct; id=$id:$R
        known $id && return 0
    done
    id=
    return 1
}
# AIC sticks appear first as a tiny USB "disk" (a69c:5721); an SCSI eject switches them to Wi-Fi mode
switch_storage() {
    for d in /sys/bus/usb/devices/*; do
        [ -f $d/idVendor ] || continue
        rd $d/idVendor; [ "$R" = a69c ] || continue
        rd $d/idProduct; [ "$R" = 5721 ] || continue
        b=${d##*/}
        case " $SWITCHED " in *" $b "*) continue;; esac
        SWITCHED="$SWITCHED $b"
        log "storage-mode adapter at $b - switching to Wi-Fi mode"
        aic-switch $b >>$L 2>&1
        log "switch result: $?"
    done
}
SWITCHED=""
nodiag=0
diag() { :; }
loaded=0
wifi_watch() {   # keep an address on wlan0 while associated (saved networks reconnect by themselves)
    have=0; k=0
    while :; do
        # connected and addressed: only look closer every 30 s
        rd /sys/class/net/wlan0/carrier; k=$((k+1))
        if [ "$R" = 1 ] && [ $have = 1 ] && [ $((k%6)) != 0 ]; then nap 5; continue; fi
        have=0
        if [ "$(wpa_cli -p /var/run/wpa_supplicant -i wlan0 status 2>/dev/null | sed -n 's/^wpa_state=//p')" = COMPLETED ]; then
            ip=$(ifconfig wlan0 2>/dev/null | sed -n 's/.*inet addr:\([0-9.]*\).*/\1/p')
            [ -n "$ip" ] && have=1
            if [ -z "$ip" ] && ! ps | grep -q '[u]dhcpc.*wlan0'; then
                log "associated - requesting an address"
                udhcpc -b -i wlan0 -t 10 -T 3 -S >>$L 2>&1
                touch /mnt/sdcard/retroarch/net/synctime 2>/dev/null
            fi
        fi
        nap 5
    done
}
while true; do
    switch_storage
    if [ $loaded = 0 ]; then
        find_adapter
        if [ -n "$id" ]; then
            log "adapter found: $id"
            n=$(cat $W/trying 2>/dev/null || echo 0)
            if [ -f $W/crashed ]; then log "drivers skipped: an earlier attempt crashed the console (delete wifi/crashed to retry)"; loaded=2
            elif [ "$n" -ge 3 ] 2>/dev/null; then mv -f $W/trying $W/crashed; sync; log "3 attempts ended early - drivers skipped"; loaded=2
            else
                echo $((n+1)) > $W/trying; sync
                log "insmod cfg80211"; insmod $M/cfg80211.ko >>$L 2>&1; sync
                case "$id" in
                0bda:*)
                    log "insmod 8821cu (Realtek)"; insmod /lib/modules/rtl/8821cu.ko >>$L 2>&1; sync;;
                *)
                    log "insmod aic_load_fw"; insmod $M/aic_load_fw.ko >>$L 2>&1; sync
                    sleep 4
                    log "insmod aic8800_fdrv"; insmod $M/aic8800_fdrv.ko >>$L 2>&1; sync;;
                esac
                i=0; while [ $i -lt 20 ] && [ ! -d /sys/class/net/wlan0 ]; do sleep 1; i=$((i+1)); done
                diag "after load" 60
                if [ -d /sys/class/net/wlan0 ]; then
                    ifconfig wlan0 up >>$L 2>&1
                    log "wlan0 is up: $(cat /sys/class/net/wlan0/address)"
                    [ -f $W/disable ] || ( /usr/bin/wifictl start >>$L 2>&1; wifi_watch ) &
                else log "no wlan0 appeared"; fi
                loaded=1
                ( sleep 25; rm -f $W/trying ) &
            fi
        fi
    fi
    if [ $loaded = 0 ]; then
        nodiag=$((nodiag+1))
        # no supported adapter yet: after ~20 s list every USB device once, so an unknown adapter's id is visible
        [ $nodiag = 4 ] && diag "no supported adapter found" 30
    fi
    nap 5
done
