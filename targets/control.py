"""Change only the goal shown to the camera. Never move the scored fixtures."""
from pathlib import Path
import csv
import numpy as np
from certify import make,run,mj,trial,brain,eye,HERE
from report import check,rows
class OtherImage:
    def __init__(self,m,task,camera):
        self.m=m
        self.task=task
        self.camera=camera
        self.n=0
    def reset(self,seed):
        self.camera.reset(seed)
        self.alt=trial.start(self.m,self.task,seed,brain.Policy())
        trial.set_targets(self.alt,self.task,seed+1000)
        mj.mj_forward(self.m,self.alt)
    def view(self,real):
        assert self.alt.time==real.time==0 and np.array_equal(real.qpos,self.alt.qpos)
        assert not np.array_equal(real.mocap_pos,self.alt.mocap_pos)
        self.n+=1
        return self.camera.view(self.alt)

def estimates(task,m,cam):
    """Observe the first planned waypoint coordinates only after Policy.command returns."""
    with (HERE/'results'/('localize-'+task+'.csv')).open('w') as f:
        writer=csv.writer(f)
        writer.writerow(['seed','index','actual_x','actual_y','estimate_x','estimate_y','error_mm'])
        errors=[]
        for row in rows(HERE/'results',task):
            seed=int(row['seed'])
            c=brain.Policy()
            cam.reset(seed)
            d=trial.start(m,task,seed,c)
            c.command(cam.view(d).copy())
            for j,(x,y) in enumerate(trial.targets(task,seed)):
                # Undo the grasp offsets. Markers aim 2 mm beyond the cup. The
                # first earbud slot is 30 mm left of the center of the case.
                loc=c.g[j].gi_frame.f_locals
                X,Y=loc['X'],loc['Y']
                if task=='marker':Y-=2
                else:X+=30
                error=np.hypot(X-x,Y-y)
                errors.append(error)
                writer.writerow([seed,j,x,y,X,Y,error])
    print(task,'RGB center error mm p50 p95 max',np.percentile(errors,[50,95,100]).round(4))

if __name__=='__main__':
    check()
    with (HERE/'results'/'swap.csv').open('w') as f:
        writer=csv.writer(f)
        writer.writerow(['task','seed','pictured_seed','normal','wrong_goal','mean_goal_change_mm'])
        for task in ('marker','buds'):
            m=make(task)
            camera=eye.Camera(m)
            try:
                estimates(task,m,camera)
                swapped=OtherImage(m,task,camera)
                a=b=0
                for seed in range(250000,250100):
                    normal=run(m,camera,task,seed)
                    other=run(m,swapped,task,seed)
                    a+=normal['ok'];b+=other['ok']
                    x=np.array(trial.targets(task,seed))
                    y=np.array(trial.targets(task,seed+1000))
                    writer.writerow([task,seed,seed+1000,normal['ok'],other['ok'],np.linalg.norm(x-y,axis=1).mean()])
                print(task,'correct image',a,'/ 100, wrong image',b,'/ 100')
            finally:camera.r.close()
    for task in ('push','late'):
        m=make(task);camera=eye.Camera(m)
        try:
            for seed in (130752,210495):
                result=run(m,camera,task,seed)
                print(task,seed,result['ok'],result['rotation_deg'],result['height_err_mm'])
        finally:camera.r.close()
