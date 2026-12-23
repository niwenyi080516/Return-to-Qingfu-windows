from pathlib import Path
import zipfile,hashlib,json
p=Path(__file__).resolve().parents[1]; b=p/'Builds';src=b/'Campus-Blender-Windows'/'Windows';out=b/'ReturnToQingfu-Windows-Blender.zip';assert (src/'ReturnToQingfuUE.exe').is_file()
def include(f):
 relative=f.relative_to(src)
 return f.is_file() and 'Saved' not in relative.parts and f.suffix.lower() not in {'.pdb','.log','.tmp'} and not f.name.startswith('Manifest_')
fs=sorted(f for f in src.rglob('*') if include(f))
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
 for f in fs:z.write(f,'ReturnToQingfu-Windows/'+f.relative_to(src).as_posix())
with zipfile.ZipFile(out) as z:assert not z.testzip() and any(n.endswith('/ReturnToQingfuUE.exe') for n in z.namelist()) and any(n.endswith('.ucas') for n in z.namelist())
h=hashlib.sha256()
with out.open('rb') as f:
 for block in iter(lambda:f.read(2097152),b''):h.update(block)
j=dict(file=out.name,bytes=out.stat().st_size,files=len(fs),sha256=h.hexdigest(),excludes=['debug symbols','automatic test artifacts','local save data'])
(b/'ReturnToQingfu-Windows-Blender.sha256.txt').write_text(j['sha256']+'  '+out.name+'\n',encoding='utf8');(p/'Migration/portable_desktop.json').write_text(json.dumps(j,indent=2),encoding='utf8');print(j)
