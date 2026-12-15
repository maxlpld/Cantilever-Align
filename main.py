#!/usr/bin/env python3
import argparse
from datetime import datetime,timezone
from pathlib import Path
import os,time
import cv2 as cv
import yaml
from vision import Drawing
from process import Process
from storage import save,atomic
from camera import open_camera, orient_image
from eo_camera import DRIVER_PAGE
from demo import Demo
from display import render

def tune(key,cfg):
    t=cfg['target']
    v=cfg['vision']
    g=cfg['glue']
    if key in ('a','d','w','s'):
        t['x']+=2*((key=='d')-(key=='a'))
        t['y']+=2*((key=='s')-(key=='w'))
    elif key in ('+','=','-'):
        t['scale']=min(4,max(.2,t['scale']*(1.005 if key!='-' else 1/1.005)))
    elif key in ('j','l'):
        t['angle']+=.25 if key=='l' else -.25
    elif key in ('u','i'):
        t['carrier_body_y_scale'] = min(1.2, max(.8, t.get('carrier_body_y_scale', 1.0)
                                               + (.002 if key == 'i' else -.002)))
    elif key in ('[',']'):
        v['canny']=max(5,min(240,v['canny']+(5 if key==']' else -5)))
    elif key in (',','.'):
        g['change']=max(2,min(250,g['change']+(2 if key=='.' else -2)))
    elif key in ('7','8'):
        g['fraction']=max(.02,min(.98,g['fraction']+(.02 if key=='8' else -.02)))
    else:
        return False
    return True

import sys
from PySide6.QtCore import Qt,QTimer,QThread,Signal,QUrl
from PySide6.QtGui import QImage,QPixmap,QIcon,QDesktopServices
from PySide6.QtWidgets import (QApplication,QWidget,QLabel,QPushButton,QHBoxLayout,
    QVBoxLayout,QMenu,QMessageBox,QDialog,QDialogButtonBox,QLineEdit,QFormLayout)
import updater

HERE=Path(__file__).resolve().parent
STYLE="""
QWidget {background:#121820;color:#edf3fa;font:14px "DejaVu Sans"}
QWidget#bar,QWidget#bar QLabel {background:#19232e}
QLabel#brand {font-size:17px;font-weight:600}
QLabel#mode {color:#54dfcf;font-weight:600;font-size:12px}
QPushButton,QMenu {border:1px solid #374655;border-radius:8px;background:#22303e;padding:8px 13px}
QPushButton:hover,QMenu::item:selected {background:#32495b}
QPushButton#capture {background:#56e0d5;color:#09222b;font-weight:bold;border:0px}
QPushButton#capture:hover {background:#93f4eb}
QPushButton:disabled {color:#8996a2}
QMenu::item {padding:8px 18px;border-radius:5px}
QMenu::separator {height:1px;background:#394c59;margin:5px}
QLineEdit {padding:8px;background:#202d3b;border:1px solid #426174;border-radius:6px}
"""
class Job(QThread):
    result=Signal(str)
    status=Signal(str)
    failed=Signal(str)
    def __init__(self,tag,parent):
        super().__init__(parent)
        self.tag=tag
    def run(self):
        try:
            if self.tag:
                updater.install(self.tag,self.status.emit)
                self.result.emit('installed')
            else:
                self.result.emit(updater.latest() or '')
        except Exception as e:
            self.failed.emit(str(e))

def read_configuration(path, mode, ignore_tuning=False):
    config = yaml.safe_load((HERE / 'config.yaml').read_text())
    def merge(destination, additions):
        for key, value in additions.items():
            if isinstance(value, dict) and isinstance(destination.get(key), dict):
                merge(destination[key], value)
            else:
                destination[key] = value

    if path.resolve() != (HERE / 'config.yaml').resolve():
        merge(config, yaml.safe_load(path.read_text()))
    tuning = path.with_suffix('.' + mode.lower() + '.yaml')
    if tuning.exists() and not ignore_tuning:
        merge(config, yaml.safe_load(tuning.read_text()))
    return config

