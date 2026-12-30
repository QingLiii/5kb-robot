import json,math,os,random,sys,time
from pathlib import Path
from unittest.mock import patch

ROOT=Path.cwd()
sys.path.insert(0,str(ROOT/'targets'))
import certify,trial,letters

ORDER=('marker','buds','cube','plain','push','late')
MASTER=int(os.environ.get('MASTER','202612301527'))
SHARD=int(os.environ.get('SHARD','0'))
SHARDS=int(os.environ.get('SHARDS','50'))
OUT=Path(os.environ.get('OUT','runs/perturb'))
OUT.mkdir(parents=True,exist_ok=True)

seeds=random.Random(MASTER).sample(range(2**40,2**49),6000)
jobs=[(ORDER[i//1000],seeds[i]) for i in range(6000)]
mine=jobs[SHARD::SHARDS]
rows_path=OUT/f'perturb-{SHARD:02d}.jsonl'
orig_start=trial.start
orig_generate=letters.generate
t0=time.time()

def record(task,seed,mode,res):
    row=dict(task=task,seed=str(seed),mode=mode)
    for k,v in res.items():
        if isinstance(v,(int,float,str,bool)) or v is None:
            row[k]=v
    if 'ok' in row: row['ok']=int(row['ok'])
    return row

with rows_path.open('w') as out:
    for task in ORDER:
        task_seeds=[s for t,s in mine if t==task]
        if not task_seeds: continue
        m=certify.make(task); cam=certify.eye.Camera(m)
        try:
            for idx,seed in enumerate(task_seeds,1):
                for mode in ('nominal','shift5'):
                    try:
                        if mode=='nominal':
                            res=certify.run(m,cam,task,seed)
                        else:
                            theta=random.Random(seed ^ 21877846).uniform(-math.pi,math.pi)
                            dx,dy=.005*math.cos(theta),.005*math.sin(theta)
                            if task in ('cube','marker','buds'):
                                def shifted_start(mm,tt,ss,cc,_dx=dx,_dy=dy,_task=task):
                                    data=orig_start(mm,tt,ss,cc)
                                    for j in ([16] if _task=='cube' else [16,23]):
                                        data.qpos[j:j+2]+=[_dx,_dy]
                                    trial.mj.mj_forward(mm,data)
                                    return data
                                with patch.object(trial,'start',shifted_start):
                                    res=certify.run(m,cam,task,seed)
                            else:
                                def shifted_generate(ss,_dx=dx,_dy=dy):
                                    return [(a+_dx,b+_dy,c) for a,b,c in orig_generate(ss)]
                                with patch.object(letters,'generate',shifted_generate):
                                    res=certify.run(m,cam,task,seed)
                    except Exception as exc:
                        res={'ok':0,'error':f'{type(exc).__name__}: {exc}'}
                    out.write(json.dumps(record(task,seed,mode,res),default=float)+'\n')
                    out.flush()
                if idx%10==0:
                    print(f'shard {SHARD} {task} {idx}/{len(task_seeds)} {time.time()-t0:.1f}s',flush=True)
        finally:
            cam.r.close()

print(f'shard {SHARD} done {len(mine)} jobs x2 modes in {time.time()-t0:.1f}s -> {rows_path}',flush=True)
