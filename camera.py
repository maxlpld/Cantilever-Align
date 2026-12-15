import cv2 as cv

def open_camera(cfg,video=None):
    if video:
        cam=cv.VideoCapture(video)
    else:
        cam=cv.VideoCapture(cfg['device'],cv.CAP_V4L2)
    if not cam.isOpened():
        raise RuntimeError('Cannot open source. Check device path, permissions and other camera users.')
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