class Window(QWidget):
    def __init__(self,opt):
        super().__init__()
        self.opt=opt
        self.mode='DEMO' if opt.demo else 'VIDEO' if opt.video else 'LIVE'
        self.config=opt.config.resolve()
        self.tuning=self.config.with_suffix('.'+self.mode.lower()+'.yaml')
        self.cfg=read_configuration(self.config, self.mode, opt.defaults)
        asset=Path(self.cfg['assets']).expanduser()
        self.assets=self.config.parent/asset if (self.config.parent/asset).is_dir() else HERE/asset
        self.root=self.config.parent/Path(self.cfg['inventory']).expanduser()
        if self.mode!='LIVE':
            self.root=self.config.parent/('inventory-'+self.mode.lower())
        self.proc=self.cam=self.demo=self.frame=self.job=None
        self.zoom=self.armed=True
        self.paused=False
        self.msg=''
        self.until=0
        self.setWindowTitle('Cantilever Align')
        self.setWindowIcon(QIcon(str(HERE/'icon.svg')))
        self.setMinimumSize(840,540)
        self.resize(self.cfg['display']['width'],self.cfg['display']['height']+66)
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        bar=QWidget(objectName='bar')
        row=QHBoxLayout(bar)
        row.setContentsMargins(18,12,18,12)
        row.setSpacing(10)
        logo=QLabel()
        logo.setPixmap(self.windowIcon().pixmap(35,35))
        row.addWidget(logo)
        row.addWidget(QLabel('Cantilever Align',objectName='brand'))
        row.addWidget(QLabel('   '+self.mode,objectName='mode'))
        row.addStretch()
        self.buttons={}
        for label,key in [('New chip','r'),('Dry reference','b'),('View','z'),('Capture','c')]:
            b=QPushButton(label)
            if key=='c':
                b.setObjectName('capture')
            b.setToolTip(label+'  ·  '+key.upper())
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(lambda checked=False,k=key:self.action(k))
            row.addWidget(b)
            self.buttons[key]=b
        self.options=QPushButton('Options')
        self.options.setFocusPolicy(Qt.NoFocus)
        self.menu=QMenu(self)
        self.menu.addAction('Save calibration',lambda:self.action('p'))
        self.menu.addAction('Open configuration',lambda:self.open_path(self.config))
        self.menu.addAction('Open inventory',lambda:self.open_path(self.root))
        self.menu.addSeparator()
        self.menu.addAction('Use EO camera', lambda: self.select_backend('ueye'))
        self.menu.addAction('Use standard USB camera', lambda: self.select_backend('v4l2'))
        self.menu.addAction('Rotate camera 90°', lambda: self.action('o'))
        self.menu.addAction('EO driver and setup', lambda: QDesktopServices.openUrl(QUrl(DRIVER_PAGE)))
        self.menu.addAction('Reconnect camera',lambda:self.restart([]))
        self.menu.addAction('Open demonstration',lambda:self.restart(['--demo']))
        self.menu.addSeparator()
        self.update_action=self.menu.addAction('Check for updates…   ·   v'+updater.VERSION,lambda:self.check(''))
        self.options.setMenu(self.menu)
        row.addWidget(self.options)
        layout.addWidget(bar)
        self.canvas=QLabel('Opening camera…',alignment=Qt.AlignCenter)
        self.canvas.setMinimumSize(1,1)
        self.canvas.setSizePolicy(self.canvas.sizePolicy().Policy.Ignored,self.canvas.sizePolicy().Policy.Ignored)
        layout.addWidget(self.canvas,1)
        self.status=QLabel()
        self.status.setContentsMargins(18,5,12,5)
        self.status.hide()
        layout.addWidget(self.status)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.setFocusPolicy(Qt.StrongFocus)
        self.connect_source()

    def select_backend(self, backend):
        path = self.config.with_suffix('.live.yaml')
        try:
            values = yaml.safe_load(path.read_text()) if path.exists() else {}
            values.setdefault('camera', {})['backend'] = backend
            atomic(path, yaml.safe_dump(values).encode())
            self.restart([])
        except OSError as error:
            QMessageBox.warning(self, 'Camera settings', str(error))

    def open_path(self,path):
        if path==self.root:
            path.mkdir(parents=True,exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def connect_source(self):
        try:
            if self.opt.demo:
                self.demo=Demo(Drawing(self.assets,(1080,1920),dict(scale=1,angle=0,x=0,y=0)))
            else:
                self.cam=open_camera(self.cfg['camera'],self.opt.video)
            self.timer.start(32 if self.demo else 1)
        except Exception as err:
            self.problem(err)

    def problem(self,err):
        self.timer.stop()
        self.canvas.setText(str(err)+'\n\nOptions  ·  Reconnect camera or open demonstration')
        self.frame=None
        for b in self.buttons.values():
            b.setEnabled(False)

    def tick(self):
        if self.paused:
            return
        try:
            if self.demo:
                frame=self.demo.read()
            else:
                ok,frame=self.cam.read()
                if not ok:
                    self.problem('End of video' if self.opt.video else 'Camera disconnected')
                    return
                if frame is None:
                    return
                if not self.opt.video:
                    cam = self.cfg['camera']
                    frame = orient_image(frame, cam.get('rotation', 0), cam.get('mirror', False))
            self.frame=frame
            self.stamp=datetime.now(timezone.utc).isoformat()
            if self.proc is None or self.proc.art.size!=frame.shape[1::-1]:
                self.proc=Process(Drawing(self.assets,frame.shape,self.cfg['target']),self.cfg)
            self.proc.update(frame)
            if self.msg=='Keep dry and still' and self.proc.dry is not None:
                self.msg=''
            self.buttons['b'].setEnabled(self.proc.metadata()['alignment_status']['chip'])
            screen=render(frame,self.proc,self.mode,self.msg if time.monotonic()<self.until else '',self.zoom)
            h,w=screen.shape[:2]
            image=QImage(screen.data,w,h,screen.strides[0],QImage.Format_BGR888)
            self.canvas.setPixmap(QPixmap.fromImage(image).scaled(self.canvas.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
            if self.armed and self.cfg['auto_capture'] and all(self.proc.detected().values()) and not QApplication.activeModalWidget():
                self.capture('automatic')
        except Exception as e:
            self.problem(e)

    def tell(self,s):
        self.msg=s
        self.until=time.monotonic()+5

    def capture(self,trigger):
        self.paused=True
        self.armed=False
        try:
            dialog=QDialog(self)
            dialog.setWindowTitle('Save capture')
            form=QFormLayout(dialog)
            name,operator=QLineEdit(),QLineEdit()
            form.addRow('Cantilever name',name)
            form.addRow('Operator',operator)
            buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel)
            buttons.accepted.connect(dialog.accept)
            buttons.rejected.connect(dialog.reject)
            form.addRow(buttons)
            valid=lambda:buttons.button(QDialogButtonBox.Save).setEnabled(bool(name.text().strip() and operator.text().strip()))
            name.textChanged.connect(valid)
            operator.textChanged.connect(valid)
            valid()
            if not dialog.exec():
                self.tell('Cancelled. C retry / R new')
                return
            meta=dict(self.proc.metadata(),timestamp=self.stamp,source=self.mode,trigger=trigger,
                      target=self.cfg['target'],vision=self.cfg['vision'],glue=self.cfg['glue'],
                      camera=getattr(self.cam, 'description', None),
                      camera_rotation=self.cfg['camera'].get('rotation', 0) if self.mode == 'LIVE' else 0)
            try:
                save(self.root,self.frame,meta,name.text(),operator.text())
                self.tell('Saved. R for next chip')
            except (OSError,cv.error):
                path=save(self.config.parent/'recovery'/self.mode,self.frame,meta,name.text(),operator.text())
                QMessageBox.warning(self,'Inventory unavailable','Saved to '+str(path))
        except Exception as err:
            QMessageBox.critical(self,'Capture failed',str(err))
        finally:
            self.paused=False

    def keyPressEvent(self,event):
        if event.key()==Qt.Key_Escape:
            self.close()
        elif event.text():
            self.action(event.text().lower())

    def action(self,key):
        if key=='q':
            self.close()
        elif key=='z':
            self.zoom=not self.zoom
        elif key=='o' and self.mode == 'LIVE':
            cam = self.cfg['camera']
            cam['rotation'] = (cam.get('rotation', 0) + 90) % 360
            self.frame = self.proc = None
            self.tell('Camera rotated. Recheck alignment.')
        elif key=='p':
            cfg=self.cfg
            changes={'camera': {key: cfg['camera'][key] for key in ('backend','rotation','mirror') if key in cfg['camera']}, 'target':cfg['target'],'vision':{'canny':cfg['vision']['canny']},
                     'glue':{k:cfg['glue'][k] for k in ('fraction','change')}}
            try:
                atomic(self.tuning,yaml.safe_dump(changes).encode())
                self.tell('Saved '+self.tuning.name)
            except OSError as e:
                QMessageBox.warning(self,'Calibration',str(e))
        elif self.demo and key in tuple('012345'):
            self.demo.level=int(key)
        elif self.proc and self.frame is not None:
            if key=='c':
                self.capture('manual')
            elif key=='r':
                self.proc.reset()
                self.armed=True
                if self.demo:
                    self.demo.level=0
                self.tell('Reset')
            elif key=='b':
                self.tell('Keep dry and still' if self.proc.baseline() else 'Align dry chip first')
            elif tune(key,self.cfg):
                if key in ('7','8',',','.'):
                    self.proc.count=dict.fromkeys(self.proc.count,0)
                else:
                    self.proc=None

    def notice(self,s):
        self.status.setText(s)
        self.status.show()

    def check(self,tag):
        self.update_action.setEnabled(False)
        self.notice('Checking GitHub releases…' if not tag else 'Preparing update…')
        self.job=Job(tag,self)
        self.job.status.connect(self.notice)
        self.job.result.connect(self.checked)
        self.job.failed.connect(self.failure)
        self.job.start()

    def failure(self,error):
        self.update_action.setEnabled(True)
        self.status.hide()
        QMessageBox.warning(self,'Update failed',error)

    def checked(self,tag):
        self.update_action.setEnabled(True)
        self.status.hide()
        if tag=='installed':
            if QMessageBox.question(self,'Update installed','Restart now? Unsaved calibration will be lost.')==QMessageBox.Yes:
                self.restart(['--demo'] if self.demo else ['--video',self.opt.video] if self.opt.video else [],True)
            else:
                self.notice('Update installed. Reopen the app to use it.')
        elif not tag:
            self.notice('No stable GitHub release published yet.')
        elif updater.version(tag)<=updater.version(updater.VERSION):
            self.notice('You are up to date  ·  v'+updater.VERSION)
        elif QMessageBox.question(self,'Update available',f'Install v{tag}? Your settings and inventory will be kept.')==QMessageBox.Yes:
            self.check(tag)

    def restart(self,args,updated=False):
        if self.job and self.job.isRunning():
            self.notice('Please wait for the update task.')
            return
        if self.cam is not None:
            self.cam.release()
        if updated:
            os.execv(str(updater.LAUNCH),[str(updater.LAUNCH),*args])
        os.execv(sys.executable,[sys.executable,str(HERE/'main.py'),'--config',str(self.config),*args])

    def closeEvent(self,event):
        if self.job and self.job.isRunning():
            self.notice('Please wait for the update task.')
            event.ignore()
            return
        self.timer.stop()
        if self.cam is not None:
            self.cam.release()
        event.accept()

def main():
    parser=argparse.ArgumentParser()
    source=parser.add_mutually_exclusive_group()
    source.add_argument('--demo',action='store_true')
    source.add_argument('--video')
    parser.add_argument('--config',type=Path,default=HERE/'config.yaml')
    parser.add_argument('--defaults',action='store_true')
    parser.add_argument('--camera-check', action='store_true', help='check live camera from the terminal')
    opt = parser.parse_args()
    if opt.camera_check:
        return camera_check(opt.config)
    cv.setNumThreads(4)
    app=QApplication(['cantilever-align'])
    app.setDesktopFileName('cantilever-align')
    app.setStyle('Fusion')
    app.setStyleSheet(STYLE)
    window=Window(opt)
    window.show()
    sys.exit(app.exec())

def camera_check(config_file):
    from eo_camera import load_api, cameras
    cfg = read_configuration(config_file, 'LIVE')['camera']
    try:
        print('Detected EO cameras:', cameras(load_api()))
    except RuntimeError as err:
        print(err)
    try:
        camera = open_camera(cfg)
        try:
            deadline = time.monotonic() + 6
            while time.monotonic() < deadline:
                ok, frame = camera.read()
                if not ok:
                    break
                if frame is not None:
                    print(getattr(camera, 'description', {'backend': 'V4L2'}))
                    print('Received frame', frame.shape, frame.dtype)
                    return 0
            raise RuntimeError('No image received')
        finally:
            camera.release()
    except (RuntimeError, OSError, ValueError, cv.error) as err:
        print(err, file=sys.stderr)
        return 1

if __name__=='__main__':
    sys.exit(main())
