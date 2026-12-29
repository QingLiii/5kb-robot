"""Independent 2-arm test. No pose writes after reset. Control at 50 Hz."""
import csv,math,time,random,sys
import numpy as np
import mujoco as mj
from scene import make,BASES,GOALS,NAMES
from random import Random
import brain as vision

DT=.004
STEPS=370
def generate(seed):
    rng=random.Random(seed)
    start=[]
    for i in range(4):
        sign=-1 if i<2 else 1
        while True:
            x=sign*rng.uniform(.092,.335)
            y=rng.uniform(-.105,-.018)
            if all(math.hypot(x-u,y-v)>.121 for u,v,_ in start):break
        start.append((x,y,rng.uniform(-1.38,1.38)))
    return start

def schedule(seed,start):
    # Horizontal shove over 140 ms, in either approach, before the jaws close.
    rng=random.Random(91100000+seed)
    i=rng.randrange(4)
    when=rng.randrange(45,141)+(720 if i in (1,2) else 0)
    x,y,_=start[i]
    for attempt in range(5000):
        theta=rng.uniform(-math.pi,math.pi)
        acc=rng.uniform(9.40,10.30)
        v=acc-.6*9.81
        travel=.5*v*.14**2*(1+v/(.6*9.81))
        dx,dy=math.cos(theta),math.sin(theta)
        X,Y=x+dx*travel,y+dy*travel
        if not (.09<abs(X)<.34 and -.118<Y<-.012):continue
        if i in (0,3):
            u,w,_=start[1 if i==0 else 2]
            t=min(travel,max(0,(u-x)*dx+(w-y)*dy))
            if math.hypot(x+t*dx-u,y+t*dy-w)<.107:continue
        return i,when,acc*dx,acc*dy
    raise RuntimeError(f'No safe push for seed {seed}')

def setup(model,start,controller):
    d=mj.MjData(model)
    d.qpos[:16]=controller.previous
    d.ctrl[:]=controller.previous
    for q,(x,y,angle) in zip(d.qpos[16:].reshape(4,7),start):
        q[:]=x,y,.012,math.cos(angle/2),0,0,math.sin(angle/2)
    mj.mj_forward(model,d)
    return d

def later(seed,start):
    i,t,x,y=schedule(seed,start)
    t=(720 if i in (1,2) else 0)+Random(11000+seed).randrange(165,191)
    return i,t,x,y
def run(model,cam,seed,mode,frames=None,observer=None):
    assert mode in ('plain','push','late','stale','static','static_push')
    cam.reset(seed,mode not in ("static","static_push"))
    start=generate(seed)
    ctrl=vision.Policy()
    d=setup(model,start,ctrl)
    select= later if mode=='late' else schedule
    i,when,fx,fy=select(seed,start) if mode not in ('plain','static') else (0,-100,0,0)
    reads=cam.n
    first=None
    body=model.body(NAMES[i]).id
    load=d.xfrc_applied[body]
    push=np.array([fx,fy])*model.body_mass[body]
    disp=0.
    heights=np.zeros(4)
    worst=np.zeros(3)
    arm_hit=0
    clip=0
    # Precompute contact types: masks 2 and 8 identify the two arms.
    types=model.geom_contype
    bounds=model.jnt_range[:16]
    for t in range(STEPS):
        frame=None
        if ctrl.need():
            if mode=='stale' and first is not None:
                frame=first
            else:
                frame=cam.view(d)
                if first is None:first=frame.copy()
            assert frame.dtype==np.uint8 and frame.shape==(840,1280,3)
            if observer:observer(t,frame,ctrl)
        controls=ctrl.command(None if frame is None else frame.copy())
        if (controls<bounds[:,0]-1e-6).any() or (controls>bounds[:,1]+1e-6).any():
            clip+=1
        for sub,cmd in enumerate(controls):
            tick=5*t+sub
            if tick==when:load[:2]=push
            if tick==when+35:load[:2]=0
            d.ctrl[:]=cmd
            mj.mj_step(model,d)
        if 0<=tick-when<=80:
            disp=max(disp,math.hypot(d.qpos[16+7*i]-start[i][0],d.qpos[17+7*i]-start[i][1]))
        q=d.qpos[16:].reshape(4,7)
        heights=np.maximum(heights,q[:,2])
        if frames:frames(model,d,t,start,i,when,fx,fy)
        if t>=STEPS-16:
            for block,(x,y) in zip(q,GOALS):
                worst=np.maximum(worst,(math.hypot(block[0]-x,block[1]-y),
                    abs(block[2]-.012),2*math.acos(min(1,abs(block[3])))))
        # Arm contacts are monitored at controller ticks, not part of the observation.
        contacts=types[d.contact.geom]
        if ((contacts[:,0]*contacts[:,1]==16)&(contacts[:,0]!=4)).any(): arm_hit+=1
    released=min(-d.qpos[6],-d.qpos[7],-d.qpos[14],-d.qpos[15])>.034
    safe=not any(w.number for w in d.warning) and np.isfinite(d.qpos).all()
    stable=max(abs(d.qvel[16:]))<.05
    ok=(worst[0]<=.005 and worst[1]<=.002 and worst[2]<=math.radians(5)
        and heights.min()>=.042 and released and stable and safe and not clip and not arm_hit
        and (mode in ('plain','static') or disp>=.035))
    return [mode,seed,int(ok),NAMES[i] if mode not in ('plain','static') else '-',round(when*DT,3) if mode not in ('plain','static') else 0,
            round(1000*disp,3),round(worst[0]*1000,3),round(worst[1]*1000,3),
            round(math.degrees(worst[2]),3),round(1000*heights.min(),2),arm_hit,clip,
            int(released),int(stable),int(safe),cam.n-reads]
HEADER='mode seed ok target push_s shove_mm xy_mm height_err_mm rotation_deg min_peak_mm contacts clips released stable safe frames'.split()
