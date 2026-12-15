"""Edmund Optics EO cameras via the legacy IDS uEye Software Suite."""
import ctypes
import time
from pathlib import Path

import cv2 as cv

DRIVER_PAGE = 'https://www.ids-imaging.com/go/edmund/'

def load_api():
    try:
        from pyueye import ueye
    except (ImportError, OSError) as error:
        raise RuntimeError(
            'EO needs the IDS uEye native Linux driver. Open Options → EO driver and setup. '
            f'{DRIVER_PAGE}\n{error}'
        ) from error
    return ueye

def check(api, status, operation):
    if status != api.IS_SUCCESS:
        raise RuntimeError(f'IDS uEye {operation} returned {status}. Check the camera in uEye Cockpit.')

def cameras(api):
    count = api.INT()
    check(api, api.is_GetNumberOfCameras(count), 'camera count')
    if not count.value:
        return []
    entries = api.UEYE_CAMERA_LIST(api.UEYE_CAMERA_INFO * count.value)
    entries.dwCount = count.value
    check(api, api.is_GetCameraList(entries), 'camera list')
    return [dict(id=row.dwCameraID.value, model=row.Model.decode(errors='replace'),
                 serial=row.SerNo.decode(errors='replace'), busy=bool(row.dwInUse.value))
            for row in entries.uci[:entries.dwCount.value]]

def decode_frame(data, width, height, bits, pitch):
    """Copy before unlocking, and ignore the SDK's row padding."""
    channels = bits // 8
    pixels = data.reshape(height, pitch)[:, :width * channels].copy()
    if channels == 1:
        return cv.cvtColor(pixels, cv.COLOR_GRAY2BGR)
    return pixels.reshape(height, width, channels)

class EOCamera:
    backend = 'ueye'

    def __init__(self, config, api=None):
        self.api = u = api or load_api()
        devices = cameras(u)
        wanted = str(config.get('serial') or '')
        selected = next((d for d in devices if d['serial'] == wanted), None) if wanted else (
            devices[0] if len(devices) == 1 else None)
        if selected is None:
            if devices:
                raise RuntimeError(f'Set camera.eo.serial to select your EO camera. Detected: {devices}')
            raise RuntimeError('No IDS uEye/EO camera detected. Check USB, the vendor driver and permissions.')
        if selected['busy']:
            raise RuntimeError(f'EO camera {selected["serial"]} is in use. Close uEye Cockpit or the other app.')
        self.description = selected
        self.handle = u.HIDS(selected['id'])
        self.memories = []
        self.queued = self.streaming = self.initialized = False
        self.latest_frame = time.monotonic()
        self.timeout = float(config.get('timeout_s', 4))
        try:
            check(u, u.is_InitCamera(self.handle, None), 'initialize')
            self.initialized = True
            self.configure(config)
            for _ in range(3):
                pointer, identity = u.c_mem_p(), u.INT()
                check(u, u.is_AllocImageMem(self.handle, self.width, self.height, self.bits,
                                           pointer, identity), 'allocate image buffer')
                self.memories.append((pointer, identity))
                check(u, u.is_AddToSequence(self.handle, pointer, identity), 'add image buffer')
            dims = [u.INT() for _ in range(4)]
            check(u, u.is_InquireImageMem(self.handle, *self.memories[0], *dims), 'read buffer pitch')
            self.width, self.height, self.bits, self.pitch = (d.value for d in dims)
            check(u, u.is_InitImageQueue(self.handle, 0), 'initialize image queue')
            self.queued = True
            check(u, u.is_CaptureVideo(self.handle, u.IS_DONT_WAIT), 'start streaming')
            self.streaming = True
            self.latest_frame = time.monotonic()
            self.description = dict(self.description, width=self.width, height=self.height, bits=self.bits)
        except Exception:
            self.release()
            raise

    def configure(self, config):
        u, handle = self.api, self.handle
        path = config.get('parameters')
        if path:
            check(u, u.is_ParameterSet(handle, u.IS_PARAMETERSET_CMD_LOAD_FILE,
                                       ctypes.c_wchar_p(str(Path(path).expanduser())), 0),
                  'load uEye parameter file')
        check(u, u.is_SetExternalTrigger(handle, u.IS_SET_TRIGGER_OFF), 'enable free-running capture')
        if config.get('fps') is not None:
            actual = u.DOUBLE()
            check(u, u.is_SetFrameRate(handle, u.DOUBLE(config['fps']), actual), 'set frame rate')
        if config.get('exposure_ms') is not None:
            disabled, ignored = u.DOUBLE(0), u.DOUBLE(0)
            u.is_SetAutoParameter(handle, u.IS_SET_ENABLE_AUTO_SHUTTER, disabled, ignored)
            exposure = u.DOUBLE(config['exposure_ms'])
            check(u, u.is_Exposure(handle, u.IS_EXPOSURE_CMD_SET_EXPOSURE,
                                   exposure, ctypes.sizeof(exposure)), 'set exposure in ms')
        mode = config.get('color', 'auto')
        if mode not in ('auto', 'bgr', 'mono'):
            raise ValueError('camera.eo.color must be auto, bgr or mono')
        if mode == 'auto':
            sensor = u.SENSORINFO()
            check(u, u.is_GetSensorInfo(handle, sensor), 'read sensor type')
            mode = 'mono' if sensor.nColorMode.value == bytes([u.IS_COLORMODE_MONOCHROME]) else 'bgr'
        self.bits = 8 if mode == 'mono' else 24
        color = u.IS_CM_MONO8 if self.bits == 8 else u.IS_CM_BGR8_PACKED
        check(u, u.is_SetColorMode(handle, color), 'set pixel format')
        rect = u.IS_RECT()
        check(u, u.is_AOI(handle, u.IS_AOI_IMAGE_GET_AOI, rect, ctypes.sizeof(rect)), 'read active image size')
        self.width, self.height = rect.s32Width.value, rect.s32Height.value

    def read(self):
        u, handle = self.api, self.handle
        pointer, identity = u.c_mem_p(), u.INT()
        code = u.is_WaitForNextImage(handle, 40, pointer, identity)
        if code != u.IS_SUCCESS:
            if code in (u.IS_TIMED_OUT, u.IS_CAPTURE_STATUS) and time.monotonic() - self.latest_frame < self.timeout:
                return True, None
            check(u, code, 'capture frame')
        try:
            data = u.get_data(pointer, self.width, self.height, self.bits, self.pitch, copy=False)
            frame = decode_frame(data, self.width, self.height, self.bits, self.pitch)
        finally:
            check(u, u.is_UnlockSeqBuf(handle, identity, pointer), 'unlock image buffer')
        self.latest_frame = time.monotonic()
        return True, frame

    def release(self):
        if not self.initialized:
            return
        u, handle = self.api, self.handle
        try:
            if self.streaming:
                u.is_StopLiveVideo(handle, u.IS_FORCE_VIDEO_STOP)
            if self.queued:
                u.is_ExitImageQueue(handle)
            if self.memories:
                u.is_ClearSequence(handle)
                for pointer, identity in self.memories:
                    u.is_FreeImageMem(handle, pointer, identity)
        finally:
            u.is_ExitCamera(handle)
            self.initialized = False
