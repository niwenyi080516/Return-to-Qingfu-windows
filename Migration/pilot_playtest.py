import unreal as u, time, os, math, json, traceback
from pathlib import Path
ROOT=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
OUT=ROOT/'Migration'
OUT.mkdir(exist_ok=True)
LEVEL=u.get_editor_subsystem(u.LevelEditorSubsystem)
EDITOR=u.get_editor_subsystem(u.UnrealEditorSubsystem)
T0=time.perf_counter()
state={'started':None,'points':{},'samples_ms':[],'world':None,'screens':[]}
def pt(v): return [round(float(v.x),2),round(float(v.y),2),round(float(v.z),2)]
def finish(err=None):
    state['error']=err; state['elapsed_wall']=round(time.perf_counter()-T0,3)
    if state['samples_ms']:
        ls=sorted(state['samples_ms']); state['perf']={'n':len(ls),'mean_fps_from_wall':1000/(sum(ls)/len(ls)),'median_ms':ls[len(ls)//2],'p95_ms':ls[int(len(ls)*.95)],'max_ms':max(ls)}
    (OUT/'pilot_playtest.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
    u.log('QINGFU_PIE_REPORT '+str(state.get('perf'))+' '+str(err))
    u.unregister_slate_post_tick_callback(handle)
    if LEVEL.is_in_play_in_editor(): LEVEL.editor_request_end_play()
    u.EditorPythonScripting.set_keep_python_script_alive(False)
def tick(dt):
    try:
        now=time.perf_counter()
        w=EDITOR.get_game_world()
        pc=u.GameplayStatics.get_player_controller(w,0) if w else None
        pawn=u.GameplayStatics.get_player_character(w,0) if pc else None
        if not pawn:
            if now-T0>180: finish('Timed out waiting for possessed pawn in PIE')
            return
        def console(s): u.SystemLibrary.execute_console_command(w,s,pc)
        if state['started'] is None:
            state['started']=now
            state['world']=w.get_path_name()
            state['pawn']=pawn.get_class().get_path_name()
            state['actual_viewport']=list(pc.get_viewport_size()) if hasattr(pc,'get_viewport_size') else None
            state['start_pos_cm']=pt(pawn.get_actor_location())
            state['last']=now
            state['last_shot']=-1
            state['engine']=u.SystemLibrary.get_engine_version()
            if hasattr(u.SystemLibrary,'get_rendering_detail_mode'): state['engine_detail']=str(u.SystemLibrary.get_rendering_detail_mode())
            for s in ['t.MaxFPS 0','r.VSync 0','t.IdleWhenNotForeground 0','Slate.bAllowThrottling 0','r.DynamicRes.OperationMode 0','sg.ViewDistanceQuality 2','sg.AntiAliasingQuality 2','sg.ShadowQuality 2','sg.GlobalIlluminationQuality 2','sg.ReflectionQuality 2','sg.PostProcessQuality 2','sg.TextureQuality 2','sg.EffectsQuality 2','sg.FoliageQuality 2','sg.ShadingQuality 2','r.ScreenPercentage 100']:console(s)
            pc.set_control_rotation(u.Rotator(0,-8,-90))
            return
        t=now-state['started']
        delta=(now-state['last'])*1000;state['last']=now
        here=pawn.get_actor_location()
        def pointmark(k):state['points'][k]=pt(here)
        if t>=6 and 'rest' not in state['points']:pointmark('rest')
        if t<10:return
        if 10<=t<=24:state['samples_ms'].append(round(delta,4))
        if 10<=t<14:pawn.add_movement_input(u.Vector(0,-1,0),.66,True)
        elif 14<=t<17:pawn.add_movement_input(u.Vector(1,0,0),.74,True)
        elif 18<=t<21:
            pc.set_control_rotation(u.Rotator(0,-8,-90+(t-18)*25))
            pawn.add_movement_input(u.Vector(0,-1,0),1,True)
        if t>=14 and 'walk_end' not in state['points']:pointmark('walk_end')
        if t>=17 and 'before_jump' not in state['points']:
            pointmark('before_jump');pawn.jump()
        if t>=17 and t<18.4:state['jump_apex_z_cm']=max(state.get('jump_apex_z_cm',-1e9),here.z)
        if t>=17.35 and 'release' not in state['points']:
            pawn.stop_jumping(); pointmark('release')
        if t>=20 and 'landed' not in state['points']:pointmark('landed')
        if t>=10.5 and state['last_shot']<0:
            console('Shot');state['screens'].append('walk');state['last_shot']=0
        if t>=23 and state['last_shot']==0:
            console('Shot');state['screens'].append('turn');state['last_shot']=1
        if t>=29: 
            pointmark('final'); state['movement_mode']=str(pawn.get_editor_property('character_movement').get_editor_property('movement_mode')); finish()
    except Exception: finish(traceback.format_exc())
u.EditorPythonScripting.set_keep_python_script_alive(True)
u.log('QINGFU_PIE_START')
settings=LEVEL.get_play_settings()
# UE5.9 runs PIE within the level viewport; report actual resolution.
settings.set_editor_property('new_window_width',1920)
settings.set_editor_property('new_window_height',1080)
settings.set_editor_property('game_gets_mouse_control',False)
handle=u.register_slate_post_tick_callback(tick)
LEVEL.editor_request_begin_play_with_settings(settings)
