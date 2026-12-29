"""Render recorded state from a spectator camera. Never feeds the controller."""
from functools import lru_cache
from pathlib import Path
import json,math,subprocess,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from certify import make,mj,trial
from report import HERE,TASKS,FACES,FIRST,rows,check
BG='#101821'
INK='#f5f5ee'
DIM='#9cacb9'
JADE='#73e3c2'
GOLD='#ffbc70'
W,H=1440,860
TITLES=['Realign and turn one layer','Stand both markers in cups','Dock both earbuds and close the lid',
        'Arrange four letters','Recover after a push','Recover during descent']
@lru_cache(None)
def font(size,bold):
    for name in (('Arial Bold.ttf','DejaVuSans-Bold.ttf') if bold else ('Arial.ttf','DejaVuSans.ttf')):
        try:return ImageFont.truetype(name,size)
        except OSError:pass
    return ImageFont.load_default(size)
def numbers(task,q,d):
    if task=='cube':
        angle=math.degrees(2*math.acos(min(1,abs(q[19]))))
        return [('BODY ERROR',f'{angle:.1f}°'),('LAYER TURN',f'{-math.degrees(q[23]):.1f}°')]
    if task=='buds':
        X,Y=d.mocap_pos[0,:2]
        n=sum(math.hypot(q[j]-x-X,q[j+1]-Y)<.008 and abs(q[j+2]-.013)<.002 for j,x in [(16,-.03),(23,.03)])
        return [('IN THE CASE',f'{n} / 2'),('LID ANGLE',f'{abs(math.degrees(q[30])):.1f}°')]
    if task=='marker':
        def angle(j):
            a,b,c,d=q[j+3:j+7]
            return math.degrees(math.asin(np.clip(2*(c*d+a*b),-1,1)))
        return [('LEFT PITCH',f'{angle(16):.1f}°'),('RIGHT PITCH',f'{angle(23):.1f}°')]
    blocks=q[16:].reshape(-1,7)
    distances=[math.hypot(x-.16*i+.24,y-.1)*1000 for i,(x,y,*_) in enumerate(blocks)]
    return [('WITHIN 5 MM',f'{sum(d<=5 for d in distances)} / 4'),('MAX XY ERROR',f'{max(distances):.1f} mm')]
