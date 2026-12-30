#!/bin/bash
# runra.sh <seconds> <outfile> <args...>   (env FM_* passed through); schedule: $SCHED lines "t cmd"
A=/home/claude/fw/aroot; T=$1; O=$2; shift 2
[ -n "$SCHED" ] && ( echo "$SCHED" | while read t c; do sleep $t; if [[ $c == shot* ]]; then echo "/tmp/ra/${c#shot }.ppm" > $A/tmp/x; mv $A/tmp/x $A/tmp/fm.shot; else python3 -c "import socket,sys;socket.socket(socket.AF_INET,socket.SOCK_DGRAM).sendto(sys.argv[1].encode(),('127.0.0.1',55355))" "$c"; fi; done ) &
timeout -k 2 $T chroot $A /usr/bin/qemu-arm-static -E LD_PRELOAD=libmali.so.1 $QARGS ${RABIN:-/usr/bin/retroarch} "$@" > $O 2>&1
