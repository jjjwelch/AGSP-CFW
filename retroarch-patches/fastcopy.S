@ memcpy for Cortex-A7, replaces the generic copy that the compiler linked into RetroArch (0x110 bytes, 16 bytes per
@ loop, no prefetch). Same contract: r0=dst r1=src r2=len, returns dst. Must not exceed 0x110 bytes.
    .syntax unified
    .arch armv7-a
    .fpu neon
    .arm
    .global fastcopy
    .type fastcopy, %function
fastcopy:
    push    {r4, r5, fp, lr}
    cmp     r2, #15
    bhi     .Lge16
    cmp     r2, #3
    bhi     .Lge4
    cmp     r2, #0
    popeq   {r4, r5, fp, pc}
    sub     r4, r2, #1              @ 1..3 bytes
    ldrb    r3, [r1, r2, lsr #1]
    ldrb    r5, [r1]
    ldrb    r1, [r1, r4]
    strb    r5, [r0]
    strb    r3, [r0, r2, lsr #1]
    strb    r1, [r0, r4]
    pop     {r4, r5, fp, pc}
.Lge4:                              @ 4..15 bytes
    sub     r3, r2, #4
    and     r2, r2, #8              @ 0 or 8, used shifted right by one
    ldr     ip, [r1]
    sub     r5, r3, r2, lsr #1
    ldr     lr, [r1, r3]
    ldr     r4, [r1, r2, lsr #1]
    ldr     r1, [r1, r5]
    str     ip, [r0]
    str     r4, [r0, r2, lsr #1]
    str     r1, [r0, r5]
    str     lr, [r0, r3]
    pop     {r4, r5, fp, pc}
.Lge16:
    sub     r5, r2, #16             @ offset of the last 16 bytes
    cmp     r2, #63
    bhi     .Lbig
    mov     r3, #16                 @ 16..63 bytes: everything is loaded before anything is stored
    and     r2, r3, r2, lsr #1      @ 0 or 16
    sub     r3, r5, r2, lsl #1
    vld1.8  {d16-d17}, [r1], r2
    vld1.8  {d18-d19}, [r1], r3
    vld1.8  {d20-d21}, [r1], r2
    vld1.8  {d22-d23}, [r1]
    mov     r4, r0
    vst1.8  {d16-d17}, [r4], r2
    vst1.8  {d18-d19}, [r4], r3
    vst1.8  {d20-d21}, [r4], r2
    vst1.8  {d22-d23}, [r4]
    pop     {r4, r5, fp, pc}
.Lbig:                              @ 64 bytes and up
    add     r4, r1, r5
    vld1.8  {d24-d25}, [r4]         @ last 16 bytes, read before anything is stored
    and     r3, r0, #15
    mov     lr, r0
    rsb     r3, r3, #16             @ 1..16 bytes to a 16-byte aligned destination
    vld1.8  {d16-d17}, [r1], r3
    sub     r2, r2, r3
    vst1.8  {d16-d17}, [lr], r3
    subs    r2, r2, #64
    blo     3f
2:  pld     [r1, #256]              @ 64 bytes (one cache line) per loop, four lines of prefetch
    vld1.8  {d16-d19}, [r1]!
    vld1.8  {d20-d23}, [r1]!
    subs    r2, r2, #64
    vstmia  lr!, {d16-d23}
    bhs     2b
3:  adds    r2, r2, #48             @ remaining - 16
    bmi     5f
4:  vld1.8  {d16-d17}, [r1]!
    subs    r2, r2, #16
    vst1.8  {d16-d17}, [lr]!
    bpl     4b
5:  add     r5, r0, r5
    vst1.8  {d24-d25}, [r5]
    pop     {r4, r5, fp, pc}
    .size fastcopy, . - fastcopy
    .section .note.GNU-stack,"",%progbits
