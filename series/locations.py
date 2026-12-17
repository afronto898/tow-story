"""World layout in studs. Neighbouring locations can be visited by route()."""
from collections import deque

LINKS={'street':['home','school','warehouse','market'],'home':['bedroom','kitchen','bathroom']}
def route(a,b):
    q=deque([[a]]);seen={a}
    while q:
        path=q.popleft();x=path[-1]
        if x==b:return path
        for n in LINKS.get(x,[])+[k for k,v in LINKS.items() if x in v]:
            if n not in seen:seen.add(n);q.append(path+[n])
    raise ValueError((a,b))

def stock(side,row,slot):
    return ('ef573a','ffd34c','36bea7','884aaf','f79520','3987d0')[(row*7+slot+side)%6]

def shelves(g):
    B=g.box
    for side in [-1,1]:
        x=side*5.38
        B(g.I,x,3,-.5,.3,6.2,11,'254053')
        for row in range(5):
            h=.34+1.21*row
            B(g.I,x-side*.76,h,-.5,1.62,.15,11,'dee6dd')
            B(g.I,x-side*1.57,h,-.5,.11,.19,11,'ff9955')
            for slot in range(13):
                z=slot*.81-5.45
                color=stock(side,row,slot//2)
                B(g.I,x-side*1.04,h+.53,z,.62,.91,.73,color)
                B(g.I,x-side*1.36,h+.61,z,.04,.27,.51,'fff4b7')
        B(g.I,x-side*.81,6.06,-.5,1.72,.26,11,'11cbb5')

def market(g,opening=0):
    B=g.box;I=g.I
    B(I,0,-.11,0,26,.2,27,'71939b')
    for j in range(-4,5):
        B(I,j*2,0,0,.025,.015,25,'324456')
        B(I,0,0,j*2,20,.015,.025,'324456')
    B(I,0,8.6,0,22,.24,25,'234051')
    for j in [-5,-1,3,7]:
        B(I,0,8.38,j,6,.16,.46,'fffbd6')
    for s in (-1,1):
        B(I,s*7,4,-7,7.6,8,.34,'197871')
        B(I,s*3.36,3.7,-6.94,.33,7.4,.47,'0c283a')
        x=s*(1.62+3.1*opening)
        for y in [.23,3.1,6.94]:
            B(I,x,y,-6.92,3.24,.2,.18,'e8e9d8')
        B(I,x-s*1.53,3.6,-6.92,.13,6.88,.17,'b0cad2')
        B(I,x-s*1.2,3.22,-6.68,.12,1.42,.22,'ffcd49')
    B(I,0,7.62,-7,14,.96,.53,'df4338')
    B(I,0,7.91,-6.7,14,.17,.12,'ffc14a')
    B(I,0,4,-24,80,30,1,'193145')
    shelves(g)

def counter(g,pulse):
    B=g.box;I=g.I
    B(I,0,1.35,0,6,2.7,1.7,'147468')
    B(I,0,2.8,0,6.3,.22,2,'eff5d9')
    B(I,0,3.62,0,2.7,1.4,1,'243142')
    B(I,0,3.65,.53,2.5,1.2,.1,'495460')
    for k in range(7):B(I,-1+k*.19,3.64,.61,.1,.95,.1,'131725')
    B(I,.67,3.92,.63,.83,.32,.08,'fcad32' if pulse else '443739')
    for x in [.4,.93]:g.orb(I,x,3.4,.72,.35,.35,.28,'16192a')
    B(I,-1,5.1,0,.052,2.1,.07,'abbddd',.32)

def tin(g,x,z,angle):
    m=g.T(x,.345,z)@g.R(0,angle)
    for sign in [-1,1]:
        g.box(m,sign*.49,0,0,.12,.68,.68,'bcc9cb')
    for k in range(6):
        g.box(m@g.R(0,k*.5236),0,0,0,.95,.68,.18,'f14328')
        g.box(m@g.R(0,k*.5236),.16,0,0,.24,.71,.18,'ffe6a9')

def room(g,name):
    g.home()
    for s in [-1,1]:
        g.box(g.I,4*s,1.35,-2,3.6,2.7,3,'277986')
        g.box(g.I,4*s,2.79,-2,3.82,.22,3.2,'f5eeda')
        if name=='kitchen':
            for x in [3.35,4.55]:
                g.orb(g.I,x*s,2.95,-1.65,1,.11,1,'273444')
            g.box(g.I,4*s,6,-3,3.6,2.6,1.23,'c17741')
        else:
            g.orb(g.I,4*s,3,-1.9,2.37,.46,1.8,'cef6ff')
            g.box(g.I,4*s,5.6,-3.74,3.25,3,.24,'97cbd8')
            g.box(g.I,4*s,3.48,-2.96,.17,1,.19,'b6bac2')
