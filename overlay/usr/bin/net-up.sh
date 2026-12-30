#!/bin/sh
# USB Ethernet bring-up. Kernel already has the usb-net drivers (r8152, asix, ax88179, cdc_ether/ncm, dm9601, smsc95xx...).
# Watches for ethN interfaces (also hot-plug), brings each up and runs DHCP.
# Optional SSH: put your public key in retroarch/net/authorized_keys (root login by key only).
# Disable with an empty file retroarch/net/disable.
N=/mnt/sdcard/retroarch/net
L=/dev/null
mkdir -p $N 2>/dev/null
[ -f $N/disable ] && exit 0
log() { :; }
. /usr/lib/agsp/common.sh
mkdir /tmp/net-up.lock 2>/dev/null || exit 0   # one instance only
log "=== net-up start; kernel $(uname -r)"
diag() { :; }
# drivers: this kernel has no USB Ethernet support built in, so load our modules, one logged step at a time.
# Crash guard: "trying" marker stays until the adapter has run ~20 s; if it is still there next boot the
# previous attempt crashed the console, so drivers are skipped (delete net/crashed to try again).
M=/lib/modules/net
[ -f $N/v70 ] || { rm -f $N/crashed $N/trying; touch $N/v70; }   # new firmware: forget old crash marks
step() { :; }
if [ -f $N/crashed ]; then log "drivers skipped: previous attempt crashed (delete net/crashed to retry)"; N_SKIP=1
elif [ "$(cat $N/trying 2>/dev/null || echo 0)" -ge 3 ] 2>/dev/null; then mv -f $N/trying $N/crashed; sync; log "3 boots in a row ended before the adapter ran 20 s - drivers skipped (delete net/crashed to retry)"; N_SKIP=1
else
    # count unfinished attempts: a power-off during the first 20 s must not disable networking for good
    echo $(( $(cat $N/trying 2>/dev/null || echo 0) + 1 )) > $N/trying; sync
    step "insmod netchk"
    if insmod $M/netchk.ko >>$L 2>&1; then dmesg | grep NETCHK | tail -3 >> $L; ok=1; else dmesg | grep NETCHK >> $L; ok=0; fi
    sync
    if [ $ok = 1 ]; then
    step "insmod mii"; insmod $M/mii.ko >>$L 2>&1
    step "insmod usbnet"; insmod $M/usbnet.ko >>$L 2>&1
    if grep -qs -i '^0bda' /sys/bus/usb/devices/*/idVendor; then
        step "insmod r8152"; insmod $M/r8152.ko >>$L 2>&1; step "r8152 done"
    else
        for m in cdc_ether rndis_host asix ax88179_178a dm9601 smsc95xx; do step "insmod $m"; insmod $M/$m.ko >>$L 2>&1; done
    fi
    else log "kernel layout does not match - network drivers NOT loaded"; rm -f $N/trying
    fi
fi
sleep 3
grep -E "skbuff_head_cache" /proc/slabinfo >> $L 2>&1
diag boot
sleep_diag=0

if [ -s $N/authorized_keys ]; then
    mount -t tmpfs -o mode=700 tmpfs /root 2>/dev/null
    mkdir -p /root/.ssh && chmod 700 /root/.ssh
    cp $N/authorized_keys /root/.ssh/authorized_keys && chmod 600 /root/.ssh/authorized_keys
    log "ssh key installed"
fi
# make sure sshd is running, key-only (-s disables passwords)
if ! pidof dropbear >/dev/null 2>&1; then
    mkdir -p /var/run/dropbear
    /usr/sbin/dropbear -R -s -E 2>>$L && log "dropbear started (key only)"
fi
synctime() {
    for u in www.google.com example.com neverssl.com; do
        d=$(wget -T 6 -S -q -O /dev/null "http://$u/" 2>&1 | grep -i '^ *Date:' | head -1 | sed 's/^ *[Dd]ate: *//')
        [ -n "$d" ] || continue
        set -- $d    # Mon, 02 Nov 2026 05:50:00 GMT
        m=$(echo "JanFebMarAprMayJunJulAugSepOctNovDec" | awk -v m="$3" '{print (index($0,m)+2)/3}')
        if [ -n "$m" ] && date -u -s "$4-$m-$2 $5" >/dev/null 2>&1; then log "time set from $u: $(date)"; return 0; fi
    done
    rdate -s time.nist.gov >>$L 2>&1 && { log "time set via rdate: $(date)"; return 0; }
    log "time sync failed"; return 1
}
cfgget() { sed -n "s/^$1=//p" $N/netcfg 2>/dev/null | head -1; }
ftp_sync() {   # keep the FTP server in line with the "FTP Server" menu switch
    if [ -f $N/noftp ]; then
        pidof busybox-ftp >/dev/null 2>&1 && { killall busybox-ftp 2>/dev/null; log "ftp server stopped"; }
    elif ! pidof busybox-ftp >/dev/null 2>&1; then
        /usr/bin/busybox-ftp tcpsvd -E 0.0.0.0 21 /usr/bin/busybox-ftp ftpd -w /mnt/sdcard >>$L 2>&1 &
        log "ftp server started on port 21 (anonymous, root = SD card)"
    fi
}
configure() {   # $1 = interface; DHCP or static per retroarch/net/netcfg (menu: Settings > Network)
    i=$1
    for pid in $(ps | awk -v i="$i" '/[u]dhcpc/ && $0 ~ ("-i " i) {print $1}'); do kill $pid 2>/dev/null; done
    ifconfig $i up 2>>$L
    if [ "$(cfgget MODE)" = static ] && [ -n "$(cfgget IP)" ]; then
        mask=$(cfgget MASK); [ -n "$mask" ] || mask=255.255.255.0
        ifconfig $i "$(cfgget IP)" netmask $mask 2>>$L
        route del default 2>/dev/null
        [ -n "$(cfgget GW)" ] && route add default gw "$(cfgget GW)" dev $i 2>>$L
        [ -n "$(cfgget DNS)" ] && echo "nameserver $(cfgget DNS)" > /tmp/resolv.conf
        log "$i: static $(cfgget IP) mask $mask gw $(cfgget GW) dns $(cfgget DNS)"
    else
        udhcpc -b -i $i -t 10 -T 3 -S >>$L 2>&1
        sleep 4
        log "$i: dhcp $(ifconfig $i | grep 'inet addr' | head -1)"
    fi
}
getip() { ifconfig $1 2>/dev/null | sed -n 's/.*inet addr:\([0-9.]*\).*/\1/p' | head -1; }
hasdef() { route -n 2>/dev/null | awk -v d="$1" '$1=="0.0.0.0" && (d=="" || $NF==d) {f=1} END{exit !f}'; }
status() {   # one-line state for the menu
    ip=
    [ -n "$act" ] && ip=$(getip $act)
    if [ -n "$ip" ]; then
        if [ "$act" != wlan0 ] && [ "$(cfgget MODE)" = static ]; then echo "$act $ip (Static)" > /tmp/net.status; else echo "$act $ip (DHCP)" > /tmp/net.status; fi
    elif [ -n "$confd" ]; then echo "$confd - no address yet" > /tmp/net.status
    else echo "No adapter" > /tmp/net.status; fi
}
choose_active() {   # Settings > Network > Connection Type: which adapter carries the traffic when both are connected
    wif=; [ -n "$confd" ] && [ "$confd" != wlan0 ] && wif=$confd
    eip=; [ -n "$wif" ] && eip=$(getip $wif)
    wip=$(getip wlan0)
    new=
    if [ -f $N/conntype_wifi ]; then
        if [ -n "$wip" ]; then new=wlan0; elif [ -n "$eip" ]; then new=$wif; fi
    else
        if [ -n "$eip" ]; then new=$wif; elif [ -n "$wip" ]; then new=wlan0; fi
    fi
    [ -z "$new" ] && new=$confd
    if [ "$new" != "$act" ]; then
        log "active connection: ${new:-none} (wired=${wif:-none} $eip, wlan0=${wip:-none})"
        act=$new; routed=0
    fi
    [ -n "$act" ] || return
    # the adapter that is not in use must not hold a default route
    for x in $wif wlan0; do
        [ "$x" = "$act" ] && continue
        n2=0; while hasdef $x && [ $n2 -lt 5 ]; do route del default dev $x 2>/dev/null; n2=$((n2+1)); done
    done
    if [ $routed = 0 ] && [ -n "$(getip $act)" ]; then
        routed=1
        if ! hasdef $act; then
            if [ "$act" != wlan0 ] && [ "$(cfgget MODE)" = static ] && [ -n "$(cfgget GW)" ]; then
                route add default gw "$(cfgget GW)" dev $act 2>>$L
            else
                udhcpc -n -q -i $act -t 3 -T 2 -S >>$L 2>&1
            fi
            log "default route restored via $act"
        fi
    fi
}
timed=0
confd=
act=
routed=0
n=0
[ -f $N/nosync ] && timed=1    # clock sync at boot switched off
# Watch for changes without starting any process: the full pass below (ifconfig, route, ...) only runs when an
# interface, its link or a setting changed, for 30 s after that (if there is any adapter), and otherwise every 15 s to notice lost leases.
sig=none
hot=0
signature() {
    S=
    for p in /sys/class/net/*; do
        i=${p##*/}
        case $i in lo|p2p*|sit*|bond*|dummy*|ip6*|gre*|tunl*) continue;; esac
        rd $p/carrier; S="$S $i:$R"
    done
    IFS_UP=$S
    for f in conntype_wifi noftp netcfg; do [ -e $N/$f ] && S="$S $f"; done
}
while :; do
    n=$((n+1))
    [ $n = 7 ] && rm -f $N/trying   # ~20 s without a crash: attempt finished
    signature
    if [ "$S" != "$sig" ] || [ -f $N/apply ] || [ -f $N/synctime ]; then sig=$S; hot=$n; [ -n "$IFS_UP" ] && hot=$((n+10)); fi
    if [ $n -gt $hot ] && { [ -z "$IFS_UP" ] || [ $((n%5)) != 0 ]; }; then nap 3; continue; fi
    if [ -f $N/apply ]; then rm -f $N/apply; log "apply requested"; confd=; fi
    for p in /sys/class/net/*; do
        i=${p##*/}
        case $i in lo|wlan*|p2p*|sit*|bond*|dummy*|ip6*|gre*) continue;; esac
        [ -d $p/device ] || continue
        if [ "$confd" != "$i" ]; then
            log "interface $i: $(cat $p/address 2>/dev/null) driver=$(basename $(readlink $p/device/driver) 2>/dev/null)"
            configure $i
            confd=$i
            [ $timed = 0 ] && synctime && timed=1
        fi
    done
    if [ -z "$confd" ]; then   # no wired adapter: use Wi-Fi once it has an address
        w=$(ifconfig wlan0 2>/dev/null | sed -n 's/.*inet addr:\([0-9.]*\).*/\1/p')
        if [ -n "$w" ]; then confd=wlan0; log "using wlan0 $w"; [ $timed = 0 ] && synctime && timed=1; fi
    fi
    if [ -f $N/synctime ]; then rm -f $N/synctime; synctime; fi
    choose_active
    [ -n "$act" ] && ftp_sync
    status
    nap 3
done
