"""Plot all scored target positions directly from the two CSV files."""
from report import rows,HERE

def text(x,y,label,size=16,color='#324b5b',anchor='middle',weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{label}</text>'
def pt(x,y):
    return (630+1.8*x,756-1.8*y)
def plot():
    data=HERE/'results'
    markers=rows(data,'marker')
    buds=rows(data,'buds')
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1260" height="864" viewBox="0 0 1260 864">',
         '<title>随机目标在桌面上的实际位置（毫米）</title>',
         '<rect width="1260" height="864" fill="#fcfcfa"/>',
         '<g font-family="PingFang SC, Noto Sans CJK SC, sans-serif">',
         text(56,54,'随机目标在桌面上的实际位置',31,'#102632','start',650),
         text(56,91,'每个区域 1,000 局。两只笔杯独立抽样。红色圆圈标出未通过的试验。',19,'#435861','start'),
         text(1210,91,'单位  mm',17,'#435861','end')]
    add=out.append
    for y in range(0,351,50):
        Y=pt(0,y)[1]
        add(f'<path d="M90 {Y} H1170" stroke="#d7dfe1"/>')
        add(text(74,Y+6,y,16,anchor='end'))
    for x in range(-300,301,50):
        X=pt(x,0)[0]
        add(f'<path d="M{X} 126 V756" stroke="#d7dfe1"/>')
        add(text(X,785,x))
    add(text(630,832,'桌面 X',18))
    add(text(30,446,'Y',18))
    failures=[]
    for batch,i,label,color,lo,hi,a,b in (
        (markers,0,'左杯','#245ec5',-300,-100,195,315),
        (markers,1,'右杯','#ac5a16',100,300,195,315),
        (buds,0,'耳机盒','#007967',-75,75,50,130)):
        x,y=pt(lo,b)
        add(f'<rect x="{x}" y="{y}" width="{1.8*(hi-lo)}" height="{1.8*(b-a)}" stroke="{color}" fill="#ffffff"/>')
        k=sum(int(r['ok']) for r in batch)
        add(text(pt((lo+hi)/2,0)[0],y-17,f'{label}    {k:,} / 1,000',20,color,weight=600))
        for r in batch:
            X,Y=pt(float(r[f'x{i}']),float(r[f'y{i}']))
            add(f'<circle cx="{X:.2f}" cy="{Y:.2f}" r="2.15" fill="{color}" opacity=".68"/>')
            if not int(r['ok']):failures.append((X,Y,r['seed']))
    for X,Y,seed in failures:
        add(f'<circle cx="{X:.2f}" cy="{Y:.2f}" r="11" fill="#fff" stroke="#b52d36" stroke-width="3"/><circle cx="{X:.2f}" cy="{Y:.2f}" r="4" fill="#b52d36"/>')
        add(f'<path d="M{X-11} {Y} h-36" stroke="#b52d36" stroke-width="2"/>')
        add(text(X-55,Y+5,f'#{seed}',17,'#b52d36','end',600))
    add('</g></svg>')
    (data/'coverage.svg').write_text('\n'.join(out))
if __name__=='__main__':plot()
