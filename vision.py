"""Local edge registration. All pose errors are relative to the fixed target."""
import json
from pathlib import Path
import cv2 as cv
import numpy as np

def rot(deg, scale=1):
    a = np.deg2rad(deg)
    return scale*np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])

def pose(points, center, delta):
    x,y,a,p = delta
    return (points-center) @ rot(a,1+p/100).T + center + [x,y]

class Drawing:
    def __init__(self, folder, shape, target):
        folder = Path(folder)
        self.geo = g = json.loads((folder/'geometry.json').read_text())
        w,h = g['frame_wh']
        H,W = shape[:2]
        self.size = W,H
        self.scale = min(W/w,H/h)*target['scale']
        A = rot(target['angle'], self.scale)
        self.center = np.array([W/2+target['x'],H/2+target['y']])
        self.M = np.column_stack((A,self.center-A@[w/2,h/2]))
        self.points = lambda p: np.asarray(p)@A.T+self.M[:,2]
        self.glue = {k:self.points(v) for k,v in g['glue_centres_px'].items()}
        self.corners = self.points(g['chip_corners_px'])
        self.chip_center = self.corners.mean(0)
        self.masks,self.samples = {},{}
        body_scale = target.get('carrier_body_y_scale', 1.0)
        bend_y = float(g['holder_tip_inner_edges_px'][0][1])
        if not .8 <= body_scale <= 1.2:
            raise ValueError('target.carrier_body_y_scale must be between 0.8 and 1.2')
        if body_scale != 1.0:
            x_map, y_map = np.meshgrid(np.arange(w, dtype='f'), np.arange(h, dtype='f'))
            y_map = y_map + np.maximum(0, y_map-bend_y)*(1/body_scale-1)
        for key in ['carrier','carrier_visible','chip','beam',*self.glue]:
            img = cv.imread(str(folder/(key+'.png')),cv.IMREAD_UNCHANGED)
            if img is None or img.shape != (h,w,4):
                raise ValueError(f'Expected {w} x {h} RGBA asset: {key}.png')
            alpha = img[:,:,3]
            yy,xx = np.nonzero(alpha>145)
            sample_y = yy
            if key in ('carrier', 'carrier_visible') and body_scale != 1.0:
                sample_y = yy + np.maximum(0, yy-bend_y)*(body_scale-1)
                alpha = cv.remap(alpha, x_map, y_map, cv.INTER_LINEAR)
            pts = self.points(np.column_stack((xx,sample_y)))
            if key=='carrier_visible':
                # Exclude the support which is covered or disturbed during gluing.
                pts = pts[(abs(xx-w/2)>144)|(yy>740)]
                self.in_frame = bool(np.all((pts>=3)&(pts<[W-3,H-3])))
            self.samples[key] = pts[np.linspace(0,len(pts)-1,650).astype(int)]
            mask = cv.warpAffine(alpha,self.M,(W,H))
            if self.scale<0.72:
                mask=cv.dilate(mask,np.ones((3,3),np.uint8))
            y,x=np.nonzero(mask)
            self.masks[key]=(y,x,mask[y,x,None].astype('f')/255)

    def paint(self, image, key, color, opacity):
        y,x,a=self.masks[key]
        a=a*opacity
        image[y,x]=image[y,x]*(1-a)+a*np.asarray(color)

def distance(frame, cfg):
    gray=cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
    t=cfg['canny']
    edges=cv.Canny(cv.GaussianBlur(gray,(5,5),1),t,2*t)
    return cv.distanceTransform(255-edges,cv.DIST_L2,3),np.count_nonzero(edges)/edges.size

def sample(dist,x,y):
    return cv.remap(dist,x.astype('f'),y.astype('f'),cv.INTER_LINEAR,
                    borderMode=cv.BORDER_CONSTANT,borderValue=100)

# Search the local neighbourhood rather than moving the overlay to follow errors.
GRID=np.indices((3,3,3,3)).reshape(4,-1).T-1
def fit(dist,points,center,cfg,radius,chip=False):
    u,v=(points-center).T
    best=np.zeros(4)
    for step in ([4,2,1,.5] if chip else [8,4,2,1,.5]):
        candidates=best+GRID*[step,step,step*(.65 if chip else .25),step*.45]
        x,y,a,p=candidates.T[:,:,None]
        c=np.cos(np.deg2rad(a))*(1+p/100)
        s=np.sin(np.deg2rad(a))*(1+p/100)
        d=sample(dist,center[0]+x+c*u-s*v,center[1]+y+s*u+c*v)
        cost=np.minimum(d,max(3*radius,step*2)).mean(1)
        idx=np.argmin(cost+0.0001*np.linalg.norm(candidates,axis=1))
        best=candidates[idx]
    coverage=float((d[idx]<=radius).mean())
    x,y,a,p=map(float,best)
    ok=coverage>=cfg['coverage'] and np.hypot(x,y)<=cfg['position_px'] and abs(a)<=cfg['angle_deg'] and abs(p)<=cfg['scale_pct']
    return dict(delta=[x,y,a,p],coverage=coverage,ok=bool(ok))

def inspect(frame,art,cfg,check_chip):
    dist,density=distance(frame,cfg)
    r=cfg['edge_radius_px']
    holder=fit(dist,art.samples['carrier_visible'],art.center,cfg['holder'],r)
    holder['ok'] = bool(holder['ok'] and art.in_frame and density<cfg['max_edge_fraction'])
    chip=None
    if check_chip and holder['ok']:
        # Register chip relative to the observed holder, including its residual rotation.
        corners=pose(art.corners,art.center,holder['delta'])
        points=pose(art.samples['chip'],art.center,holder['delta'])
        chip=fit(dist,points,corners.mean(0),cfg['chip'],r,True)
        actual=pose(corners,corners.mean(0),chip['delta'])
        # Both front cuts and the protruding end must be present.
        segments=np.array([np.linspace(actual[i],actual[i+1],24)[3:-3] for i in (3,4,5)])
        coverage=(sample(dist,segments[:,:,0],segments[:,:,1])<=r).mean(1)
        chip['front']=coverage.tolist()
        chip['ok'] &= bool(min(coverage)>=cfg['chamfer_coverage'])
    return holder,chip
