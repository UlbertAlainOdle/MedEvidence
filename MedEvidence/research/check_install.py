"""Exercise installation in an isolated temporary profile, redirecting only the shortcut destination."""
from pathlib import Path
from zipfile import ZipFile
import sys, os, subprocess, tempfile
base=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='MedEvidence test ') as tmp:
    root=Path(tmp)
    with ZipFile(base/'release'/'MedEvidence-1.0.0-win64.zip') as z:
        z.extractall(root)
    path=root/'Install.cmd'
    script=path.read_text('ascii')
    desktop="[Environment]::GetFolderPath('Desktop')"
    assert script.count(desktop)==1
    path.write_text(script.replace(desktop,'$env:LOCALAPPDATA'),encoding='ascii')
    profile=root/'test profile'
    profile.mkdir()
    previous=profile/'MedEvidence-0.20.0'
    previous.mkdir()
    marker=previous/'preserve.txt'
    marker.write_text('previous')
    env={**os.environ,'LOCALAPPDATA':str(profile)}
    def launch():
        return subprocess.run(['cmd.exe','/d','/c','Install.cmd'],cwd=root,env=env,
                              input=b'X',stdout=subprocess.PIPE,timeout=60)
    result=launch()
    assert result.returncode==0,result.stdout
    installed=profile/'MedEvidence-1.0.0'/'MedEvidence.exe'
    assert installed.is_file() and (profile/'MedEvidence 1.0.0.lnk').is_file()
    modified=installed.stat().st_mtime_ns
    result=launch()
    assert result.returncode==1 and b'preserved' in result.stdout and installed.stat().st_mtime_ns==modified
    assert marker.read_text()=='previous'
    subprocess.run([sys.executable,'-B',str(base/'research/check_release.py'),str(installed)],check=True)
    print('Temporary install, shortcut and repeat-install protection passed.')
