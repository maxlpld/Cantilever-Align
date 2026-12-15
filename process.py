"""State machine and local dry-reference comparison."""
import cv2 as cv
import numpy as np
from vision import inspect, pose

class Process:
    def __init__(self, art, cfg):
        self.art,self.cfg=art,cfg
        self.reset()

    def reset(self):
        self.hold=self.placed=0
        self.holder=self.chip=None
        self.clear_dry()
        self.stage='1  Holder'

    def clear_dry(self):
        self.dry=None
        self.collect=[]
        self.origin=None
        self.count={k:0 for k in self.art.glue}
        self.scores={k:0.0 for k in self.art.glue}
        self.blocked=False

    def baseline(self):
        if self.placed>=self.cfg['vision']['stable_frames']:
            self.clear_dry()
            self.origin=self.centers()
            return True
        return False

    def centers(self):
        centers=pose(np.array(list(self.art.glue.values())),self.art.center,self.holder['delta'])
        return pose(centers,centers.mean(0),self.chip['delta'])

    def patches(self,frame):
        r=max(4,round(self.art.scale*self.cfg['glue']['radius_design_px']))
        side=4*r+1
        y,x=np.mgrid[-2*r:2*r+1,-2*r:2*r+1]
        self.inner=x*x+y*y<=r*r
        self.guard=x*x+y*y>=(1.45*r)**2
        return np.array([cv.GaussianBlur(cv.getRectSubPix(frame,(side,side),tuple(pt.astype('f'))),
                                        (3,3),0) for pt in self.origin],dtype='f')

    def suspend(self):
        # A tool may temporarily cover the chip. Keep a completed dry reference
        # but require re-alignment and fresh consecutive evidence after recovery.
        if self.dry is None:
            self.clear_dry()
        else:
            self.count=dict.fromkeys(self.count,0)
            self.scores=dict.fromkeys(self.scores,0.0)
            self.blocked=True

    def update(self,frame):
        v,g=self.cfg['vision'],self.cfg['glue']
        n=v['stable_frames']
        self.holder,self.chip=inspect(frame,self.art,v,self.hold>=n)
        self.hold=self.hold+1 if self.holder['ok'] else 0
        self.placed=self.placed+1 if self.chip and self.chip['ok'] else 0
        if self.placed<n:
            self.suspend()
            self.stage='1  Holder' if self.hold<n else '2  Place chip'
            return
        if self.origin is None:
            self.stage='3  Dry chip: press B'
            return
        if np.linalg.norm(self.centers()-self.origin,axis=1).max()>g['max_drift_px']:
            self.suspend()
            self.stage='3  Drift: restore pose'
            return
        now=self.patches(frame)
        if self.dry is None:
            self.collect.append(now)
            self.stage='3  Recording dry'
            if len(self.collect)>=g['baseline_frames']:
                self.dry=np.median(self.collect,axis=0)
                self.collect=[]
                self.stage='3  Apply glue'
            return
        delta=now-self.dry
        delta-=np.median(delta[:,self.guard],axis=1)[:,None,None,:]
        changed=np.abs(delta).max(axis=3)>=g['change']
        self.blocked=bool(np.any(changed[:,self.guard].mean(1)>g['guard_fraction']))
        for k,score in zip(self.count,changed[:,self.inner].mean(1)):
            self.scores[k]=float(score)
            self.count[k]=self.count[k]+1 if score>=g['fraction'] and not self.blocked else 0
        self.stage='4  Ready' if all(self.detected().values()) else ('3  Clear view' if self.blocked else '3  Apply glue')

    def detected(self):
        return {k:c>=self.cfg['glue']['stable_frames'] for k,c in self.count.items()}

    def metadata(self):
        n=self.cfg['vision']['stable_frames']
        return dict(stage=self.stage,alignment_status={'holder':self.hold>=n,'chip':self.placed>=n},
                    holder=self.holder,chip=self.chip,glue_points_detected=self.detected(),
                    glue_changed_fraction=self.scores.copy(),dry_reference=self.dry is not None,
                    guard_blocked=self.blocked)
