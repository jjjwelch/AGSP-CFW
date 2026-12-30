import sys,re;sys.path.insert(0,'/home/claude/tools')
from e1 import F
def drop(f,target,n=1):
    """remove whole CONFIG_xxx(...) blocks whose target is `target`"""
    for _ in range(n):
        k=f.s.find(target)
        if k<0: raise SystemExit('no '+target)
        a=f.s.rfind('CONFIG_',0,k);a=f.s.rfind('\n',0,a)+1
        e=f.s.index('\n\n',k)+2
        f.s=f.s[:a]+f.s[e:]
if __name__=='__main__':
    f=F('menu/menu_setting.c')
    for t in ('&settings->uints.video_autoswitch_refresh_rate,','&settings->floats.video_autoswitch_pal_threshold,','&settings->uints.video_rotation,','&settings->uints.screen_orientation,','&settings->uints.input_touch_scale,','&settings->bools.input_sensors_enable,','&settings->floats.input_sensor_accelerometer_sensitivity,','&settings->floats.input_sensor_gyroscope_sensitivity,'): drop(f,t)
    f.rx(r'      case MENU_ENUM_LABEL_SCREEN_ORIENTATION:\n#ifndef ANDROID.*?#endif\n         break;\n','',1,re.S)
    f.rx(r'      case MENU_ENUM_LABEL_MIDI_INPUT:\n         midi_driver_set_input.*?midi_driver_set_volume[^\n]*\n         break;\n',lambda m:'#ifdef HAVE_MIDI\n'+m[0]+'#endif\n',1,re.S)
    f.rx(r'            string_options_entries\[j\]\.target          = settings->arrays\.midi_driver;.*?j\+\+;\n',lambda m:'#ifdef HAVE_MIDI\n'+m[0]+'#endif\n',1,re.S)
    f.rx(r'      case SETTINGS_LIST_MIDI:\n.*?         break;\n',lambda m:'#ifdef HAVE_MIDI\n'+m[0]+'#endif\n',None,re.S)
    f.w()
    f=F('retroarch.c')
    f.sub('   if (flags & DRIVER_MIDI_MASK)\n      midi_driver_free();\n','#ifdef HAVE_MIDI\n   if (flags & DRIVER_MIDI_MASK)\n      midi_driver_free();\n#endif\n')
    f.rx(r'(      case STRING_LIST_MIDI_DRIVERS:\n)(.*?)(         break;\n)',r'\1#ifdef HAVE_MIDI\n\2#endif\n\3',1,re.S)
    f.sub('(float)settings->uints.input_touch_scale','(float)DEFAULT_TOUCH_SCALE')
    f.sub('settings->uints.video_autoswitch_refresh_rate','DEFAULT_AUTOSWITCH_REFRESH_RATE');f.w()
    f=F('configuration.c')
    for a in ('      case MIDI_NULL:\n         break;\n   }\n\n   return "null";\n}\n',):pass
    f.rx(r'const char \*config_get_default_midi\(void\)\n.*?STRING_LIST_MIDI_DRIVERS, NULL\);\n}\n',lambda m:'#ifdef HAVE_MIDI\n'+m[0]+'#endif\n',1,re.S)
    f.sub('   const char *def_midi             = config_get_default_midi();\n','')
    f.sub('   if (def_midi)\n      configuration_set_string(settings,\n            settings->arrays.midi_driver,\n            def_midi);\n','')
    f.sub('   configuration_set_string(settings,\n         settings->arrays.midi_input,\n         DEFAULT_MIDI_INPUT);\n   configuration_set_string(settings,\n         settings->arrays.midi_output,\n         DEFAULT_MIDI_OUTPUT);\n\n','')
    f.rx(r'   /\* MIDI fallback for old OFF-string \*/\n.*?DEFAULT_MIDI_OUTPUT\);\n\n','',1,re.S);f.w()
    f=F('gfx/video_shader_parse.c');f.sub('config_get_ptr()->uints.video_rotation * 90','0').sub('config_get_ptr()->uints.screen_orientation * 90','0');f.w()
    f=F('gfx/video_driver.c');f.sub('settings->floats.video_autoswitch_pal_threshold','DEFAULT_AUTOSWITCH_PAL_THRESHOLD').sub('settings->uints.video_autoswitch_refresh_rate','DEFAULT_AUTOSWITCH_REFRESH_RATE')
    f.rx(r'   if \(\(enum rotation\)settings->uints\.screen_orientation != ORIENTATION_NORMAL\)\n[^\n]*\n\n','',1);f.w()
    f=F('input/input_driver.c');f.sub('(float)settings->uints.input_touch_scale','(float)DEFAULT_TOUCH_SCALE').sub('config_get_ptr()->bools.input_sensors_enable','true')
    f.sub('''   settings_t *settings      = config_get_ptr();
   bool input_sensors_enable = settings->bools.input_sensors_enable;
   float sensitivity         = 1.0f;
   if (id >= RETRO_SENSOR_ACCELEROMETER_X && id <= RETRO_SENSOR_ACCELEROMETER_Z)
      sensitivity = settings->floats.input_sensor_accelerometer_sensitivity;
   else if (id >= RETRO_SENSOR_GYROSCOPE_X && id <= RETRO_SENSOR_GYROSCOPE_Z)
      sensitivity = settings->floats.input_sensor_gyroscope_sensitivity;
   return input_driver_get_sensor(port, input_sensors_enable, id) * sensitivity;''','   return input_driver_get_sensor(port, true, id);');f.w()
    f=F('menu/menu_driver.c');f.sub('settings->uints.input_touch_scale','DEFAULT_TOUCH_SCALE');f.w()
