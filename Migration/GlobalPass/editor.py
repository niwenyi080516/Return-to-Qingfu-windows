"""Run from the project directory with py -3 Migration/GlobalPass/editor.py audit."""
from pathlib import Path
import subprocess,sys,ctypes,os
p=Path.cwd()
script=Path(__file__).resolve().with_name(sys.argv[1]+'.py')
buf=ctypes.create_unicode_buffer(8192)
assert ctypes.windll.kernel32.GetShortPathNameW(str(script),buf,8192)
cmd=['D:/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(p/'ReturnToQingfuUE.uproject'),'/Engine/Maps/Entry','-run=pythonscript','-script='+buf.value.replace('\\','/'),'-unattended','-NoP4','-NoSound','-NoSplash','-AbsLog='+str(p/'Saved'/(script.stem+'-pass.log'))]
cmd+=['-nullrhi'] if 'render' not in sys.argv else ['-AllowCommandletRendering','-RenderOffScreen']
with (p/'Saved'/(script.stem+'-stdout.log')).open('w') as fp:
 sys.exit(subprocess.call(cmd,stdout=fp,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW))
