"""Score an RGB-only controller. Ground truth and event logs stay in this process."""
import csv,sys,math,time
from pathlib import Path
import trial,world,eye,brain
from trial import mj,np
import cv2
cv2.setNumThreads(1)
HERE=Path(__file__).resolve().parent
import letters as evaluate,scene
def deg(q):
    return math.degrees(2*math.acos(min(1,abs(q))))
class Score:
    def __init__(self,m,task,d):
        self.m=m
        self.task=task
        self.goals=d.mocap_pos[:,:2].copy()*1000
        self.pads=[m.geom(f'pad{i}_{j}').id for i in range(2) for j in (7,8)]
        self.hit=self.clip=self.longest=self.both=self.spin=self.tilt=0
        self.release=True
        self.end=0
        self.peak=0
        self.lift=[0.,0.]
        self.vertical=[0.,0.]
        self.offset=0
        self.height=0
        self.angle=0
        self.low=0
        self.engaged=None
        self.initial=0
        self.segment_ok=False
        self.lid_max=self.lid_end=self.closed_by_hand=0
        self.lid_min=180
        self.early=False
        self.bounds=m.jnt_range[:16]
        self.names=[m.body(i).name for i in m.geom_bodyid]
        self.kind=m.geom_contype.tolist()
        self.types={2,8}
    def step(self,d,t):
        q=d.qpos
        pads=set()
        holding=False
        for a,b in d.contact.geom:
            u,v=self.kind[a],self.kind[b]
            if v in self.types:a,b,u,v=b,a,v,u
            if u in self.types:
                if v==1 or v in self.types:self.hit+=1
                if v==4:
                    holding=True
                    pads.add((a,self.names[b]))
        if t>=self.steps-80:
            self.release &= (not holding and max(q[6],q[7],q[14],q[15])<-.034)
        self.peak=max(self.peak,q[18]*1000)
        if self.task=='cube':
            angle=-math.degrees(q[23])
            if q[18]>=.080 and all((g,'object' if i<2 else 'slice') in pads for i,g in enumerate(self.pads)):
                if self.engaged is None:self.engaged=angle
                if not self.both:self.low=angle
                self.both+=1
                self.longest=max(self.longest,self.both)
                if self.both>=150:
                    self.spin=max(self.spin,angle-self.low)
                    self.segment_ok |= 85<=angle-self.low<=95
                self.tilt=max(self.tilt,deg(q[19]))
            else:self.both=0
            if t>=self.steps-80:
                self.end=max(self.end,abs(90-angle),deg(q[19]),abs(1000*q[18]-30)*2.5)
        elif self.task=='marker':
            for i,j in enumerate((16,23)):
                x,y,z=q[j:j+3]*1000
                # Local +Y points at the top end of a vertical marker.
                normal=d.xmat[self.m.jnt_bodyid[16+i],7]
                if all((g,('left','right')[i]) in pads for g in self.pads[i*2:i*2+2]):
                    self.lift[i]=max(self.lift[i],z)
                    if z>90:self.vertical[i]=max(self.vertical[i],normal)
                if t>=self.steps-80:
                    self.offset=max(self.offset,math.hypot(x-self.goals[i,0],y-self.goals[i,1]))
                    self.angle=max(self.angle,math.degrees(math.acos(min(1,normal))))
                    self.height=max(self.height,abs(z-74))
        elif self.task=='buds':
            inside=True
            for i,j in enumerate((16,23)):
                x,y,z=q[j:j+3]*1000
                if all((g,('left','right')[i]) in pads for g in self.pads[i*2:i*2+2]):
                    self.lift[i]=max(self.lift[i],z)
                err=math.hypot(x-self.goals[0,0]-30*(2*i-1),y-self.goals[0,1])
                inside &= err<8 and abs(z-13)<2
                if t>=self.steps-80:
                    self.offset=max(self.offset,err)
                    self.angle=max(self.angle,deg(q[j+3]))
                    self.height=max(self.height,abs(z-13))
            a=math.degrees(q[30])
            self.lid_max=max(self.lid_max,a)
            self.lid_min=min(self.lid_min,a)
            if a<95 and not inside:self.early=True
            if inside and a>85 and any(name=='lid' for g,name in pads):
                self.closed_by_hand+=1
            if t>=self.steps-80:self.lid_end=max(self.lid_end,abs(a))
    def finish(self,d):
        safe=np.isfinite(d.qpos).all() and not any(w.number for w in d.warning)
        stable=max(abs(d.qvel[16:]))<.05
        common=safe and self.release and stable and not self.hit and not self.clip
        if self.task=='cube':
            passed=self.segment_ok and self.longest>=150 and 85<=self.spin<=95 and self.tilt<=5 and self.end<=5
            details=dict(entry_deg=self.engaged if self.engaged is not None else 0,face=self.face,yaw=self.initial,held_ms=self.longest*4,spin_deg=self.spin,tilt_deg=self.tilt,final_deg=-math.degrees(d.qpos[23]),end_score=self.end)
        elif self.task=='marker':
            passed=min(self.lift)>=140 and min(self.vertical)>=math.cos(math.radians(8)) and self.angle<=12 and self.offset<=17 and self.height<=3
            details=dict(min_lift=min(self.lift),vertical=min(self.vertical),xy_mm=self.offset,height_mm=self.height,tilt_deg=self.angle)
        elif self.task=='buds':
            passed=(min(self.lift)>55 and self.offset<8 and self.height<2 and self.angle<12 and
                    not self.early and self.closed_by_hand>=5 and self.lid_end<3 and self.lid_max<113 and self.lid_min>-3)
            details=dict(min_lift=min(self.lift),xy_mm=self.offset,height_mm=self.height,rotation_deg=self.angle,
                         contact_ms=4*self.closed_by_hand,early=int(self.early),max_deg=self.lid_max,min_deg=self.lid_min,lid_deg=self.lid_end)
        return dict(ok=int(common and passed),peak_mm=self.peak,hits=self.hit,clips=self.clip,
                    released=int(self.release),safe=int(safe),stable=int(stable),**details)
