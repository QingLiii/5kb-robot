"""Same starting poses and optical path, two physical layouts. Separate from scored rows."""
from pathlib import Path
import sys,subprocess,csv
import numpy as np
from PIL import Image,ImageDraw
from film import BG,JADE,DIM,INK,GOLD,font
from certify import eye,trial,make,run,mj
from report import HERE,check

SEED=250000
LAYOUTS={
    'marker':[((-295,207),(113,311)),((-108,303),(294,211))],
    'buds':[((-66,61),),((65,119),)]
}
W,H=1664,1104
TW,TH=792,404
def execute():
    original=trial.targets
    logs=[]
    for task,pair in LAYOUTS.items():
        m=make(task)
        cam=eye.Camera(m)
        try:
            for side,positions in enumerate(pair):
                trial.targets=lambda task,seed:positions
                track=[]
                def record(m,d,t):
                    if t%2:track.append(d.qpos.copy())
                score=run(m,cam,task,SEED,record)
                np.save(HERE/'results'/f'{task}-{side}.npy',np.stack(track))
                logs.append(dict(task=task,layout=side,seed=SEED,**score))
        finally:
            trial.targets=original
            cam.r.close()
    with (HERE/'results'/'pair.csv').open('w') as f:
        fields=list(dict.fromkeys(k for result in logs for k in result))
        w=csv.DictWriter(f,fields)
        w.writeheader()
        w.writerows(logs)
    for row in logs:print(row['task'],row['layout'],row['ok'],round(row['xy_mm'],3))

def panel(task,preview):
    m=make(task)
    m.vis.global_.fovy=34
    m.vis.quality.shadowsize=1024
    d=mj.MjData(m)
    cam=mj.MjvCamera()
    cam.azimuth=-93 if task=='marker' else 90
    cam.elevation=-42 if task=='marker' else -59
    cam.lookat[:]=[0,.117,.095] if task=='marker' else [0,.044,.048]
    cam.distance=1.12 if task=='marker' else .735
    tracks=[np.load(HERE/'results'/f'{task}-{side}.npy') for side in (0,1)]
    with mj.Renderer(m,TH,TW) as renderer:
        for t in range(185):
            if preview and t not in (0,76,184):continue
            tiles=[]
            for side,positions in enumerate(LAYOUTS[task]):
                q=tracks[side][min(t,len(tracks[side])-1)]
                for j,(x,y) in enumerate(positions):
                    d.mocap_pos[j]=[x/1000,y/1000,0]
                if task=='buds':d.mocap_pos[1]=d.mocap_pos[0]
                d.qpos[:]=q
                d.time=min(t+1,len(tracks[side]))*.04
                mj.mj_forward(m,d)
                renderer.update_scene(d,cam)
                tiles.append(Image.fromarray(renderer.render().copy()))
            yield t,tiles
def frames(preview):
    # Render each model separately. Keep the first row in memory as lossless PNGs.
    import io
    top={}
    for t,tiles in panel('marker',preview):
        top[t]=[]
        for tile in tiles:
            stream=io.BytesIO()
            tile.save(stream,'PNG',compress_level=1)
            top[t].append(stream.getvalue())
    for t,bottom in panel('buds',preview):
        result=Image.new('RGB',(W,H),BG)
        pen=ImageDraw.Draw(result)
        def label(x,y,text,size=20,color=INK,bold=False,anchor='lm'):
            pen.text((x,y),text,fill=color,font=font(size,bold),anchor=anchor)
        label(32,43,'One RGB policy, two target layouts',38,INK,True)
        label(W-32,32,'4,948 bytes    /    MuJoCo',23,JADE,True,'rm')
        label(W-32,65,'Same starting objects and sensor pose',19,DIM,False,'rm')
        for row,task in enumerate(LAYOUTS):
            for side,positions in enumerate(LAYOUTS[task]):
                x=32+side*(TW+16);y=92+row*467
                tile=Image.open(io.BytesIO(top[t][side])) if row==0 else bottom[side]
                result.paste(tile,(x,y+44))
                label(x,y+19,'AB'[side],21,[JADE,GOLD][side],True)
                label(x+38,y+19,['Two marker cups','Earbud case'][row],21,INK,True)
                coords='     '.join(f'({a}, {b})' for a,b in positions)
                label(x+TW,y+19,coords+' mm',20,DIM,False,'rm')
        label(32,1063,'Spectator view    /    XY in table coordinates',19,DIM)
        pen.rectangle((473,1060,1388,1065),fill='#3a4c59')
        pen.rectangle((473,1060,473+915*(t+1)/185,1065),fill=JADE)
        label(W-32,1063,f'{(t+1)*.04:.2f} s    /    7.40 s',21,INK,True,'rm')
        yield result

if __name__=='__main__':
    check()
    if '--preview' in sys.argv:
        execute()
        image=Image.new('RGB',(832,1656))
        for i,frame in enumerate(frames(True)):image.paste(frame.resize((832,552)),(0,i*552))
        image.save(HERE/'comparison.jpg',quality=93)
    else:
        if not (HERE/'results'/'pair.csv').exists():execute()
        pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
            '-r','25','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','17','-pix_fmt','yuv420p',
            '-movflags','+faststart',str(HERE/'comparison.mp4')],stdin=subprocess.PIPE)
        try:
            for frame in frames(False):pipe.stdin.write(frame.tobytes())
        finally:
            pipe.stdin.close()
            if pipe.wait():raise RuntimeError('ffmpeg failed')
