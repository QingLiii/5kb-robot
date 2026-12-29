"""Report the largest final angle, its actual yaw and the visual grasp axis."""
import json,math
import cv2,numpy as np
import brain
from report import HERE

def yaw(q):
    a,b,c,d=q[3:]
    return math.degrees(math.atan2(2*(a*d+b*c),1-2*(c*c+d*d)))
for file in sorted((HERE/'traces').glob('*/record.json')):
    meta=json.loads(file.read_text())
    if meta['result']['ok']=='1' or meta['task'] not in ('push','late','plain'):continue
    poses=np.load(file.parent/'spectator.npy').reshape(-1,44)[:,16:].reshape(-1,4,7)
    i=np.argmin(abs(poses[-1,:,3]))
    print(file.parent.name,'push',meta['result']['target'],'at',meta['result']['push_s'],'s')
    print('final yaw in degrees',dict(zip('JEPA',[round(yaw(q),2) for q in poses[-1]])))
    print('heights over the last 320 ms, samples every 40 ms, JEPA in mm')
    for p in poses[-8:]:print((1000*p[:,2]).round(2))
    print('largest final tilt','JEPA'[i],'/ time, actual yaw, mask pixels, mask axis if unobstructed')
    for n,t in enumerate(meta['ticks']):
        frame=cv2.imread(str(file.parent/f'frame-{n:02}.png'))[:,:,::-1].copy()
        mask=brain.M(brain.T(frame)(24),i)
        axis='-'
        if i and cv2.countNonZero(mask):
            _,(w,h),a=cv2.minAreaRect(cv2.findNonZero(mask))
            axis=round((90*(w>h)-a+90)%180-90,2)
        print(t*.02,round(yaw(poses[max(0,t//2-1),i]),2),cv2.countNonZero(mask),axis)

def axes(q):
    w,x,y,z=q[19:23]
    up=[1-2*(x*x+y*y),2*(y*z+w*x),2*(x*z-w*y)]
    n=int(np.argmax(np.abs(up)))
    return ['blue','yellow','red','green','orange','white'][n*2+int(up[n]<0)]
for file in sorted((HERE/'traces').glob('cube-*/record.json')):
    meta=json.loads(file.read_text())
    if meta['result']['ok']=='1' and not (meta['result']['face']=='5' and len(meta['ticks'])==3):continue
    states=np.load(file.parent/'spectator.npy')
    print(file.parent.name,meta['result'])
    ctrl=brain.Policy()
    ticks=meta['ticks']
    for t in range(772):
        frame=None
        if ctrl.need():
            i=ticks.index(t)
            frame=cv2.imread(str(file.parent/f'frame-{i:02}.png'))[:,:,::-1].copy()
        ctrl.command(frame)
        if frame is not None:
            v=ctrl.g[0].gi_frame.f_locals
            print('read',t,'top and side',' '.join(['white','orange','yellow','green','blue','red'][int(v[k])] for k in ('j','l')),
                  'center mm',round(v['x']-400,2),round(120-v['y'],2),'correction deg',round(-math.degrees(v['a']),2))
    samples={0,771}
    for t in ticks:
        samples.update(t+n for n in (0,62,78,122,151,178,192,219,249))
    for t in sorted(samples):
        if t>=772:continue
        q=states[max(0,(t-1)//2)]
        print(t,'mm',(q[16:19]*1000).round(2),'top',axes(q),'body err',round(math.degrees(2*math.acos(min(abs(q[19]),1))),2),
              'turn',round(-math.degrees(q[23]),2),'jaws',(q[[6,14]]*-1000).round(1))

for file in sorted((HERE/'traces').glob('buds-*/record.json')):
    meta=json.loads(file.read_text())
    if meta['result']['ok']=='1':continue
    print(file.parent.name,meta['result'])
    poses=np.load(file.parent/'spectator.npy')
    x,y=(float(meta['result'][k]) for k in ('x0','y0'))
    for j,s in ((16,-1),(23,1)):
        print('left' if s<0 else 'right','/ time, XY error mm, height mm, angle deg')
        for i,q in enumerate(poses):
            if i%5 and i!=len(poses)-1:continue
            err=math.hypot(1000*q[j]-x-30*s,1000*q[j+1]-y)
            if err>20:continue
            angle=math.degrees(2*math.acos(min(1,abs(q[j+3]))))
            print(round((i+1)*.04,2),round(err,2),round(1000*q[j+2],2),round(angle,2))
