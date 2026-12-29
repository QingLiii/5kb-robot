"""Re-run chosen rows with an RGB/command recorder. States are for spectators only."""
from pathlib import Path
import hashlib,json
import numpy as np
import cv2
from certify import make,run,brain,eye
from report import HERE,TASKS,rows,check

Controller=brain.Policy
def capture(task,seed,expected):
    folder=HERE/'traces'/f'{task}-{seed}'
    folder.mkdir(parents=True,exist_ok=True)
    frames,commands,ticks,poses=[],[],[],[]
    class Logged(Controller):
        def command(self,image):
            if image is not None:
                frames.append(image.copy())
                ticks.append(len(commands))
            target=super().command(image)
            commands.append(target.copy())
            return target
    def observe(model,d,t,*args):
        if t%2==1:poses.append(d.qpos.copy())
    m=make(task)
    camera=eye.Camera(m)
    brain.Policy=Logged
    try:result=run(m,camera,task,seed,observe)
    finally:
        brain.Policy=Controller
        camera.r.close()
    for key,value in result.items():
        if key in ('target',):assert value==expected[key]
        else:assert abs(float(expected[key])-value)<.000011,(task,key,value,expected[key])
    for i,image in enumerate(frames):
        assert cv2.imwrite(str(folder/f'frame-{i:02}.png'),image[:,:,::-1])
    actions=np.stack(commands)
    np.save(folder/'commands.npy',actions)
    np.save(folder/'spectator.npy',np.stack(poses))
    meta=dict(task=task,seed=seed,ticks=ticks,result=expected,
              sha256=hashlib.sha256(actions.tobytes()).hexdigest())
    (folder/'record.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(folder.name,len(frames),actions.shape,'row reproduced')
if __name__=='__main__':
    check()
    for task in TASKS:
        data=rows(HERE/'results',task)
        picks=[data[0]]
        if task=='cube':
            picks=data[:6]
            picks.extend([r for r in data if r['face']=='5' and r['frames']=='3'][:1])
        for row in data:
            if row in picks or row['ok']=='0':
                if not row['error']:capture(task,int(row['seed']),row)
    # One observation stream per held-out condition plus any completed misses.
    for task in TASKS:
        file=HERE/'results'/'holdout'/(task+'.jsonl')
        if not file.exists():continue
        for i,line in enumerate(file.read_text().splitlines()):
            row=json.loads(line)
            if (not i or not row['ok']) and not row.get('error'):
                capture(task,int(row['seed']),{k:str(v) for k,v in row.items()})
