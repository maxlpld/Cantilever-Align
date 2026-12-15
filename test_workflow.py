"""Offline integration tests. No camera, display or production inventory needed."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import cv2 as cv
import numpy as np
import yaml
from demo import Demo
from vision import Drawing,inspect
from process import Process
from display import render
from storage import save
from camera import open_camera
import main

HERE=Path(__file__).resolve().parent
cv.setNumThreads(4)

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg=yaml.safe_load((HERE/'config.yaml').read_text())
        cls.art=Drawing(HERE/cls.cfg['assets'],(1080,1920),cls.cfg['target'])

    def setUp(self):
        self.d=Demo(self.art)
        self.p=Process(self.art,self.cfg)

    def run_frames(self,frame,n):
        for _ in range(n):
            self.p.update(frame)

    def test_misalignment(self):
        self.d.level=1
        for params in [dict(holder_shift=(9,0)),dict(angle=2.5),dict(scale=1.04)]:
            holder,_=inspect(self.d.read(**params),self.art,self.cfg['vision'],True)
            self.assertFalse(holder['ok'])
        _,chip=inspect(self.d.read(chip_shift=(0,7)),self.art,self.cfg['vision'],True)
        self.assertFalse(chip['ok'])
        self.run_frames(np.zeros((1080,1920,3),np.uint8),8)
        self.assertFalse(self.p.hold)

    def test_sequence(self):
        p=self.p
        n=self.cfg['vision']['stable_frames']
        g=self.cfg['glue']
        self.run_frames(self.d.read(),n*2)
        self.assertFalse(p.baseline())
        self.assertEqual(p.placed,0)
        self.d.level=1
        dry=self.d.read()
        self.run_frames(dry,n)
        self.assertTrue(p.baseline())
        self.run_frames(dry,g['baseline_frames'])
        self.run_frames(cv.add(dry,(13,13,13,0)),g['stable_frames'])
        self.assertFalse(any(p.detected().values()))
        for i in range(1,5):
            self.d.level=i+1
            frame=self.d.read()
            self.run_frames(frame,g['stable_frames']-1)
            self.assertEqual(sum(p.detected().values()),i-1)
            p.update(frame)
            self.assertEqual(sum(p.detected().values()),i)
        original=frame.copy()
        screen=render(frame,p,'DEMO')
        self.assertTrue(np.array_equal(frame,original))
        self.assertEqual(screen.shape,(800,1280,3))
        self.run_frames(np.zeros_like(frame),1)
        self.assertFalse(any(p.detected().values()))
        self.assertIsNotNone(p.dry)
        p.reset()
        self.assertIsNone(p.dry)

    def test_manual_and_video(self):
        with tempfile.TemporaryDirectory() as tmp:
            video=str(Path(tmp)/'clip.avi')
            out=cv.VideoWriter(video,cv.VideoWriter_fourcc(*'MJPG'),10,(1920,1080))
            out.write(self.d.read())
            out.release()
            cam=open_camera({},video)
            ok,frame=cam.read()
            cam.release()
            self.assertTrue(ok)
            self.p.update(frame)
            record=save(tmp,frame,self.p.metadata(),'test','operator')
            item=json.loads(record.read_text())
            self.assertFalse(item['alignment_status']['chip'])
            self.assertTrue(np.array_equal(cv.imread(str(Path(tmp)/item['image_path'])),frame))

    def test_desktop(self):
        import argparse
        from PySide6.QtCore import QTimer
        app=main.QApplication.instance() or main.QApplication(['cantilever-align'])
        app.setStyle('Fusion')
        app.setStyleSheet(main.STYLE)
        with tempfile.TemporaryDirectory() as tmp:
            config=Path(tmp)/'config.yaml'
            config.write_text(yaml.safe_dump(dict(self.cfg,assets=str(HERE/'Assembly'))))
            win=main.Window(argparse.Namespace(config=config,demo=True,video=None,defaults=True))
            win.timer.stop()
            win.show()
            app.processEvents()
            def frames(n):
                for _ in range(n):
                    win.tick()
            frames(8)
            win.action('1')
            frames(8)
            win.buttons['b'].click()
            frames(11)
            win.action('3')
            frames(10)
            self.assertEqual(sum(win.proc.detected().values()),2)
            if '--preview' in sys.argv:
                win.grab().save('CantileverAlign-Demo.png')
            def complete():
                dlg=app.activeModalWidget()
                fields=dlg.findChildren(main.QLineEdit)
                fields[0].setText('NCL-01')
                fields[1].setText('Demo')
                dlg.accept()
            win.action('5')
            QTimer.singleShot(0,complete)
            frames(10)
            root=Path(tmp)/'inventory-demo'
            records=list((root/'records').glob('*.json'))
            self.assertEqual(len(records),1)
            data=json.loads(records[0].read_text())
            self.assertEqual(data['trigger'],'automatic')
            self.assertEqual(data['operator'],'Demo')
            self.assertEqual(data['cantilever_name'],'NCL-01')
            self.assertTrue(all(data['glue_points_detected'].values()))
            self.d.level=5
            self.assertTrue(np.array_equal(cv.imread(str(root/data['image_path'])),self.d.read()))
            win.buttons['r'].click()
            self.assertTrue(win.armed)
            win.close()

    def test_eo_image_layout(self):
        from eo_camera import decode_frame
        from camera import orient_image
        rows = np.array([[0,1,2,3,4,5,99,99],[6,7,8,9,10,11,99,99]], dtype=np.uint8)
        color = decode_frame(rows.ravel(), 2, 2, 24, 8)
        self.assertEqual(color.tolist(), [[[0,1,2],[3,4,5]],[[6,7,8],[9,10,11]]])
        self.assertTrue(np.array_equal(orient_image(color, 90), np.rot90(color, 3)))
        self.assertEqual(decode_frame(rows.ravel(), 2, 2, 8, 8)[1,0].tolist(), [6,6,6])

    def test_updates(self):
        import io,updater
        releases=[dict(tag_name='v1.10.0',draft=False,prerelease=False),
                  dict(tag_name='v1.9.0',draft=False,prerelease=False),
                  dict(tag_name='v2.0.0',draft=False,prerelease=True)]
        with patch.object(updater,'urlopen',return_value=io.BytesIO(json.dumps(releases).encode())):
            self.assertEqual(updater.latest(),'1.10.0')
        with self.assertRaises(ValueError):
            updater.install('0.1.0',print)

if __name__=='__main__':
    import os
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    unittest.main(argv=[v for v in sys.argv if v!='--preview'],verbosity=2)
