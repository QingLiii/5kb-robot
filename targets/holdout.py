"""Prospective random split, immutable seed manifest and serial evaluation."""
import csv,hashlib,json,random,secrets,sys,time
from collections import Counter
from pathlib import Path
from report import HERE,check,lower,FACES

ORDER=('marker','buds','cube','plain','push','late')
def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()
def plan(master):
    all_seeds=random.Random(master).sample(range(2**40,2**49),6000)
    return [(ORDER[i//1000],str(seed)) for i,seed in enumerate(all_seeds)]
def draw(folder,master):
    check()
    folder.mkdir(parents=True,exist_ok=False)
    with (folder/'seeds.csv').open('x') as f:
        w=csv.writer(f)
        w.writerow(['task','seed'])
        w.writerows(plan(master))
    meta=dict(master=str(master),manifest=digest(folder/'seeds.csv'),
              frozen=digest(HERE/'frozen.sha256'),driver=digest(HERE/'holdout.py'),
              protocol=digest(HERE/'holdout.md'))
    (folder/'draw.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(meta)
def load(folder):
    check()
    meta=json.loads((folder/'draw.json').read_text())
    for key,path in (('manifest',folder/'seeds.csv'),('frozen',HERE/'frozen.sha256'),
                     ('driver',HERE/'holdout.py'),('protocol',HERE/'holdout.md')):
        assert digest(path)==meta[key],key
    with (folder/'seeds.csv').open() as f:
        data=[(r['task'],r['seed']) for r in csv.DictReader(f)]
    assert data==plan(int(meta['master']))
    assert len({seed for _,seed in data})==6000
    return data
def run(folder,out):
    data=load(folder)
    from certify import make,run as episode,eye
    out.mkdir(parents=True,exist_ok=False)
    for task in ORDER:
        m=make(task);cam=eye.Camera(m)
        start=time.monotonic()
        count=0
        try:
            with (out/(task+'.jsonl')).open('x') as f:
                for name,seed in data:
                    if name!=task:continue
                    try:r=episode(m,cam,task,int(seed))
                    except Exception as e:r={'ok':0,'error':repr(e)}
                    f.write(json.dumps(dict(seed=seed,**r),default=float)+'\n')
                    count+=1
                    if count%250==0:
                        f.flush()
                        print(name,count,round(time.monotonic()-start,1),'s',flush=True)
        finally:cam.r.close()
    load(folder)
def verify(folder,out):
    data=load(folder)
    passed=True
    faces=Counter();wins=Counter()
    for task in ORDER:
        lines=(out/(task+'.jsonl')).read_text().splitlines()
        rows=[json.loads(line) for line in lines]
        assert [r['seed'] for r in rows]==[seed for name,seed in data if name==task]
        assert all(r['ok'] in [0,1] for r in rows)
        k=sum(r['ok'] for r in rows)
        passed &= k>=990
        print(f'{task:7} {k}/1000   {k/1000:.2%}   lower {lower(k,1000,.05):.4%}   simultaneous {lower(k,1000,.05/6):.4%}')
        print('  misses',','.join(r['seed'] for r in rows if not r['ok']) or 'none')
        if task=='cube':
            for r in rows:
                face=FACES[random.Random(763811+int(r['seed'])//6).sample(range(6),6)[int(r['seed'])%6]]
                faces[face]+=1
                wins[face]+=r['ok']
            print('  faces',', '.join(f'{f} {wins[f]}/{faces[f]}' for f in FACES))
    print('All sample gates:',passed)
if __name__=='__main__':
    command=sys.argv[1]
    if command=='draw':
        draw(Path(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else secrets.randbits(128))
    elif command=='run':run(Path(sys.argv[2]),Path(sys.argv[3]))
    elif command=='verify':verify(Path(sys.argv[2]),Path(sys.argv[3]))
    else:raise SystemExit('draw | run | verify')
