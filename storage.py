"""Immutable record per capture, allowing independent writers on shared folders."""
from pathlib import Path
from uuid import uuid4
import os,json
import cv2 as cv

def atomic(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    tmp=path.with_suffix('.tmp')
    try:
        with tmp.open('xb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)

def save(root,frame,metadata,name,operator):
    if not name.strip() or not operator.strip():
        raise ValueError('Both names required')
    uid=uuid4().hex
    path=Path('images')/(uid+'.png')
    record=Path(root)/'records'/(uid+'.json')
    item=dict(metadata,cantilever_name=name.strip(),operator=operator.strip(),
              image_path=path.as_posix(),resolution_wh=list(frame.shape[1::-1]),id=uid)
    data=json.dumps(item,indent=2,ensure_ascii=False,allow_nan=False).encode()
    ok,png=cv.imencode('.png',frame)
    if not ok:
        raise OSError('PNG encoding failed')
    atomic(Path(root)/path,png.tobytes())
    atomic(record,data)
    return record
