from pathlib import Path
import sys
sys.path.append(str(Path(__file__).resolve().parents[1]))
import world
from world import mj
import numpy as np
import math,random

FACES="blue yellow red green orange white".split()
def initial(seed):
    r=random.Random(seed)
    # Balanced randomized blocks. The controller never sees the seed or draw.
    face=random.Random(763811+seed//6).sample(range(6),6)[seed%6]
    return r.uniform(-.092,-.016),r.uniform(-.072,.008),r.uniform(-math.pi,math.pi),face
def place(m,d,x,y,a,i):
    axis=np.array([1.,0.,0.] if i<4 else [0.,1.,0.])
    delta=np.empty(4)
    mj.mju_axisAngle2Quat(delta,axis,[0,2,1,-1,-1,1][i]*math.pi/2)
    d.qpos[16:19]=x,y,.030
    mj.mju_mulQuat(d.qpos[19:23],np.array([math.cos(a/2),0.,0.,math.sin(a/2)]),delta)
    mj.mj_forward(m,d)
def targets(task,seed):
    u=random.Random(8730211+seed).uniform
    if task=='marker':return [(s*u(100,300),u(195,315)) for s in (-1,1)]
    if task=='buds':return [(u(-75,75),u(50,130))]
    return []
def set_targets(d,task,seed):
    for j,(x,y) in enumerate(targets(task,seed)):
        d.mocap_pos[j]=x*.001,y*.001,0.
    if task=="buds":d.mocap_pos[1]=d.mocap_pos[0]
def start(m,task,seed,ctrl):
    rng=random.Random(seed)
    d=mj.MjData(m)
    set_targets(d,task,seed)
    d.qpos[:16]=d.ctrl[:]=ctrl.previous
    if task=='cube':
        place(m,d,*initial(seed))
        return d
    else:
        x,y,z,a=special(m,d,task,rng)
    d.qpos[16:23]=x,y,z,math.cos(a/2),0,0,math.sin(a/2)
    mj.mj_forward(m,d)
    return d

def special(m,d,task,rng):
    def pose(s):
        return s*rng.uniform(.15,.25),rng.uniform(-.065,.005),.010,rng.uniform(-.42,.42)
    if task=='marker':
        x,y,z,a=pose(1)
        d.qpos[23:30]=x,y,z,math.cos(a/2),0,0,math.sin(a/2)
        return pose(-1)
    if task=='buds':
        def ear(s):
            return s*rng.uniform(.125,.245),rng.uniform(-.084,-.015),.009,rng.uniform(-.32,.32)
        x,y,z,a=ear(1)
        d.qpos[23:30]=x,y,z,math.cos(a/2),0,0,math.sin(a/2)
        d.qpos[30]=rng.uniform(1.78,1.92)
        return ear(-1)
    raise ValueError(task)
