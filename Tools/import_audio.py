"""Run via UE Editor Python, not system Python. Default input: <Project>/AudioSource, or set QF_AUDIO_SOURCE."""
import unreal as u, os, pathlib, json
src=pathlib.Path(os.environ.get("QF_AUDIO_SOURCE",str(pathlib.Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))/"AudioSource")))
bank=json.loads((src/"bank.json").read_text()); folder="/Game/Qingfu/Audio"
if not u.EditorAssetLibrary.does_directory_exist(folder):u.EditorAssetLibrary.make_directory(folder)
assets=u.AssetToolsHelpers.get_asset_tools()
tasks=[]
for row in bank:
    f=src/"Waves"/(row["name"]+".wav"); assert f.is_file(), f
    task=u.AssetImportTask()
    for k,v in {"filename":str(f),"destination_path":folder,"destination_name":row["name"],"replace_existing":True,"automated":True,"save":True}.items():task.set_editor_property(k,v)
    tasks.append(task)
assets.import_asset_tasks(tasks)
for row in bank:
    path=folder+"/"+row["name"];a=u.EditorAssetLibrary.load_asset(path)
    if not isinstance(a,u.SoundWave):raise RuntimeError("Missing SoundWave "+path)
    a.set_editor_property("looping",row["class"]=="ambient")
    u.EditorAssetLibrary.save_loaded_asset(a,only_if_is_dirty=False)
u.log("Qingfu audio: imported and saved %d SoundWave assets under %s."%(len(bank),folder))
