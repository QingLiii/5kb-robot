"""Raw bytes, frozen sources, completeness, exact single and joint lower bounds."""
import csv,sys,math,hashlib
from pathlib import Path
from statistics import mean

HERE=Path(__file__).resolve().parent
TASKS='cube marker buds plain push late'.split()
FACES='blue yellow red green orange white'.split()
FIRST=240000
def check():
    for line in (HERE/'frozen.sha256').read_text().splitlines():
        expected,name=line.split('  ')
        assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==expected,name
    budget=sum((HERE/name).stat().st_size for name in ('brain.py','eye.py'))
    assert budget<=5000
    return budget
def lower(k,n,alpha):
    if not k:return 0
    lo,hi=0.,1.
    for _ in range(60):
        p=(lo+hi)/2
        tail=sum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(k,n+1))
        if tail<alpha:lo=p
        else:hi=p
    return lo
def rows(path,task):
    with (path/(task+'.csv')).open() as f:
        data=list(csv.DictReader(f))
    assert [int(r['seed']) for r in data]==list(range(FIRST,FIRST+(6000 if task=='cube' else 1000)))
    assert all(r['ok'] in ['0','1'] for r in data)
    return data
def groups(path):
    data=rows(path,'cube')
    for i,name in enumerate(FACES):
        subset=[r for r in data if int(r['face'])==i]
        assert len(subset)==1000
        assert all(-180<=float(r['yaw'])<=180 for r in subset)
        yield name,subset
    for name in TASKS[1:]:
        yield name,rows(path,name)
if __name__=='__main__':
    print(check(),'B, frozen files match')
    out=Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'results'
    passed=True
    for task,data in groups(out):
        n=len(data)
        good=[r for r in data if int(r['ok'])]
        k=len(good)
        passed &= k>=990
        print(f'{task:7} {k}/{n}  {k/n:.2%}  95% lower {lower(k,n,.05):.4%}  simultaneous {lower(k,n,.05/11):.4%}')
        print('  failures:',','.join(r['seed'] for r in data if not int(r['ok'])) or 'none')
        print('  mean reads:',round(mean(int(r['frames']) for r in data if r['frames']),3))
        fields=dict(cube='yaw held_ms spin_deg tilt_deg final_deg',marker='min_lift xy_mm height_mm tilt_deg',
                    buds='min_lift xy_mm rotation_deg contact_ms min_deg max_deg lid_deg')
        for name in fields.get('cube' if task in FACES else task,'xy_mm height_err_mm rotation_deg min_peak_mm shove_mm').split():
            values=[float(r[name]) for r in good]
            if values:print(' ',name,min(values),max(values))
    print('All sample gates:',passed)
