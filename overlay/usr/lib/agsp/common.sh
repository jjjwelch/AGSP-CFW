# Shared helpers for the background scripts (sourced). Nothing in here starts a process in the common case:
# these run while games are being played, and every fork costs a few milliseconds on this CPU.

# nap SECONDS - sleep without starting /bin/sleep (read with a timeout on a pipe nobody writes to)
[ -p /tmp/.nap ] || mkfifo /tmp/.nap 2>/dev/null
if [ -p /tmp/.nap ] && exec 9<>/tmp/.nap; then
    nap() { read -t "$1" -r _nap <&9; return 0; }
else
    nap() { sleep "$1"; }
fi

# rd FILE - first line of a (sysfs) file into $R, empty if it cannot be read
rd() { R=; { read -r R < "$1"; } 2>/dev/null; return 0; }
