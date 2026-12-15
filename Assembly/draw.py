"""Run with Python 3, Pillow and Inkscape 1.x. Coordinates in design pixels."""
from pathlib import Path
import math,json,subprocess
from PIL import Image
p=Path(__file__).resolve().parent
s=120
end=(576,688)
# Single half in local coordinates, mirrored about the optical axis.
r=120
upper=1500-math.sqrt(r*r-24**2)
lower=1500+math.sqrt(r*r-16**2)
half=f"""M96 280 H176 L262 1040 H192
 C148 1040 120 1068 120 1112 V1240
 Q120 1254 134 1260 C212 1292 248 1338 248 1420
 V1570 Q248 1768 66 1768 H16 V{lower}
 A120 120 0 0 0 24 {upper}
 V948 Q24 936 36 936 H132 Q178 936 174 890
 L136 416 A12 12 0 0 0 112 416 V640 H0"""
# The two half paths meet at the centre of the support's front edge.
seat="M480 280 C528 360 624 360 672 280 M480 640 H672"
carrier=f'<g transform="translate(576 0)"><path d="{half}"/><path transform="scale(-1 1)" d="{half}"/></g><path d="M480 280 C528 360 624 360 672 280"/>' 
def xy(x,y):
 return [round(end[0]+s*x,3),round(end[1]+s*y,3)]
def pts(points):return ' '.join('%s,%s'%tuple(xy(*q)) for q in points)
# Photo estimates. Front denotes the beam end. Equal x and y cuts give 45 degrees.
front,rear=0.40,0.20
corners=[(-.8+rear,-3.4),(.8-rear,-3.4),(.8,-3.4+rear),(.8,-front),
         (.8-front,0),(-.8+front,0),(-.8,-front),(-.8,-3.4+rear)]
refs=[xy(-.8,-front),xy(.8,-front)]
paths={'carrier':carrier,'chip':f'<polygon points="{pts(corners)}"/>','beam':f'<polyline points="{pts([(-.02,0),(-.02,.225),(.02,.225),(.02,0)])}"/>'}
targets={}
for side,x in [('left',-.8),('right',.8)]:
 for row,y in [("rear",-3.10),("front",-.54)]:
  key='glue_'+row+'_'+side
  u,v=targets[key]=xy(x,y)
  paths[key]=f'<g transform="translate({u} {v})"><circle r="15"/><path d="M-22 0H-9 M9 0H22 M0 -22V-9 M0 9V22"/></g>'
groups={k:f'<g id="{k}" stroke="{("#ffffff" if k=="carrier" else "#ff32d5" if k.startswith("glue") else "#00ffff")}">{v}</g>' for k,v in paths.items()}
# Clip only the carrier strokes. Keep the underlying camera pixels visible.
hole = pts(corners)
visible = (f'<defs><clipPath id="visible"><path clip-rule="evenodd" '
           f'd="M0 0H1152V2048H0Z M{hole}Z"/></clipPath></defs>'
           f'<g clip-path="url(#visible)">{groups["carrier"]}</g>')
placement = visible + groups["chip"] + groups["beam"]
overlay = placement + "".join(groups[k] for k in targets)
for k,content in dict(groups,carrier_visible=visible,support_edges=f'<path stroke="#ffffff" d="{seat}"/>',placement=placement,overlay=overlay).items():
 svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="1152" height="2048" viewBox="0 0 1152 2048" fill="none" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round">{content}</svg>'
 src=p/(k+'.svg');src.write_text(svg)
 dest=src.with_suffix('.png')
 subprocess.run(['inkscape',str(src),'-o',str(dest)],check=True,stderr=subprocess.DEVNULL)
 im=Image.open(dest);assert im.mode=='RGBA' and im.size==(1152,2048) and im.getchannel('A').getextrema()==(0,255)
 if k!='overlay':src.unlink()
(p/'geometry.json').write_text(json.dumps(dict(projection="orthographic",symmetry_x_px=576,collar_center_px=[576,1500],collar_radius_px=r,frame_wh=[1152,2048],estimated_chamfers_mm=dict(front=front,rear=rear),front_chamfer_starts_px=refs,support_front_edge_px=[[464,640],[688,640]],support_rear_curve_px=[[480,280],[528,360],[624,360],[672,280]],holder_tip_inner_edges_px=[[480,640],[672,640]],chip_corners_px=[xy(*q) for q in corners],beam_end_px=xy(0,.225),glue_centres_px=targets,design_px_per_mm=s,assumed_beam_width_um=40,nominal_beam_length_um=225,calibrated=False),indent=2))
