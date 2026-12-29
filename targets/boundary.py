"""Development only. All endpoint combinations, independent of the object pose."""
import csv,itertools
from certify import make,run,eye,trial,HERE
if __name__=='__main__':
    original=trial.targets
    (HERE/'results').mkdir(exist_ok=True)
    for task in ('buds','marker'):
        m=make(task);cam=eye.Camera(m)
        cases=list(itertools.product((-75,75),(50,130))) if task=='buds' else list(itertools.product((-300,-100),(195,315),(100,300),(195,315)))
        with (HERE/'results'/('edge-'+task+'.csv')).open('w') as f:
            writer=None
            try:
                for seed,case in itertools.product(range(20),cases):
                    trial.targets=lambda t,i:list(zip(case[::2],case[1::2]))
                    row=run(m,cam,task,seed)
                    if writer is None:
                        writer=csv.DictWriter(f,['seed',*row]);writer.writeheader()
                    writer.writerow(dict(seed=seed,**row))
            finally:
                cam.r.close();trial.targets=original
