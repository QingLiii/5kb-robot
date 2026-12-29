"""Independent tabletop benchmark. SI units. Visual meshes from soulde/Piper_mujoco."""
import copy
import math
from pathlib import Path
import xml.etree.ElementTree as ET
import mujoco as mj

HERE = Path(__file__).resolve().parent
BASES = [(-.20,-.255),(.20,-.255)]
GOALS = [(-.24,.10),(-.08,.10),(.08,.10),(.24,.10)]
NAMES = 'JEPA'
COLORS=['.08 .39 .86 1','.02 .70 .48 1','.94 .18 .22 1','1 .61 .025 1']
# Visible solid strokes: x, y, width, length in mm. Local origin at the centre of the letter.
BARS=[
 [(0,24,48,12),(8,0,12,36),(5,-23,17,14),(-9,-24,12,12),(-18,-17,12,16)],
 [(-18,0,12,60),(6,24,36,12),(6,0,36,12),(6,-24,36,12)],
 [(-18,0,12,60),(5,24,34,12),(18,12,12,12),(6,0,36,12)],
 [(-18,-10,12,40),(18,-10,12,40),(0,-4,24,11),(-13,15,12,11),(13,15,12,11),(0,24,26,12)]]
def vec(values):
    return ' '.join(map(str,values))
def element(parent,tag,**kwargs):
    return ET.SubElement(parent,tag,{k:str(v) for k,v in kwargs.items()})

def make():
    src=ET.parse(HERE/'assets/robot.xml').getroot()
    m=ET.Element('mujoco',model='Small policies / 01')
    element(m,'compiler',angle='radian',meshdir=HERE/'assets')
    element(m,'option',timestep='.004',integrator='implicitfast',cone='elliptic',
            impratio=30,iterations=15,tolerance='1e-8')
    visual=element(m,'visual')
    element(visual,'global',offwidth=1280,offheight=920)
    element(visual,'quality',shadowsize=2048,offsamples=4)
    element(visual,'headlight',ambient='.48 .48 .48',diffuse='.28 .28 .28',specular='.2 .2 .2')
    asset=copy.deepcopy(src.find('asset'));m.append(asset)
    world=element(m,'worldbody')
    element(world,'light',pos='-.35 -.45 1.6',dir='.18 .28 -1',diffuse='.41 .41 .41',castshadow='true')
    element(world,'geom',type='box',name='desk',size='.61 .42 .02',pos='0 0 -.02',
            rgba='.58 .62 .67 1',contype=1,conaffinity=14,friction='.6',solref='.009 1')
    actuator=element(m,'actuator')
    for side,base in enumerate(BASES):
        root=copy.deepcopy(src.find('worldbody/body'))
        root.set('pos',vec([*base,0]))
        for e in root.iter():
            if 'name' in e.attrib:
                e.set('name',f'r{side}_'+e.get('name'))
            if e.tag=='geom':
                e.attrib.update(contype='0',conaffinity='0',group='1')
            if e.tag=='body':
                e.set('gravcomp','1')
        for i,j in enumerate(root.iter('joint')):
            j.set('frictionloss','0')
            kp,kv,arm,force=[(1800,29,.035,65),(2400,36,.05,65),(1700,20,.025,45),
                             (420,4,.004,18),(420,4,.004,18),(260,2.1,.002,12),
                             (900,7,.012,12),(900,7,.012,12)][i]
            j.set('armature',str(arm))
            element(actuator,'position',joint=j.get('name'),kp=kp,kv=kv,
                    ctrlrange=j.get('range'),forcerange=vec([-force,force]))
        # Rigid collision proxies on the physical links. Bit 2: arm, bit 4: blocks.
        for i,body in enumerate(root.iter('body')):
            def proxy(**k):
                return element(body,'geom',group=3,contype=(2 if side==0 else 8),conaffinity=((8 if side==0 else 2)+(4 if i<2 else 5)),
                              rgba='0 0 0 0',**k)
            if i in (7,8):
                proxy(type='box',size='.015 .013 .0045',pos=vec([0,-.008 if i==7 else .008,-.0045]),
                      condim=4,friction='1.6 .012 .0001',solref='.008 1',priority=2,
                      name=f'pad{side}_{i}')
                proxy(type='box',size='.018 .022 .010',pos=vec([0,-.048 if i==7 else .048,-.012]))
            elif i==6:
                proxy(type='box',size='.070 .026 .033',pos='0 0 .033')
            elif i in (1,2,3,4,5):
                child=body.find('body')
                proxy(type='capsule',size=(.033 if i<4 else .028),fromto='0 0 0 '+child.get('pos'))
        world.append(root)
    for k,(x,y) in enumerate(GOALS):
        for dx,dy,w,h in BARS[k]:
            element(world,'geom',type='box',size=vec([w*.0005,h*.0005,.0001]),
                    pos=vec([x+dx*.001,y+dy*.001,.0001]),contype=0,conaffinity=0,rgba='.52 .56 .61 1')
        body=element(world,'body',name=NAMES[k],pos=vec([x,y,.013]))
        element(body,'freejoint')
        for dx,dy,w,h in BARS[k]:
            element(body,'geom',type='box',size=vec([w*.0005,h*.0005,.012]),
                    pos=vec([dx*.001,dy*.001,0]),density=790,contype=4,conaffinity=15,
                    friction='.6 .003 .0001',rgba=COLORS[k],solref='.008 1')
    return mj.MjModel.from_xml_string(ET.tostring(m,encoding='unicode'))
