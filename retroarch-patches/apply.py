#!/usr/bin/env python3
"""Apply the performance patches to the AGSP RetroArch 1.22.2 binary (v277 build).
usage: apply.py <retroarch in> <retroarch out>     needs arm-linux-gnueabihf-gcc/objcopy
Every site is checked against the expected original bytes; nothing is written if anything differs."""
import hashlib, os, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SHA_IN = "1a1442158cae6753eb121d52b76e34966116b60f8e9a1b974f29188585932ef5"
TEXT_VA, TEXT_OFF = 0x5c0390, 0x5a0390
MEMCPY, MEMCPY_MAX = 0xac0780, 0x110
BLANK_BNE, CAVE, CAVE_END = 0x751b78, 0x751b7c, 0x751bc4
FRAME_DRAW, GL_DRAW = 0x824e90, 0xaf7a50
off = lambda va: va - TEXT_VA + TEXT_OFF
def branch(frm, to, link=False): return struct.pack('<I', (0xeb000000 if link else 0xea000000) | (((to - frm - 8) >> 2) & 0xffffff))
def asm(src, base, defs=()):
    with tempfile.TemporaryDirectory() as t:
        o, e, b = (os.path.join(t, x) for x in ('o', 'e', 'b'))
        subprocess.check_call(['arm-linux-gnueabihf-gcc', '-c', '-o', o, os.path.join(HERE, src)])
        subprocess.check_call(['arm-linux-gnueabihf-ld', '-Ttext', hex(base), '-e', hex(base), *['--defsym=' + d for d in defs], '-o', e, o])
        subprocess.check_call(['arm-linux-gnueabihf-objcopy', '-O', 'binary', '-j', '.text', e, b])
        return open(b, 'rb').read()
d = bytearray(open(sys.argv[1], 'rb').read())
if hashlib.sha256(d).hexdigest() != SHA_IN: sys.exit('input is not the RetroArch binary these patches were made for')
def expect(va, want): assert d[off(va):off(va) + len(want)] == want, hex(va)
expect(BLANK_BNE, struct.pack('<I', 0x1a000011))
expect(FRAME_DRAW, branch(FRAME_DRAW, GL_DRAW, True))
expect(MEMCPY, bytes.fromhex('30482de908b08de2'))
expect(MEMCPY + MEMCPY_MAX - 4, bytes.fromhex('3088bde8'))
fc = asm('fastcopy.S', MEMCPY); ms = asm('menuskip.S', CAVE, ['GL_DRAW_ARRAYS=%#x' % GL_DRAW])
assert len(fc) <= MEMCPY_MAX, len(fc); assert len(ms) <= CAVE_END - CAVE, len(ms)
d[off(MEMCPY):off(MEMCPY) + MEMCPY_MAX] = fc.ljust(MEMCPY_MAX, b'\0')
d[off(BLANK_BNE):off(BLANK_BNE) + 4] = branch(BLANK_BNE, CAVE_END)
d[off(CAVE):off(CAVE_END)] = ms.ljust(CAVE_END - CAVE, b'\0')
d[off(FRAME_DRAW):off(FRAME_DRAW) + 4] = branch(FRAME_DRAW, CAVE, True)
open(sys.argv[2], 'wb').write(d); os.chmod(sys.argv[2], 0o755)
print('patched: fastcopy %d/%d bytes, menuskip %d/%d bytes' % (len(fc), MEMCPY_MAX, len(ms), CAVE_END - CAVE))
