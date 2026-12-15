"""Draw only on copies. Both panes display the same exposure."""
import cv2 as cv
import numpy as np
WHITE=(245,244,236)
MUTED=(185,165,144)
GREEN=(108,240,74)
CYAN=(250,219,34)
PINK=(197,70,250)
BG=(32,24,18)

def paste(dst,src,center,w,h,x0,y0,scale):
    M=np.array([[scale,0,w/2-scale*center[0]],[0,scale,h/2-scale*center[1]]])
    dst[y0:y0+h,x0:x0+w]=cv.warpAffine(src,M,(w,h),borderValue=BG)

def render(frame,p,source,msg='',zoom=True):
    cfg=p.cfg
    d=cfg['display']
    a=p.art
    state=p.metadata()
    h,c=state['alignment_status'].values()
    op=d['opacity']
    view=frame.copy()
    a.paint(view,'carrier_visible' if h else 'carrier',GREEN if h else WHITE,op)
    if h:
        for key in ('chip','beam'):
            a.paint(view,key,GREEN if c else CYAN,op)
    if c:
        for k,on in p.detected().items():
            a.paint(view,k,GREEN if on else PINK,op)
    W,H=1280,800
    screen=np.full((H,W,3),BG,np.uint8)
    def text(x,y,t,color=WHITE,size=.54,weight=1):
        cv.putText(screen,t,(x,y),cv.FONT_HERSHEY_SIMPLEX,size,color,weight,cv.LINE_AA)
    if zoom:
        paste(screen,view,a.center,428,720,10,59,min(405/620,700/1550)/a.scale)
        paste(screen,view,a.chip_center,428,720,446,59,min(410/430,695/540)/a.scale)
        text(24,38,'01    Carrier',CYAN,.62,2)
        text(460,38,'02    Chip and glue',CYAN,.62,2)
    else:
        paste(screen,view,np.array(a.size)/2,866,720,8,59,min(866/a.size[0],720/a.size[1]))
        text(24,38,'Camera frame',CYAN,.62,2)
    text(895,36,source+'   '+str(a.size[0])+' x '+str(a.size[1]),MUTED)
    text(895,81,p.stage,GREEN if p.stage.startswith('4') else WHITE,.73,2)
    for title,row,fit,ok in [('HOLDER',125,p.holder,h),('CHIP',222,p.chip,c)]:
        text(896,row,title,GREEN if ok else CYAN,.5,2)
        if fit:
            x,y,ang,s=fit['delta']
            text(1010,row,'edges %3.0f%%'%(100*fit['coverage']))
            text(896,row+28,'X %+.1f   Y %+.1f px'%(x,y))
            text(896,row+53,'Angle %+.2f deg   Scale %+.1f%%'%(ang,s))
    text(896,320,'GLUE   /   LOCAL CHANGE',CYAN,.5,2)
    for i,(k,on) in enumerate(p.detected().items()):
        text(896,350+27*i,k[5:].replace('_',' ').title())
        text(1100,350+27*i,'%3.0f%%  %s'%(p.scores[k]*100,'OK' if on else '--'),GREEN if on else MUTED)
    text(896,468,'Edges %d    Glue %d    Area %.0f%%'%(cfg['vision']['canny'],cfg['glue']['change'],100*cfg['glue']['fraction']),CYAN)
    lines=['B   Dry reference   C   Capture','R   New chip      Q   Quit','Z   View            P   Save tuning',
           'WASD   Move     +/-   Size','J / L   Rotate      [ ]   Edges',', / .   Glue        7 / 8   Area']
    if source=='LIVE':
        lines+=['U / I   Holder length']
    if source=='DEMO':
        lines+=['0 bare   1 dry   2-5 add glue']
    for i,line in enumerate(lines):
        text(896,510+i*30,line,MUTED,.53)
    if not a.in_frame:
        msg='Target outside frame'
    text(896,760,msg[:36],PINK,.53)
    return cv.resize(screen,(d['width'],d['height']),interpolation=cv.INTER_AREA)