def run(m,cam,task,seed,watch=None):
    if task in ('plain','push','late'):
        row=evaluate.run(m,cam,seed,task,frames=watch)
        return dict(zip(evaluate.HEADER[2:],row[2:]))
    c=brain.Policy()
    cam.reset(seed)
    d=trial.start(m,task,seed,c)
    score=Score(m,task,d)
    if task=='cube':
        x,y,a,score.face=trial.initial(seed)
        score.initial=math.degrees(a)
    score.steps={'cube':772,'buds':370,'marker':270}[task]*5
    reads=cam.n
    lo,hi=score.bounds.T
    for t in range(score.steps//5):
        frame=cam.view(d).copy() if c.need() else None
        cmds=c.command(frame)
        if not np.isfinite(cmds).all():raise ValueError('non-finite command')
        if (cmds<lo-1e-6).any() or (cmds>hi+1e-6).any():score.clip+=1
        for j,cmd in enumerate(cmds):
            d.ctrl[:]=cmd
            mj.mj_step(m,d)
            score.step(d,t*5+j)
        if watch:watch(m,d,t)
    loc={f'{axis}{j}':xy[k] for j,xy in enumerate(score.goals) for k,axis in enumerate(('x','y'))}
    if task=="buds":assert np.array_equal(score.goals[0],score.goals[1])
    assert np.array_equal(score.goals,d.mocap_pos[:,:2]*1000)
    return dict(**score.finish(d),frames=cam.n-reads,**loc)
def make(task):
    return scene.make() if task in ('plain','push','late') else world.model(task)
def main(tasks,first,n,out):
    Path(out).mkdir(exist_ok=True,parents=True)
    for task in tasks.split(','):
        start=time.monotonic()
        m=make(task)
        cam=eye.Camera(m)
        passed=0
        try:
            with open(Path(out)/(task+'.csv'),'w') as f:
                rows=[]
                for i in range(first,first+n):
                    try:row=run(m,cam,task,i)
                    except Exception as e:row=dict(ok=0,error=repr(e))
                    if task=='cube' and 'face' not in row:
                        x,y,a,face=trial.initial(i)
                        row.update(face=face,yaw=math.degrees(a))
                    rows.append(dict(seed=i,**{k:round(v,5) if isinstance(v,float) else v for k,v in row.items()}))
                    passed+=row['ok']
                    if len(rows)%100==0:
                        print(task,len(rows),passed,round(time.monotonic()-start,2),flush=True)
                fields=list(dict.fromkeys(k for r in rows for k in r))
                if 'error' not in fields:fields.append('error')
                writer=csv.DictWriter(f,fields)
                writer.writeheader()
                writer.writerows(rows)
            print(task,passed,'/',n,'seconds',round(time.monotonic()-start,2),flush=True)
        finally:cam.r.close()
if __name__=='__main__':
    main(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
