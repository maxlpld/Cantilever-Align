"""Only install stable, versioned GitHub releases from the fixed project."""
import json,os,re,subprocess,tempfile,sys
from pathlib import Path
from urllib.request import urlopen,Request

REPO='maxlpld/Cantilever-Align'
VERSION=Path(__file__).with_name('VERSION').read_text().strip()
LAUNCH=Path.home()/'.local/bin/cantilever-align'

def version(s):
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',s):
        raise ValueError('Invalid release version')
    return tuple(map(int,s.split('.')))

def latest():
    req=Request('https://api.github.com/repos/'+REPO+'/releases',
                headers={'User-Agent':'Cantilever-Align/'+VERSION})
    with urlopen(req,timeout=12) as response:
        releases=json.load(response)
    stable=[r['tag_name'][1:] for r in releases if not r['draft'] and not r['prerelease']
            and re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+',r['tag_name'])]
    return max(stable,key=version,default=None)

def install(tag,log):
    if version(tag)<=version(VERSION):
        raise ValueError('Refusing downgrade')
    with tempfile.TemporaryDirectory() as folder:
        log('Downloading v'+tag)
        url='https://codeload.github.com/'+REPO+'/tar.gz/refs/tags/v'+tag
        with urlopen(url,timeout=45) as response:
            archive=response.read(32*1024*1024+1)
        if len(archive)>32*1024*1024:
            raise ValueError('Archive too large')
        subprocess.run(['tar','xz','--strip-components=1','-C',folder],input=archive,check=True)
        if (Path(folder)/'VERSION').read_text().strip()!=tag:
            raise ValueError('Release tag and application version differ')
        env=os.environ.copy()
        env.pop('PYTHONHOME',None)
        env.pop('VIRTUAL_ENV',None)
        env["PATH"]=str(Path(sys._base_executable).parent)+os.pathsep+env["PATH"]
        log('Installing dependencies and running tests')
        result=subprocess.run(['bash','setup.sh'],cwd=folder,env=env,
                              stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        if result.returncode:
            raise RuntimeError(result.stdout[-900:])
