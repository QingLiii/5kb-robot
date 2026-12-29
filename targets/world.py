"""Independent tabletop benchmark. SI units. Visual meshes from soulde/Piper_mujoco."""
import copy
import math
from pathlib import Path
import xml.etree.ElementTree as ET
import mujoco as mj

HERE = Path(__file__).resolve().parents[1]
BASES = [(-.20,-.255),(.20,-.255)]
GOALS = [(-.24,.10),(-.08,.10),(.08,.10),(.24,.10)]
from scene import NAMES,COLORS
def vec(values):
    return ' '.join(map(str,values))
def element(parent,tag,**kwargs):
    return ET.SubElement(parent,tag,{k:str(v) for k,v in kwargs.items()})

def base():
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
    return m,world
def box(parent,xyz,half,color,**kw):
    return element(parent,'geom',type='box',pos=vec(xyz),size=vec(half),rgba=color,**kw)

MOV=dict(contype=4,conaffinity=11,friction='.65 .003 .0001',solref='.008 1')
STATIC=dict(contype=1,conaffinity=14,friction='.5 .003 .0001',solref='.008 1')
DEC=dict(contype=0,conaffinity=0,mass=0)
DARK='.035 .045 .07 1'
WHITE='.96 .96 .96 1'

def cube(m,w):
    # A vertical mount for arm 2. Its local z axis is world +x.
    w.findall('body')[1].set('pos','-.026 -.27 .11')
    w.findall('body')[1].set('quat','1 0 1 0')
    block=element(w,'body',name='object')
    element(block,'freejoint')
    ring=element(block,'body',name='slice',pos='.02 0 0')
    element(ring,'joint',name='spin',type='hinge',axis='1 0 0',damping=.001,frictionloss=.002)
    # One unlocked outer layer. Sticker colours have no collision volume.
    box(block,(-.01,0,0),(.0199,.03,.03),DARK,mass=.046,**MOV)
    box(ring,(0,0,0),(.0099,.03,.03),DARK,mass=.023,**MOV)
    for axis in range(3):
        for sign in (-1,1):
            color=[WHITE,'1 .45 .02 1',COLORS[1],COLORS[2],'.86 .82 .05 1',COLORS[0]][2*axis+(sign>0)]
            for i in range(-1,2):
                for j in range(-1,2):
                    center=[.020*i,.020*j]
                    center.insert(axis,.0301*sign)
                    half=[.0094,.0094]
                    half.insert(axis,.0002)
                    layer=center[0]>.01
                    if layer:center[0]-=.02
                    box(ring if layer else block,center,half,color,**DEC)

def model(task):
    m,w=base()
    globals()[task](m,w)
    return mj.MjModel.from_xml_string(ET.tostring(m,encoding='unicode'))

def marker(m,w):
    # 140 mm octagonal barrel. Both ends have a short white trim.
    vertices=[v for j in range(8) for y in (-.07,.07)
              for v in (.010824*math.cos((j+.5)*math.pi/4),y,.010824*math.sin((j+.5)*math.pi/4))]
    element(m.find("asset"),'mesh',name='barrel',vertex=vec(vertices))
    for s in (-1,1):
        holder=element(w,'body',name='cupL' if s<0 else 'cupR',mocap='true')
        box(holder,(0,0,.002),(.027,.027,.002),DARK,contype=1,conaffinity=14,
            priority=1,condim=6,friction='.8 .003 .002',solref='.012 1')
        for a in (-1,1):
            box(holder,(.030*a,0,.039),(.003,.033,.039),'.24 .28 .36 1',**STATIC)
            box(holder,(0,.030*a,.039),(.027,.003,.039),'.24 .28 .36 1',**STATIC)
        body=element(w,'body',name='left' if s<0 else 'right')
        element(body,'freejoint')
        color=COLORS[0 if s<0 else 2]
        element(body,'geom',type='mesh',mesh='barrel',rgba=color,mass=.020,**MOV)
        for a in (-1,1):
            element(body,'geom',type='cylinder',size='.01085 .005',pos=vec([0,.064*a,0]),
                    euler='1.570796 0 0',rgba=WHITE,**DEC)

def buds(m,w):
    # A pair of stemmed earbuds, a fixed two-bay cradle, one passive lid.
    for i,s in enumerate((-1,1)):
        b=element(w,'body',name=['left','right'][i])
        element(b,'freejoint')
        color=COLORS[i*2]
        box(b,(0,.004,0),(.010,.011,.009),color,mass=.005,**MOV)
        box(b,(0,-.011,-.002),(.005,.007,.007),color,mass=.002,**MOV)
        element(b,'geom',type='ellipsoid',pos='0 .004 .005',size='.0102 .0112 .005',rgba=color,**DEC)
        element(b,'geom',type='sphere',pos='0 .007 .009',size='.003',rgba=DARK,**DEC)
    root=w
    w=element(root,'body',name='case',mocap='true')
    shell='.74 .78 .84 1'
    box(w,(0,0,.002),(.060,.030,.002),DARK,**STATIC)
    for s in (-1,1):
        box(w,(.057*s,0,.015),(.003,.03,.015),shell,**STATIC)
        box(w,(0,.027*s,.015),(.054,.003,.015),shell,**STATIC)
    box(w,(0,0,.015),(.006,.024,.015),shell,**STATIC)
    mount=element(root,'body',name='hinge_mount',mocap='true')
    lid=element(mount,'body',name='lid',pos='0 .030 .034')
    element(lid,'joint',type='hinge',axis='-1 0 0',range='0 1.92',limited='true',
            damping=.0007,armature=.00001)
    box(lid,(0,-.030,0),(.060,.030,.004),shell,mass=.035,**MOV)
    for s in (-1,1):
        box(lid,(s*.03,-.03,-.004),(.019,.02,.0002),DARK,**DEC)
