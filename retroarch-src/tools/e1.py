import re,os
R='/home/claude/ra-agsp/'
class F:
    def __init__(s,p): s.p=R+p;s.s=open(s.p,encoding='utf8').read()
    def sub(s,a,b,n=1):
        c=s.s.count(a)
        if c!=n: raise SystemExit('%s: %d matches for %r'%(s.p,c,a[:90]))
        s.s=s.s.replace(a,b);return s
    def rx(s,a,b,n=None,f=0):
        s.s,c=re.subn(a,b,s.s,flags=f)
        if n is not None and c!=n: raise SystemExit('%s: rx %d for %r'%(s.p,c,a[:90]))
        return s
    def w(s): open(s.p,'w',encoding='utf8').write(s.s)
def go():
    f=F('configuration.h')
    for x in ('unsigned input_touch_scale','unsigned video_rotation','unsigned screen_orientation','unsigned midi_volume','unsigned video_autoswitch_refresh_rate','float video_autoswitch_pal_threshold','float input_sensor_accelerometer_sensitivity','float input_sensor_gyroscope_sensitivity','char midi_driver\\[32\\]','char midi_input\\[32\\]','char midi_output\\[32\\]','bool input_sensors_enable'):
        f.rx(r'\n\s*'+x+r';[^\n]*','',1)
    f.rx(r'(\n\s*unsigned netplay_chat_color_msg;)',r'\1\n      unsigned netplay_chat_color_name_preset; /* 0 = custom, else menu font colour list entry */\n      unsigned netplay_chat_color_msg_preset;',1)
    f.rx(r'(\n\s*unsigned menu_font_color_red;)',r'\n      unsigned menu_font_color_preset;\1',1);f.w()
    f=F('configuration.c')
    for k in ('midi_driver','midi_input','midi_output','input_sensors_enable','video_autoswitch_pal_threshold','input_sensor_accelerometer_sensitivity','input_sensor_gyroscope_sensitivity','midi_volume','video_autoswitch_refresh_rate','video_rotation','screen_orientation','input_touch_scale'):
        f.rx(r'\n   SETTING_\w+\("%s",[^\n]*'%k,'',1)
    f.rx(r'(\n   SETTING_UINT\("menu_font_color_red")',r'\n   SETTING_UINT("menu_font_color_preset",        &settings->uints.menu_font_color_preset, true, DEFAULT_MENU_FONT_COLOR_PRESET, false);\1',1)
    f.rx(r'(\n   SETTING_UINT\("netplay_chat_color_msg",[^\n]*)',r'\1\n   SETTING_UINT("netplay_chat_color_name_preset",     &settings->uints.netplay_chat_color_name_preset, true, DEFAULT_NETPLAY_CHAT_COLOR_NAME_PRESET, false);\n   SETTING_UINT("netplay_chat_color_msg_preset",      &settings->uints.netplay_chat_color_msg_preset, true, DEFAULT_NETPLAY_CHAT_COLOR_MSG_PRESET, false);',1)
    f.w()
    f=F('config.def.h')
    f.rx(r'(#define DEFAULT_MENU_FONT_COLOR_RED[^\n]*)',r'\1\n#define DEFAULT_MENU_FONT_COLOR_PRESET 0',1)
    f.rx(r'(#define DEFAULT_NETPLAY_CHAT_COLOR_MSG [^\n]*)',r'\1\n#define DEFAULT_NETPLAY_CHAT_COLOR_NAME_PRESET 8\n#define DEFAULT_NETPLAY_CHAT_COLOR_MSG_PRESET 0',1)
    f.rx(r'(#define DEFAULT_MENU_STARTUP_PAGE\s+)\w+',r'\1MENU_STARTUP_PAGE_FAVORITES',1);f.w()
if __name__=='__main__':go()
