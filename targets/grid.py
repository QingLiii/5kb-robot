"""Synchronised, full-length six-face spectator replay, using saved qpos only."""
import json,subprocess,sys
import numpy as np
from PIL import Image,ImageDraw
from film import BG,JADE,INK,DIM,font
from report import HERE,FACES,FIRST,rows,check
from certify import make,mj

W,H=1728,1040
TW,TH=544,340
COLORS=['#518bff','#f4d147','#ff6861','#5cdb9d','#ff9c46','#f2f2ec']
def top(q):
    w,x,y,z=q[19:23]
    a,b,c=2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)
    normals=[c,-c,b,-b,a,-a]
    return int(np.argmax(normals)) if max(normals)>.94 else None

def load():
    data=rows(HERE/'results','cube')
    tracks=[]
    for face in range(6):
        subset=[r for r in data if int(r['face'])==face]
        r=subset[0]
        folder=HERE/'traces'/('cube-'+r['seed'])
        meta=json.loads((folder/'record.json').read_text())
        traj=np.load(folder/'spectator.npy',allow_pickle=False)
        assert int(r['seed'])<FIRST+6 and len(traj)==386
        tracks.append((r,meta['ticks'],traj,sum(int(t['ok']) for t in subset)))
    return tracks

def render(preview):
    tracks=load()
    m=make('cube')
    m.vis.global_.fovy=34
    m.vis.quality.shadowsize=1024
    d=mj.MjData(m)
    c=mj.MjvCamera()
    c.azimuth=-120
    c.elevation=-40
    c.distance=.57
    c.lookat[:]=[-.09,.004,.077]
    with mj.Renderer(m,TH,TW) as renderer:
        for j in range(386):
            if preview and j not in [0,85,220,385]:continue
            tick=2*j+1
            result=Image.new('RGB',(W,H),BG)
            pen=ImageDraw.Draw(result)
            def label(x,y,text,size=19,color=INK,bold=False,anchor='lm'):
                pen.text((x,y),text,fill=color,font=font(size,bold),anchor=anchor)
            label(32,45,'Six starting faces    /    One RGB policy',36,INK,True)
            label(W-32,33,'4,948 bytes     •     MuJoCo     •     1×',21,JADE,True,'rm')
            label(W-32,66,'Spectator views    /    Same time in every panel',18,DIM,False,'rm')
            for face,(r,reads,track,total) in enumerate(tracks):
                x=32+560*(face%3)
                y=95+435*(face//3)
                q=track[j]
                d.qpos[:]=q
                d.time=(tick+1)*.02
                mj.mj_forward(m,d)
                renderer.update_scene(d,c)
                result.paste(Image.fromarray(renderer.render()),(x,y+43))
                pen.rounded_rectangle((x,y+9,x+19,y+28),4,fill=COLORS[face])
                label(x+30,y+19,FACES[face].title()+' up',23,INK,True)
                label(x+TW,y+19,f"{float(r['yaw']):+.1f}° yaw    /    #{r['seed']}",19,DIM,False,'rm')
                current=top(q)
                text='Tilting' if current is None else FACES[current].title()+' up'
                label(x,y+407,text,18,COLORS[current] if current is not None else DIM,True)
                k=sum(s<=tick for s in reads)
                label(x+155,y+407,f'RGB × {k}',18,DIM)
                angle=abs(np.degrees(q[23]))
                label(x+TW,y+407,f'Layer   {angle:.1f}°',19,JADE if 85<=angle<=95 else INK,True,'rm')
            label(32,1000,'Recorded first trial per face',19,DIM)
            pen.rectangle((316,997,1450,1002),fill='#36495a')
            pen.rectangle((316,997,316+1134*(j+1)/386,1002),fill=JADE)
            label(W-32,1000,f'{(j+1)*.04:05.2f}  /  15.44 s',21,INK,True,'rm')
            yield result
if __name__=='__main__':
    check()
    if '--preview' in sys.argv:
        out=Image.new('RGB',(W,H))
        for j,f in enumerate(render(True)):
            out.paste(f.resize((W//2,H//2)),((j%2)*W//2,(j//2)*H//2))
        out.save(HERE/'six.jpg',quality=93)
    else:
        pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
            '-r','25','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','17','-pix_fmt','yuv420p',
            '-movflags','+faststart',str(HERE/'six.mp4')],stdin=subprocess.PIPE)
        try:
            for image in render(False):pipe.stdin.write(image.tobytes())
        finally:
            pipe.stdin.close()
            if pipe.wait():raise RuntimeError('ffmpeg failed')
