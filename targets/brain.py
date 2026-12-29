from math import *;import cv2 as c,numpy as n;P=pi/2;A=n.array
def T(I):
 p=max(c.findContours(c.inRange(I,(122,137,153),(151,170,186)),0,1)[0],key=c.contourArea)[:,0].astype('f');q=p[(p@A([[-1,1,1,-1],[-1,-1,1,1]])).argmax(0)];L=[]
 for a,b in zip(q,n.roll(q,-1,0)):x,y=b-a;w,z,i,j=c.fitLine(p[abs((p-a)@[y,-x])<3*hypot(x,y)],2,0,.01,.01).ravel();L.append([z,-w,w*j-z*i-.5*n.sign(x*w+y*z)])
 q=n.cross(n.roll(L,1,0),L);K=A([[2000,0,639.5],[0,2000,419.5],[0,0,1.]])
 _,r,t=c.solvePnP(A([[x,y,0.]for y in(-420,420)for x in(610,-610)]),(q[:,:2]/q[:,2:])[[0,1,3,2]],K,None);x,y,z=(K@c.Rodrigues(r)[0]).T
 return lambda h,b=50:c.warpPerspective(I,A([x,-y,K@t[:,0]+h*z-400*x+b*y]).T,(800,250),flags=16)
def M(I,i):return c.inRange(I,*[((0,45,155),(75,145,255)),((0,127,65),(60,255,200)),((170,0,0),(255,90,115)),((170,95,0),(255,220,60))][i])
def F(s,x,y,z,a,g,t):
 x-=200*s;y+=255;r=hypot(x,y);j=atan2(y,x)-asin(1.41652/r);r-=218*sin(t);h=z+218*cos(t)-123;l=285.029572;m=251.713759;u=acos((r*r+h*h-l*l-m*m)/(2*l*m));b=atan2(r,h)-atan2(m*sin(u),l+m*cos(u));d=u-1.483345
 g/=-1e3;return [j,b,d,0,P-b-d-t,a-j+P,g,g]
def R(m):(x,y),(w,h),a=c.minAreaRect(c.findNonZero(m));return x,y,(radians(90*(w>h)-a)+P)%pi-P
def U(m,k):v,u=n.where(m);x=u.mean();y=v.mean();return x,y,n.angle(((3-k)*(u-x+1j*(y-v))**k).sum())/k
def G(s):
 H=200*s;p=A([H,-165,68,0,37,0]);Q=[]
 def D(x,y,a,*l):
  nonlocal p
  for k,z,g,*v in l:
   Y,t=v+[y,0][len(v):];q=A([x,Y,z,a,g,t])
   for u in n.arange(1,k+1)/k:Q.append(F(s,*(p+(q-p)*u*u*(3-2*u))))
   p=q
 W=lambda k:D(H,-165,0,(k,68,37));yield F(s,*p)
 f=yield
 I=f(24)
 if not M(I[:,480:],2).any():
  while 1:
   B=f(60.3,120);V=B[:,140:450];v,u=n.where((V>[168,163,180]).any(2));x,y,a=U(abs(V*1.-V[round(v.mean()),round(u.mean())]).max(2)<8,4);x+=140
   C=lambda I,x,y:n.searchsorted([6,21,55,95,144],c.cvtColor(I,41)[round(y),round(x),0]);j=C(B,x,y);l=C(f(30,120),x-30*sin(a),y-30*cos(a))
   a=(a+P*int('002103002301000000312000310200132000'[6*j+l])+pi)%(2*pi)-pi;r=j==4
   if s<0:b=-copysign(P,a)if r else -pi*(a>2);z=30+3*r;D(x-400-13*r*cos(a),120-y-13*r*sin(a),b+a,(38,84,37),(15,z,37),(9,z,24),(15,87,24))
   if r:break
   if s<0:D(-200,75,b,(53,110,24,75,.4),(28,95,24,75,1.13),(20,42,24,75,1.13),(10,42,37,75,1.13),(18,95,37,75,1.13));W(45)
   else:W(251)
   yield from Q;Q=[]
   f=yield
  if s<0:D(-18,-45,b,(45,100,24),(96,100,24),(25,33,24),(9,33,37),(18,85,37))
  else:W(77);D(213,-30,P,(46,101,37),(18,48,37),(9,48,24));D(213,-30,0,(45,48,24),(9,48,37),(24,101,37))
 elif not M(I,1).any():
  i=s+1;e=c.countNonZero(M(I,0))<1200;x,y,a=R(M(f(20-e,90),i))
  if e:
   B=f(0,165)[:,250:550,0]
   v,u=n.where((B>60)&(B<99))
   Y=134-v.min();u=u[v<v.min()+16]
   X=(u.min()+u.max())/2-150+s*30
   if i:W(125)
   D(x-400,94-y,a,(28,60,37),(12,14,37),(9,14,4),(17,75,4))
   D(X,Y,0,(28,75,4,Y+4,.13),(13,47,4,Y+4,.06),(10,47,37,Y+4,.06),(10,76,37,Y+4,.13))
   if i:D(X,Y,0,(13,121,6,Y+4,.21),(22,121,6,Y+90,.34),(12,73,6,Y+90,.25),(32,70,6,Y+10,.12),(9,55,6,Y-15,.1),(12,82,37,Y-15,.12))
   else:W(26)
  else:
   D(x-400-22*sin(a),90-y+22*cos(a),a,(32,61,37),(16,14,37),(10,14,5),(21,82,5))
   B=f(78,355)[:200,H+200:H+600,0]
   v,u=n.where((B>50)&(B<67))
   X=u.mean()+H-200;Y=357-v.mean()
   D(X,Y,atan2(H-X,Y+255),(40,177,5,68,.84),(30,190,5,Y,1.52),(25,106,5,Y,1.46),(12,106,37,Y,1.46),(20,165,37,Y,1.46))
 else:
  for i in(0,1)if s<0 else(3,2):
   B=I
   while 1:
    m=M(B,i)
    if i:x,y,a=R(m)
    else:x,y,a=U(m,2);a=(a-1.43+P)%pi-P
    b=[17.3,0,12,-11][i];X=x-400-b*sin(a),50-y+b*cos(a),a
    for k,z in (33 if B is I else 26,66),(9,41):
     D(*X,(k,z,37));yield from Q;Q=[]
     if (M((yield)(24),i)>c.dilate(m,n.ones((5,5),'B'))).sum()>6:break
    else:break
    D(*X,(6,68,37));W(18);yield from Q;Q=[];B=(yield)(24)
   D(*X,(5,16,37),(8,16,18),(15,65,18));D(i*160-240,119 if not i else 100+b,0,(35,65,18),(16,17,18),(9,17,37),(14,66,37))
  W(24)
 yield from Q
 while 1:yield F(s,*p)
class Policy:
 def __init__(s):s.g=G(-1),G(1);s.previous=A(sum(map(next,s.g),[]));s.q=[*map(next,s.g)]
 def need(s):return None in s.q
 def command(s,I):
  if s.need():f=T(I)
  a=sum((q or g.send(f)for q,g in zip(s.q,s.g)),[]);s.q=[*map(next,s.g)];r=n.linspace(s.previous,a,6)[1:];s.previous=a;return r
