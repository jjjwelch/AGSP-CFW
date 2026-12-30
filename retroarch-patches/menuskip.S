@ Menu overdraw fix. While no game is loaded the XMB menu used to paint, every frame:
@   1. the dummy core's blank frame, 2. an opaque black full-screen quad over it, 3. the background gradient.
@ The screen has already been cleared to black, so 1 and 2 are invisible. xmb_frame() now branches over 2, and the
@ space it leaves (72 bytes) holds this check, called by gl2_frame() in place of its glDrawArrays() for 1.
@ In:  r0-r2 = glDrawArrays arguments, r8 = gl2_t, sp/fp = gl2_frame's own frame
    .syntax unified
    .arch armv7-a
    .arm
    .global menuskip
menuskip:
    ldr     r3, [r8, #616]          @ gl->flags
    tst     r3, #0x80000            @ GL2_FLAG_MENU_TEXTURE_ENABLE
    beq     1f
    ldr     r3, [sp, #44]           @ menu_is_alive
    tst     r3, #1
    beq     1f
    ldr     r3, [fp, #24]           @ video_info
    ldrb    r3, [r3, #1280]         @ video_info->libretro_running
    cmp     r3, #0
    bxeq    lr                      @ menu up, no game loaded: nothing of this quad would be seen
1:  b       GL_DRAW_ARRAYS
    .size menuskip, . - menuskip
    .section .note.GNU-stack,"",%progbits
