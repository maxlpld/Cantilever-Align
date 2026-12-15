"""Synthetic camera. Never feeds the detector a stage or a result."""
import cv2 as cv
import numpy as np

class Demo:
    def __init__(self,art):
        self.art=art
        self.rng=np.random.default_rng(23)
        self.base=np.full((art.size[1],art.size[0],3),45,np.uint8)
        y,x,a=art.masks['carrier']
        outline=np.zeros(self.base.shape[:2],np.uint8)
        outline[y,x]=(a[:,0]>.22)*255
        cv.floodFill(outline,None,tuple(art.points([576,500]).astype(int)),255)
        outline=cv.erode(outline,cv.getStructuringElement(cv.MORPH_ELLIPSE,(5,5)))
        self.base[outline>0]=(94,166,218)
        self.base=cv.GaussianBlur(self.base,(3,3),0)
        self.level=0

    def read(self,chip_shift=(0,0),holder_shift=(0,0),angle=0,scale=1):
        frame=self.base.copy()
        if self.level:
            points=np.rint(self.art.corners+chip_shift).astype(np.int32)
            cv.fillConvexPoly(frame,points,(105,94,78),cv.LINE_AA)
            cv.line(frame,tuple(points[4:6].mean(0).astype(int)),tuple(self.art.points(self.art.geo['beam_end_px']).astype(int)),(190,190,190),2)
        for pt in list(self.art.glue.values())[:self.level-1 if self.level else 0]:
            cv.circle(frame,tuple(np.rint(pt).astype(int)),round(12*self.art.scale),(215,245,246),-1,cv.LINE_AA)
        M=cv.getRotationMatrix2D(tuple(self.art.center),-angle,scale)
        M[:,2]+=holder_shift
        return cv.warpAffine(frame,M,self.art.size,borderMode=cv.BORDER_REPLICATE)
