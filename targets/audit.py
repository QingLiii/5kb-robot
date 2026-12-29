"""Independent CSV consistency checks, with no simulation or controller import."""
from collections import Counter
from math import pi, degrees
from random import Random
from statistics import median
import csv
from report import check,rows,HERE,FIRST,TASKS,FACES

def verify(row):
    i=int(row['seed'])
    j=int(row['face'])
    assert j==Random(763811+i//6).sample(range(6),6)[i%6]
    r=Random(i)
    r.random();r.random()
    assert abs(degrees(r.uniform(-pi,pi))-float(row['yaw']))<.00001
    if row['error']:
        assert row['ok']=='0'
        return
    gate=(float(row['held_ms'])>=600 and 85<=float(row['spin_deg'])<=95 and
          float(row['tilt_deg'])<=5 and float(row['end_score'])<=5 and
          row['hits']==row['clips']=='0' and row['released']==row['safe']==row['stable']=='1')
    assert gate==bool(int(row['ok'])),(i,'gate mismatch')
    if gate:
        assert abs(float(row['final_deg'])-90)<=5 and float(row['peak_mm'])>=80

if __name__=='__main__':
    check()
    data=rows(HERE/'results','cube')
    for row in data:verify(row)
    for i in range(0,len(data),6):
        assert sorted(int(r['face']) for r in data[i:i+6])==list(range(6))
    byface=[]
    for j,name in enumerate(FACES):
        subset=[r for r in data if int(r['face'])==j]
        good=[r for r in subset if int(r['ok'])]
        assert len(subset)==1000
        yaw=[float(r['yaw']) for r in subset]
        counts=[sum(a<=q<a+45 for q in yaw) for a in range(-180,180,45)]
        print(name,len(good),'/',len(subset),'yaw',min(yaw),max(yaw),'bins',counts,
              'frames',dict(Counter(r['frames'] for r in subset)))
        byface.append([name,len(good),len(subset),min(yaw),max(yaw),*counts])
    with (HERE/'results'/'bins.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow(['face','passed','n','min_yaw','max_yaw',*[f'{s} to {s+45}' for s in range(-180,180,45)]])
        w.writerows(byface)
    print('cube total',sum(int(r['ok']) for r in data),'/',len(data))
    for k in ('held_ms','entry_deg','spin_deg','tilt_deg','final_deg','end_score'):
        values=[float(r[k]) for r in data if int(r['ok'])]
        print(k,'min / median / max',min(values),median(values),max(values))
    for task,size in [('marker',320),('buds',80)]:
        with (HERE/'results'/('edge-'+task+'.csv')).open() as f:
            dev=list(csv.DictReader(f))
            assert len(dev)==size
            print(task,'edge development',sum(int(r['ok']) for r in dev),'/',len(dev))
        data=rows(HERE/'results',task)
        coords=[[],[],[],[]]
        counts=[Counter(),Counter()]
        for r in data:
            seed=int(r['seed'])
            u=Random(8730211+seed).uniform
            centers=[(s*u(100,300),u(195,315)) for s in (-1,1)] if task=='marker' else [(u(-75,75),u(50,130))]
            if r['error']:
                assert r['ok']=='0'
                continue
            if task=='buds':
                assert (r['x0'],r['y0'])==(r['x1'],r['y1'])
            for i,(x,y) in enumerate(centers):
                assert abs(x-float(r[f'x{i}']))<.00001 and abs(y-float(r[f'y{i}']))<.00001
                coords[2*i].append(x);coords[2*i+1].append(y)
                col=(abs(x)-100)/50 if task=='marker' else (x+75)/37.5
                line=(y-195)/30 if task=='marker' else (y-50)/20
                counts[i][int(line)*4+int(col)]+=1
            common=(r['hits']==r['clips']=='0' and r['released']==r['safe']==r['stable']=='1')
            if task=='marker':
                good=(float(r['min_lift'])>=140 and float(r['vertical'])>=.99026 and float(r['tilt_deg'])<=12 and
                      float(r['xy_mm'])<=17 and float(r['height_mm'])<=3)
            else:
                good=(float(r['min_lift'])>55 and float(r['xy_mm'])<8 and float(r['height_mm'])<2 and
                      float(r['rotation_deg'])<12 and r['early']=='0' and float(r['contact_ms'])>=20 and
                      float(r['lid_deg'])<3 and float(r['max_deg'])<113 and float(r['min_deg'])>-3)
            assert bool(int(r['ok']))==(common and good),seed
        for i in range(2 if task=='marker' else 1):
            x,y=coords[2*i:2*i+2]
            print(task,i,'xy limits',[round(z,3) for z in (min(x),max(x),min(y),max(y))],
                  'occupied bins',len(counts[i]),'of 16, minimum count',min(counts[i].values()))