def scene(index,preview,cases):
    n,seed=cases[index]
    task=TASKS[n]
    folder=HERE/'traces'/f'{task}-{seed}' 
    meta=json.loads((folder/'record.json').read_text())
    sensor=[Image.open(p).convert('RGB').resize((400,263),Image.Resampling.LANCZOS) for p in sorted(folder.glob('frame-*.png'))]
    traj=np.load(folder/'spectator.npy')
    stats=rows(HERE/'results',task)
    if task=='cube':
        face=int(meta['result']['face'])
        stats=[r for r in stats if int(r['face'])==face]
        if int(meta['result']['ok']):traj=traj[:(meta['ticks'][-1]+271)//2]
    total=sum(int(r['ok']) for r in stats)
    model=make(task)
    model.vis.global_.fovy=34
    model.vis.quality.shadowsize=1024
    d=mj.MjData(model)
    trial.set_targets(d,task,seed)
    camera=mj.MjvCamera()
    camera.lookat[:]=[0,.01,.054]
    camera.distance=1.19
    camera.azimuth=90
    camera.elevation=-64
    if task=='marker':
        camera.azimuth=-102
        camera.elevation=-36
        camera.distance=1.18
        camera.lookat[:]=[0,.094,.08]
    elif task=='cube':
        camera.azimuth=-122
        camera.elevation=-38
        camera.distance=.66
        camera.lookat[:]=[-.094,.004,.073]
    elif task=='buds':
        camera.azimuth=90
        camera.elevation=-70
        camera.distance=.80
        camera.lookat[:]=[0,.03,.043]
    with mj.Renderer(model,690,968) as renderer:
        for j,q in enumerate(traj):
            middle=[86,76,139,45,68,76][n]
            if preview and j not in {0,middle,len(traj)-1}:continue
            tick=2*j+1
            now=(tick+1)*.02
            d.qpos[:]=q
            d.time=now
            mj.mj_forward(model,d)
            renderer.update_scene(d,camera)
            image=Image.new('RGB',(W,H),BG)
            image.paste(Image.fromarray(renderer.render()),(0,96))
            ix=sum(t<=tick for t in meta['ticks'])-1
            image.paste(sensor[ix],(1004,159))
            pen=ImageDraw.Draw(image)
            def label(x,y,msg,size=19,color=INK,bold=False,anchor='lm'):
                pen.text((x,y),msg,fill=color,font=font(size,bold),anchor=anchor)
            label(30,48,f'{index+1:02} / {len(cases):02}',21,JADE,True)
            failed=meta['result']['ok']=='0'
            title='Failed trial   /   '+task if failed else TITLES[n]
            if task=='cube':
                title=f"{FACES[face].title()} face up    /    {float(meta['result']['yaw']):+.1f}° initial yaw" if not failed else title
                if failed:title=f"Failed trial    /    {FACES[face].title()} up    /    {float(meta['result']['yaw']):+.1f}°"
            if failed and task=='buds':title='Failed trial   /   Earbud angle above 12°'
            label(153,48,title,37,GOLD if failed else INK,True)
            label(1004,36,'ONE RGB POLICY',20,JADE,True)
            label(1004,66,'4,948 bytes   /   MuJoCo simulation',20)
            label(1004,126,'LATEST SENSOR FRAME',16,DIM,True)
            label(1404,126,f'{ix+1} of {len(sensor)}',17,JADE,True,'rm')
            last=meta['ticks'][ix]*.02
            label(1004,452,f'Read at {last:.2f} s',19)
            label(1404,452,'1280 × 840',18,DIM,False,'rm')
            pen.line((1004,492,1404,492),fill='#394854',width=2)
            label(1004,525,'MEASURED IN REPLAY',16,DIM,True)
            metrics=numbers(task,q,d)
            if failed and task=='buds':
                angle=math.degrees(2*math.acos(min(1,abs(q[19]),abs(q[26]))))
                metrics[0]=('EARBUD ANGLE',f'{angle:.1f}°')
            if failed and task in ('plain','push','late'):
                height=max(abs(q[18::7]-.012))*1000
                metrics[1]=('HEIGHT ERROR',f'{height:.1f} mm')
                if float(meta['result']['rotation_deg'])>5:
                    rotation=math.degrees(2*math.acos(min(1,min(abs(q[19::7])))))
                    metrics[1]=('MAX ROTATION',f'{rotation:.1f}°')
            for r,(title,val) in enumerate(metrics):
                label(1004+r*204,580,val,34,INK,True)
                label(1004+r*204,622,title,15,DIM,True)
            pen.line((1004,662,1404,662),fill='#394854',width=2)
            label(1004,705,'THIS STARTING FACE' if task=='cube' else 'FULL TEST SET',16,DIM,True)
            label(1004,753,f'{total:,} / 1,000',36,JADE,True)
            label(1404,752,'episodes',19,INK,False,'rm')
            label(30,822,f'Spectator view    /    Seed {seed}    /    1×',18)
            pen.rectangle((440,820,954,824),fill='#394854')
            pen.rectangle((440,820,440+514*(j+1)/len(traj),824),fill=JADE)
            label(1004,821,f'{now:.2f} / {len(traj)*.04:.2f} s',17)
            if task=='cube':
                if tick<meta['ticks'][-1]:stage=f'FLIP {ix+1}'
                elif tick-meta['ticks'][-1]<122:stage='REALIGN'
                elif tick-meta['ticks'][-1]<218:stage='TURN LAYER'
                else:stage='RELEASE'
                if failed and tick>=meta['ticks'][-1]+218:stage=f"Held turn   {float(meta['result']['spin_deg']):.1f}°"
                label(1404,821,stage,18,GOLD if failed else JADE,True,'rm')
            if task in ('marker','buds'):
                positions='   '.join(f'({x:.0f}, {y:.0f})' for x,y in d.mocap_pos[:2 if task=='marker' else 1,:2]*1000)
                label(1404,821,positions+' mm',17,JADE,True,'rm')
            if task in ('push','late'):
                delta=now-float(meta['result']['push_s'])
                if delta>=0:
                    label(1404,821,('PUSH  ' if delta<=.14 else 'PUSHED  ')+meta['result']['target'],19,GOLD,True,'rm')
            yield image
def main(preview):
    check()
    data=rows(HERE/'results','cube')
    cases=[(1,FIRST),(2,FIRST),(0,int(next(r['seed'] for r in data[:6] if int(r['face'])==1)))]
    cases.extend((n,FIRST) for n in range(3,6))
    for n,task in enumerate(TASKS):
        misses=[int(r['seed']) for r in rows(HERE/'results',task) if r['ok']=='0' and not r['error']]
        if misses and (n,misses[0]) not in cases:cases.append((n,misses[0]))
    if preview:
        tiles=Image.new('RGB',(3*420,len(cases)*251))
        for n in range(len(cases)):
            for j,image in enumerate(scene(n,True,cases)):
                tiles.paste(image.resize((420,251)),(420*j,251*n))
        tiles.save(HERE/'preview.jpg',quality=92)
        return
    pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
        '-r','25','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','17','-pix_fmt','yuv420p',
        '-movflags','+faststart',str(HERE/'five-tasks.mp4')],stdin=subprocess.PIPE)
    try:
        for n in range(len(cases)):
            for image in scene(n,False,cases):pipe.stdin.write(image.tobytes())
    finally:
        pipe.stdin.close()
        if pipe.wait():raise RuntimeError('ffmpeg failed')
if __name__=='__main__':main('--preview' in sys.argv)
