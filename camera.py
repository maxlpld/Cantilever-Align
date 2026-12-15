import cv2 as cv

from eo_camera import EOCamera

def open_camera(cfg,video=None):
    backend = cfg.get('backend', 'auto')
    if backend not in ('auto', 'v4l2', 'ueye'):
        raise ValueError('camera.backend must be auto, v4l2 or ueye')
    eo_error = None
    if not video and (backend == 'ueye' or backend == 'auto' and isinstance(cfg.get('device'), int)):
        try:
            return EOCamera(cfg.get('eo', {}))
        except RuntimeError as error:
            if backend == 'ueye':
                raise
            eo_error = error
    if video:
        cam=cv.VideoCapture(video)
    else:
        cam=cv.VideoCapture(cfg['device'],cv.CAP_V4L2)
    if not cam.isOpened():
        cam.release()
        details = f'\n\nEO check: {eo_error}' if eo_error else ''
        raise RuntimeError('Cannot open source. Check device path, permissions and other camera users.' + details)
    if not video:
        settings={'fourcc':cv.CAP_PROP_FOURCC,'width':cv.CAP_PROP_FRAME_WIDTH,
                  'height':cv.CAP_PROP_FRAME_HEIGHT,'fps':cv.CAP_PROP_FPS,
                  'auto_exposure':cv.CAP_PROP_AUTO_EXPOSURE,'exposure':cv.CAP_PROP_EXPOSURE,
                  'autofocus':cv.CAP_PROP_AUTOFOCUS,'focus':cv.CAP_PROP_FOCUS,
                  'auto_wb':cv.CAP_PROP_AUTO_WB,'wb_temperature':cv.CAP_PROP_WB_TEMPERATURE}
        for key,prop in settings.items():
            value=cfg.get(key)
            if value is None:
                continue
            if key=='fourcc':
                value=cv.VideoWriter_fourcc(*value)
            if not cam.set(prop,float(value)):
                print('Camera rejected',key,value)
        cam.set(cv.CAP_PROP_BUFFERSIZE,1)
        print('Camera readback:',{k:cam.get(v) for k,v in settings.items()})
    return cam

def orient_image(frame, degrees=0, mirror=False):
    rotations = {0: None, 90: cv.ROTATE_90_CLOCKWISE, 180: cv.ROTATE_180,
                 270: cv.ROTATE_90_COUNTERCLOCKWISE}
    if degrees not in rotations:
        raise ValueError('camera.rotation must be 0, 90, 180 or 270')
    if degrees:
        frame = cv.rotate(frame, rotations[degrees])
    return cv.flip(frame, 1) if mirror else frame
