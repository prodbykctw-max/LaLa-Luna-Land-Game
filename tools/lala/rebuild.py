# Lala's body, rebuilt on her own model: real proportions, every point tied to the right bone, hands with finger joints and nails.
# python3 rebuild.py IN.glb OUT.glb   IN is the model before this tool (vertex order is kept, nails are added at the end, so lala-shadow.idx stays valid)
import sys, io; from glb import *; from PIL import Image; from scipy.sparse import coo_matrix, diags
SRC,OUT=sys.argv[1:3]; opt=dict(a.split('=') for a in sys.argv[3:]); AMT=float(opt.get('amount',1))   # 0 keeps her old proportions, 1 brings her to the real ones below
g=G(SRC); p=g.j['meshes'][0]['primitives'][0]; A=p['attributes']; P=g.norm(A['POSITION']); Nn=g.norm(A['NORMAL']); UV=g.norm(A['TEXCOORD_0']); I=g.get(p['indices']).reshape(-1,3).astype(int); N0=len(P)
J=g.get(A['JOINTS_0']); W=g.norm(A['WEIGHTS_0']); sk=g.j['skins'][0]; nodes=g.j['nodes']; nm=[nodes[k]['name'].replace('mixamorig:','') for k in sk['joints']]; D0=np.zeros((N0,len(nm))); np.add.at(D0,(np.repeat(np.arange(N0),4),J.ravel()),W.ravel())
ibm=g.norm(sk['inverseBindMatrices']).reshape(-1,4,4); BM={m:np.linalg.inv(ibm[i].T) for i,m in enumerate(nm)}
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1)); lerp=lambda a,b,t:a+(b-a)*t
bv=g.j['bufferViews'][g.j['images'][0]['bufferView']]; tex=np.asarray(Image.open(io.BytesIO(bytes(g.b[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]))).convert('RGB')).astype(float); th,tw,_=tex.shape
C=tex[np.clip((UV[:,1]%1*th).astype(int),0,th-1),np.clip((UV[:,0]%1*tw).astype(int),0,tw-1)]
# welded points and their neighbours
u,inv=np.unique(P.round(5),axis=0,return_inverse=True); inv=inv.ravel(); nu=len(u); E=np.vstack([inv[I[:,[0,1]]],inv[I[:,[1,2]]],inv[I[:,[2,0]]]]); E=E[E[:,0]!=E[:,1]]; M=coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(nu,nu)).tocsr(); M.data[:]=1; M=diags(1/np.maximum(np.asarray(M.sum(1)).ravel(),1))@M
def spread(f,n,k=.5):
    a=np.zeros((nu,)+f.shape[1:]); c=np.bincount(inv,minlength=nu); np.add.at(a,inv,f); a/=c.reshape((-1,)+(1,)*(f.ndim-1))
    for _ in range(n): a=(1-k)*a+k*(M@a)
    return a[inv]
# cloth of the shorts: green, or the dark underside of the hem right beside the green
_gr=(C[:,1]>=C[:,0]*.86)&(P[:,1]>.50)&(P[:,1]<.68); CLOTH=_gr|((C.mean(1)<72)&(P[:,1]>.50)&(P[:,1]<.62)&(spread(_gr.astype(float),6,.6)>.03))
# the inside of her left thigh came with a ragged ledge in it; the right one is smooth, so the left skin takes the right's shape
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
def thigh(q,sx):
    cy=np.interp(q[:,1],[.36,.42,.5,.57],[.080,.074,.076,.070]); cz=np.interp(q[:,1],[.36,.42,.5,.57],[-.009,.002,.007,.009]); dx=q[:,0]*sx-cy; dz=q[:,2]-cz; return cy,cz,np.arctan2(dz,-dx),np.hypot(dx,dz)
sk0=(C[:,0]>60)&(C[:,1]<C[:,0]*.80)&(C[:,0]>C[:,2]*1.5)&(P[:,1]>.355)&(P[:,1]<.594)&(np.abs(P[:,0])<.2)
sel=np.where(sk0&(P[:,0]<0))[0]; _,_,a_,r_=thigh(P[sel],-1);
src=np.vstack([np.c_[a_+o_,P[sel,1]*22] for o_ in(-2*np.pi,0,2*np.pi)]); rr=np.tile(r_,3); m_=np.abs(src[:,0])<4.2; field=LinearNDInterpolator(src[m_],rr[m_])
dst=np.where(sk0&(P[:,0]>=0))[0]; cx_,cz_,a2,r2=thigh(P[dst],1); want_=field(np.c_[a2,P[dst,1]*22]); want_=np.where(np.isfinite(want_),want_,r2); k_=sm(.366,.385,P[dst,1])*sm(1.9,1.5,np.abs(a2)); _c0=CLOTH; k_=k_*sm(.10,.02,spread(_c0.astype(float),7,.6))[dst]; print('left thigh moved by',np.abs((want_-r2)*k_).max().round(4),np.abs((want_-r2)*k_).mean().round(5))
nr=r2+(want_-r2)*k_; mv=np.zeros((N0,3)); mv[dst,0]=cx_-nr*np.cos(a2)-P[dst,0]; mv[dst,2]=cz_+nr*np.sin(a2)-P[dst,2]; mv=np.where(sk0[:,None],mv,0); cn=np.bincount(inv,minlength=nu); mw=np.zeros((nu,3)); np.add.at(mw,inv,mv); mw/=np.maximum(np.bincount(inv,weights=sk0*1.,minlength=nu),1)[:,None]; P=P+mw[inv]; ledge=np.zeros(N0); ledge[dst]=k_
near_=np.zeros(N0); near_[dst]=(np.abs(want_-r2)>.0012)*(k_>.02); near_=np.minimum(spread(near_,14)*4,1); clothy=CLOTH; off_=sm(.10,.02,spread(clothy.astype(float),7,.6)); near_*=off_*sk0*(P[:,1]<.585)*(P[:,0]>0)   # the skin was folded over at the ledge: let those points slide apart along the new surface
nd_=np.where(near_>.02)[0]
for _ in range(60):
    P=P+(spread(P,1,1.)-P)*near_[:,None]; cx_,cz_,a3,r3=thigh(P[nd_],1); w3=field(np.c_[a3,P[nd_,1]*22]); w3=np.where(np.isfinite(w3),w3,r3); r4=r3+(w3-r3)*sm(1.9,1.5,np.abs(a3)); P[nd_,0]=cx_-r4*np.cos(a3); P[nd_,2]=cz_+r4*np.sin(a3)
ledge=np.maximum(ledge,near_)
# a rough shelf runs round both thighs just under the hem: iron it out along the leg (skin only, the cuff is its own shell)
shelf=sk0*sm(.515,.535,P[:,1])*sm(.592,.584,P[:,1]); shelf=np.minimum(shelf,sk0)*off_   # never the points that hold the hem
for lam in[.6,-.62]*22: P=P+(spread(P,1,1.)-P)*(lam*shelf)[:,None]
ledge=np.maximum(ledge,shelf)
# the inside of her left cuff is torn: relax just that patch
green=(C[:,1]>=C[:,0]*.92)&(C[:,0]<110)&(P[:,1]>.51)&(P[:,1]<.66); fade=(P[:,0]>0)*sm(.072,.058,P[:,0])*sm(.004,.014,P[:,0])*sm(.606,.590,P[:,1])*sm(.515,.522,P[:,1]); fade=fade*(1-sk0)
for lam in[.55,-.57]*16: P=P+(spread(P,1,1.)-P)*(lam*fade)[:,None]
ledge=np.maximum(ledge,fade)
x,y,z=P.T; ax=np.abs(x); sg=np.sign(x)
# ---- what each point is
lum=C.mean(1); chroma=(C[:,0]-C[:,2])/np.maximum(C[:,0],1); dark=(lum<62)&(y>.84)&(ax<.105); hairish=(dark&(chroma>.37)).astype(float); hair=spread(hairish,14,.6)>.5; hair|=(y>.955)&dark; hair&=~((z>-.045)&((y<.915)|((y<.945)&(ax<.072)))); hair&=y>.84
gold=(C[:,0]>120)&(C[:,2]<70)&(C[:,1]>.55*C[:,0]); ear=(ax>.045)&(ax<.10)&(y>.937)&(z>-.045)&(z<.06)&~hair; headskin=(y+.55*np.maximum(z,-.02)*(y>.93)>.972)
print('hair points',hair.sum())
# ---- 1. proportions. Real ratios: NC State anthropometry tables, women, median (shoulders 14.37, hips 13.90, upper arm 13.15, forearm and hand 17.24, hand 7.09 by 3.07 of 64.02 in)
SH=.0175*AMT; UA=.002*AMT; FA=.015*AMT; HL=1+.05*AMT; HB=1-.09*AMT
def body(Q,free):   # free: points that take part (hair and head don't)
    X,Y,Z=Q.T.copy(); a=np.abs(X); s=np.where(X<0,-1,1.)
    # shoulders out, the ribs under them following part of the way
    r=sm(.020,.082,a)*sm(.785,.885,Y)*free; d=SH*r
    # arms filled out. Girths against ANSUR II women, median (upper arm flexed 30.4 cm, forearm flexed 26.3, wrist 15.4, stature 162.6): she had 24, 22.3 and 15.7
    on=free*sm(.098,.140,a)*sm(.374,.350,a)*(Y>.80)*AMT; y0=np.interp(a,[.10,.14,.18,.22,.27,.33,.39],[.894,.891,.888,.886,.887,.887,.888]); z0=np.interp(a,[.10,.14,.18,.27,.33,.36,.39],[-.013,-.013,-.011,-.009,-.001,.003,.008]); dy=Y-y0; dz=Z-z0; rr=np.hypot(dy,dz)+1e-9; up=dy/rr; fw=dz/rr
    U=(a-.078)/.190; V=(a-.268)/.120; g_=np.interp(a,[.10,.135,.173,.211,.2395,.268,.286,.304,.328,.352,.372],[1.0,1.07,1.10,1.125,1.125,1.09,1.09,1.10,1.115,1.08,1.0])
    lob=lambda c,p: np.maximum(0,c)**p; hump=lambda t,c,w: np.exp(-((t-c)/w)**2)
    g_=g_+.085*hump(U,.52,.24)*lob(fw,2)            # biceps, in front
    g_=g_+.075*hump(U,.42,.26)*lob(-fw,2)           # triceps, behind, a little higher
    g_=g_+.070*hump(U,.20,.16)*lob(up*.8+.25*fw,2)  # the shoulder muscle running into the arm
    g_=g_+.050*hump(U,1.0,.07)*lob(-fw,4)           # the point of the elbow
    g_=g_+.080*hump(V,.24,.22)*lob(up*.75+fw*.65,2) # the outside of the forearm, high up
    g_=g_+.060*hump(V,.30,.24)*lob(-up,2)           # and the inside
    k=1+(g_-1)*on; Y=y0+dy*k; Z=z0+dz*k
    # arms the right length: stretched along their length between the joints
    armz=free*(a>.09)*(Y>.80); d=d+armz*(UA*np.clip((a-.10)/(.268-.10),0,1)+FA*np.clip((a-.268)/(.372-.268),0,1))
    X=s*(a+d)
    # hips and thighs in. Hips about the middle of the body, each leg about its own middle
    a=np.abs(X); leg=sm(.600,.545,Y); hip=sm(.725,.625,Y)*free; cx=np.interp(Y,[0,.12,.2,.3,.36,.42,.5,.57,.62],[.109,.109,.103,.092,.080,.074,.076,.070,.068]); cz=np.interp(Y,[0,.12,.3,.36,.42,.5,.57,.7],[-.02,-.025,-.031,-.009,.002,.007,.009,0])
    f=np.interp(Y,[0,.33,.375,.44,.50,.545,.60],[1,1,.980,.930,.895,.875,.875]); f=1-(1-f)*AMT; hf=1-.110*AMT*hip
    legx=cx+(a-cx)*f-.0015*AMT*sm(.36,.5,Y); X=np.where(free>0,np.sign(X)*lerp(a*hf,legx,leg),X); Z=np.where((free>0)&(Y<.62),lerp(Z,cz+(Z-cz)*(1-(1-f)*.6),leg),Z)
    return np.stack([X,Y,Z],1)
free=(~(hair|headskin|ear)).astype(float); free=np.where(y<.84,1,spread(free,3)); Q=body(P,free)
def bodyJ(q): return body(np.array([q]),np.ones(1))[0]
# joints: arms move out along their own bones
par={'LeftArm':'LeftShoulder','LeftForeArm':'LeftArm','LeftHand':'LeftForeArm'}; grow={'Arm':SH,'ForeArm':UA,'Hand':FA}; scaleT={}
Jp={m:BM[m][:3,3].copy() for m in nm}; NB={m:BM[m].copy() for m in nm}
for s in('Left','Right'):
    chain=['Shoulder','Arm','ForeArm','Hand']; pos=Jp[s+'Shoulder'].copy(); prev=Jp[s+'Shoulder'].copy()
    for a,b in zip(chain,chain[1:]): v=Jp[s+b]-prev; L=np.linalg.norm(v); prev=Jp[s+b].copy(); k=(L+grow[b])/L; scaleT[s+b]=k; pos=pos+v*k; NB[s+b][:3,3]=pos
# joints in the middle of the limb they bend. As delivered: hip joints twice as far apart as a person's, elbows 2 cm high, ankles 3.5 cm forward, right shoulder lower back than the left
el_=.268+SH+UA; JNT={'Arm':(.078+SH,.900,-.017),'ForeArm':(el_,.888,-.009),'Hand':(.390+SH+UA+FA,.888,.009),'UpLeg':(.070,.587,.002),'Leg':(.078,.377,-.006),'Foot':(.107,.120,-.016)}
for s in('Left','Right'):
    for b,v in JNT.items(): NB[s+b][:3,3]=np.array(v)*[1 if s=='Left' else -1,1,1]
moved={s+b for s in('Left','Right') for b in list(JNT)+['ToeBase']}
# ---- 2. the hands. Laid out on the left one; the right is its mirror image
wr0=.393; wr=wr0+SH+UA+FA; px=lambda a,b:np.array([.445+(a-450)/5000,.020+(b-300)/5000])
FING={'Index':[(393,372),(520,383),(622,391),(718,400)],'Middle':[(403,300),(545,304),(655,308),(759,312)],'Ring':[(400,228),(532,228),(634,228),(731,228)],'Pinky':[(392,166),(492,163),(576,160),(657,158)],'Thumb':[(292,372),(368,436),(446,487),(520,537)]}; FING={k:[px(*q) for q in v] for k,v in FING.items()}; names=list(FING)
hand=(ax>.386)&(y>.84); hx=ax.copy(); hz=z.copy(); H=np.where(hand)[0]; q2=np.stack([hx[H],hz[H]],1)
def near(pts,line):   # how far along (0..3, joint to joint) and how far off
    best=np.full(len(pts),9.); tt=np.zeros(len(pts)); foot=np.zeros((len(pts),2)); L=len(line)-1
    for i in range(L):
        a,b=line[i],line[i+1]; v=b-a; t=(pts-a)@v/(v@v); tc=np.clip(t,0 if i else -9,1 if i<L-1 else 1); f=a+tc[:,None]*v; d=np.linalg.norm(pts-f,axis=1); m=d<best-1e-9; best[m]=d[m]; tt[m]=i+tc[m]; foot[m]=f[m]
    return tt,best,foot
info={k:near(q2,FING[k]) for k in names}; dist=np.stack([np.where(info[k][0]<0,9,info[k][1]) for k in names],1); four=np.array([info[k][1] for k in names[:4]]).T
webx=np.array([px(470,0)[0]]*4); isthumb=(info['Thumb'][0]>-.05)&(info['Thumb'][1]<.0145)&(q2[:,1]>px(0,378)[1]+.10*(q2[:,0]-px(400,0)[0]))&(q2[:,0]<px(545,0)[0])&((q2[:,0]<px(400,0)[0])|(q2[:,1]>px(0,404)[1]))
which=np.where(isthumb,4,four.argmin(1)); T=np.array([info[names[w]][0][i] for i,w in enumerate(which)]); Fo=np.array([info[names[w]][2][i] for i,w in enumerate(which)])
yc=np.interp(q2[:,0],[.39,.42,.44,.46,.475,.49,.505],[.888,.884,.884,.883,.885,.886,.888]); thy=np.interp(T,[0,1,2,3],[.879,.876,.876,.878]); yc=np.where(which==4,thy,yc)
yy=P[H,1].copy(); on=np.where(which==4,sm(.55,1.1,T),sm(.25,.62,T))     # 0 in the palm, 1 on the finger itself
wid=np.interp(T,[0,.45,.85,1.0,1.15,1.6,2.0,2.2,2.75,3.0],[1,.93,.905,.945,.90,.85,.875,.83,.76,.74]); wid=np.where(which==4,np.interp(T,[0,.8,1,1.2,1.8,2.0,2.3,2.8,3],[1,.99,1.0,.95,.93,.96,.92,.83,.80]),wid); wid=lerp(1,wid,on)
off=q2-Fo; nq=Fo+off*wid[:,None]; ny=yc+(yy-yc)*lerp(1,wid**.6,on)
# knuckles, and the hollows between them
if True:
    top=sm(0,.006,yy-yc)
    for k in names[:4]:
        b=FING[k][0]+np.array([.004,0]); r=np.linalg.norm((q2-b)/np.array([.0062,.0048]),axis=1); ny+=top*.0016*np.exp(-r**2)
        for jn,amp in((1,.0006),(2,.0004)): c=FING[k][jn]; r=np.linalg.norm((q2-c)/np.array([.0038,.006]),axis=1); ny+=top*amp*np.exp(-r**2)
    for a,b in zip(names[:4],names[1:4]): m=(FING[a][0]+FING[b][0])/2+np.array([.005,0]); r=np.linalg.norm((q2-m)/np.array([.007,.0030]),axis=1); ny-=top*.0011*np.exp(-r**2)
# palm a little narrower, the whole hand a little longer, measured from the wrist
mid=.019; pw=sm(wr0,.425,nq[:,0]); nz=mid+(nq[:,1]-mid)*lerp(1,HB,pw); nx=wr0+(nq[:,0]-wr0)*np.where(nq[:,0]>wr0,HL,1); g_=sm(.386,.394,q2[:,0])
def hmap(q): return np.array([wr0+(q[0]-wr0)*HL+SH+UA+FA, mid+(q[1]-mid)*lerp(1,HB,float(sm(wr0,.425,q[0])))])
Q[H,0]=np.sign(x[H])*lerp(np.abs(Q[H,0]),nx+SH+UA+FA,g_); Q[H,2]=lerp(Q[H,2],nz,g_); Q[H,1]=lerp(Q[H,1],ny,g_)
# fill the little pits the conversion left in the fingers
hm=np.zeros(N0); hm[H]=sm(.402,.412,q2[:,0]); hm=spread(hm,1); q=Q.copy()
for lam in[.55,-.57]*9: q=q+(spread(q,1,1.)-q)*(lam*hm)[:,None]
Q=q
FJ={k:[hmap(v) for v in FING[k]] for k in names}; YJ={'Thumb':[.880,.876,.876,.878]}; 
for k in names[:4]: YJ[k]=[float(np.interp(v[0],[.39,.42,.44,.46,.475,.49,.505],[.888,.884,.884,.883,.885,.886,.888])) for v in FING[k]]
# ---- 3. every point tied to the bones it really belongs to
new=[s+k+str(i) for s in('Left','Right') for k in names for i in(1,2,3)]; allb=nm+['F_'+n for n in new]; ix={b:i for i,b in enumerate(allb)}; Wn=np.zeros((N0,len(allb)))
leg=y<.735; Wn[:,:len(nm)]=D0                                   # below the ribs: the legs and hips as they were rebuilt before
X,Y,Z=x,y,z; tors=np.zeros((N0,5)); s1=sm(.605,.665,Y); s2=sm(.700,.775,Y); s3=sm(.785,.858,Y); nk=sm(.898,.930,Y+.10*np.abs(Z+.01))*sm(.060,.034,ax); hd=sm(.938,.978,Y+.50*np.maximum(Z,-.03))
tors=np.stack([1-s1,s1*(1-s2),s2*(1-s3),s3*(1-nk),nk*(1-hd),nk*hd],1)
low=(ax+.42*(Y-.90)*-1); armw=sm(-.034,.030,ax-.0835-.30*np.minimum(Y-.895,0))*sm(.842,.866,Y+.35*np.maximum(ax-.092,0)); armw=np.maximum(armw,(ax>.125)&(Y>.80)); clav=sm(.016,.070,ax)*sm(.845,.910,Y)*.75
el=sm(.243,.293,ax); hnd=sm(.3925,.4035,ax)
U=np.zeros_like(Wn); core=['Hips','Spine','Spine1','Spine2','Neck','Head']
for i,b in enumerate(core): U[:,ix[b]]=tors[:,i]*(1-armw)*(1-np.where(i<4,clav,0))
for s,t in(('Left',x>=0),('Right',x<0)): U[:,ix[s+'Shoulder']]+=t*(1-armw)*clav*tors[:,:4].sum(1); U[:,ix[s+'Arm']]+=t*armw*(1-el); U[:,ix[s+'ForeArm']]+=t*armw*el*(1-hnd); U[:,ix[s+'Hand']]+=t*armw*hnd
full=np.zeros(len(allb)); full[ix['Head']]=1; hl=sm(.955,.875,Y)*.35; HW=np.zeros((N0,len(allb))); HW[:,ix['Head']]=1-hl; HW[:,ix['Neck']]=hl
top=headskin|ear; U=np.where(top[:,None],full,U); U=np.where(hair[:,None],HW,U); mix=np.where((ax>.13)&(Y>.8),1,sm(.690,.755,Y))[:,None]; old=Wn.copy(); Wn=old*(1-mix)+U*mix
soft=spread(Wn,3,.5); rigid=(top|hair)[:,None]; band=((Y>.80)&(ax<.36))[:,None]; Wn=np.where(band&~rigid,soft,Wn)
# fingers
for j,i in enumerate(H):
    if ax[i]<.3965: continue
    k=names[which[j]]; s='Left' if x[i]>=0 else 'Right'; t=T[j]; h=Wn[i,ix[s+'Hand']]; 
    if h<.5: continue
    a=[sm(-.16,.20,t) if k!='Thumb' else sm(-.10,.45,t), sm(.84,1.14,t), sm(1.84,2.12,t)]; a=[float(v) for v in a]
    if k=='Thumb' and not isthumb[j]: a=[0,0,0]
    Wn[i,ix[s+'Hand']]=h*(1-a[0])
    for n,v in((1,a[0]*(1-a[1])),(2,a[0]*a[1]*(1-a[2])),(3,a[0]*a[1]*a[2])): Wn[i,ix[f'F_{s}{k}{n}']]=h*v
hs=np.zeros(N0,bool); hs[H]=ax[H]>.405; soft=spread(Wn,2,.5); Wn=np.where((hs&(ax<.462))[:,None],soft,Wn)
# ---- 4. nails: ten small curved plates laid on the fingertips
want=np.array([198,126,92.]); sk_=np.linalg.norm(tex-want,axis=2); k_=np.unravel_index(np.argmin(sk_[4:-4,4:-4]),sk_[4:-4,4:-4].shape); nuv=np.array([(k_[1]+4.5)/tw,(k_[0]+4.5)/th]); print('nail colour',tex[k_[0]+4,k_[1]+4])
from scipy.spatial import cKDTree
vP=[];vN=[];vW=[];vI=[]; base=N0
for s,sx in(('Left',1),('Right',-1)):
    for k in names:
        a,b=FJ[k][2],FJ[k][3]; d=b-a; L=np.linalg.norm(d); d/=L; n2=np.array([-d[1],d[0]]); sel=H[(which==names.index(k))&(T>1.9)&(np.sign(x[H])==sx)]; pts=Q[sel]*[sx,1,1]; loc=np.stack([(pts[:,[0,2]]-a)@d,(pts[:,[0,2]]-a)@n2,pts[:,1]],1); tipL=loc[:,0].max(); lat=(np.percentile(loc[:,1],97)-np.percentile(loc[:,1],3)); cen=(np.percentile(loc[:,1],97)+np.percentile(loc[:,1],3))/2; roll=0
        up=loc[:,2]>np.median(loc[:,2])-.0002; nz_=loc[up]; nz_=nz_[(nz_[:,0]>tipL-lat*1.25)&(nz_[:,0]<tipL-lat*.03)&(np.abs(nz_[:,1]-cen)<lat*.42)]; bas=lambda l,c:np.stack([np.ones_like(l),(l-tipL)/lat,((l-tipL)/lat)**2,(c-cen)/lat,((c-cen)/lat)**2,((l-tipL)/lat)**3,((c-cen)/lat)**4],-1); cf=np.linalg.lstsq(bas(nz_[:,0],nz_[:,1]),nz_[:,2],rcond=None)[0]; res=np.quantile(nz_[:,2]-bas(nz_[:,0],nz_[:,1])@cf,.95); cap=lambda l,c:float(bas(np.array(l),np.array(c))@cf)+max(res,0)*.8; R,Cn=7,7; W_=lat*.34; l0,l1=tipL-lat*1.02,tipL-lat*.06; grid=[]
        for i in range(R):
            for j in range(Cn):
                u_=i/(R-1); v_=j/(Cn-1)*2-1; wdt=W_*(1-.10*u_)*(1 if u_>.18 else .80+.2*u_/.18); l=lerp(l0,l1,u_)-(1-u_)*.12*lat*(v_**2)*-1-u_*.14*lat*v_**2; c=cen+v_*wdt; h_=cap(l,c); edge=max(abs(v_),0 if u_>.12 else 1); h_+=.00030-.00030*edge**4-(.0003 if u_>.93 else 0); xz=a+d*l+n2*c; grid.append([xz[0]*sx,h_,xz[1]])
        gp=np.array(grid); f=[]
        for i in range(R-1):
            for j in range(Cn-1): q0=i*Cn+j; f+=[[q0,q0+1,q0+Cn],[q0+1,q0+Cn+1,q0+Cn]]
        f=np.array(f); fn=np.cross(gp[f[:,1]]-gp[f[:,0]],gp[f[:,2]]-gp[f[:,0]]); 
        if fn[:,1].mean()<0: f=f[:,::-1]; fn=-fn
        vn=np.zeros_like(gp); [np.add.at(vn,f[:,c_],fn) for c_ in range(3)]; vn/=np.linalg.norm(vn,axis=1,keepdims=True)+1e-12; w=np.zeros((len(gp),len(allb))); w[:,ix[f'F_{s}{k}3']]=1; vP.append(gp); vN.append(vn); vW.append(w); vI.append(f+base); base+=len(gp)
# ---- normals: worked out again where the shape changed
fn=np.cross(Q[I[:,1]]-Q[I[:,0]],Q[I[:,2]]-Q[I[:,0]]); vn=np.zeros((nu,3)); [np.add.at(vn,inv[I[:,c_]],fn) for c_ in range(3)]; vn/=np.linalg.norm(vn,axis=1,keepdims=True)+1e-12; redo=spread(np.maximum(ledge,sm(.10,.14,ax)*sm(.376,.366,ax)*(y>.80)),6); redo[H]=sm(.398,.408,q2[:,0]); nrm=lerp(Nn,vn[inv],redo[:,None]); nrm/=np.linalg.norm(nrm,axis=1,keepdims=True)+1e-12
Pf=np.vstack([Q]+vP); Nf=np.vstack([nrm]+vN); Uf=np.vstack([UV]+[np.tile(nuv,(len(q),1)) for q in vP]); Wf=np.vstack([Wn]+vW); If=np.vstack([I]+vI)
o=np.argsort(-Wf,1)[:,:4]; w4=np.take_along_axis(Wf,o,1); w4/=w4.sum(1,keepdims=True); o=np.where(w4>0,o,0)
# ---- bones: new arm lengths in the rest pose and in every clip, then thirty finger bones
ni={n['name'].replace('mixamorig:',''):i for i,n in enumerate(nodes)}
_par={c:i for i,n in enumerate(nodes) for c in n.get('children',[])}; newT={}
for b in moved: pb=nodes[_par[ni[b]]]['name'].split(':')[-1]; newT[b]=(np.linalg.inv(NB[pb])@np.r_[NB[b][:3,3],1])[:3]; nodes[ni[b]]['translation']=[float(v) for v in newT[b]]
done=set()
for a in g.j['animations']:
    for c in a['channels']:
        b=nodes[c['target']['node']]['name'].replace('mixamorig:','')
        if c['target']['path']=='translation' and b in newT:
            s=a['samplers'][c['sampler']]['output']
            if s in done: continue
            done.add(s); _t=g.get(s); g.put(s,np.tile(newT[b],(len(_t),1)).astype('<f4'))
CURL={'Index':(14,20,12),'Middle':(18,24,14),'Ring':(22,28,16),'Pinky':(26,30,18),'Thumb':(6,10,12)}; binds=[NB[m] for m in nm]; joints=list(sk['joints'])
def quat(R):
    t=np.trace(R); 
    if t>0: s=np.sqrt(t+1)*2; return np.array([(R[2,1]-R[1,2])/s,(R[0,2]-R[2,0])/s,(R[1,0]-R[0,1])/s,s/4])
    i=int(np.argmax(np.diag(R))); j_,k_=(i+1)%3,(i+2)%3; s=np.sqrt(1+R[i,i]-R[j_,j_]-R[k_,k_])*2; q=np.zeros(4); q[i]=s/4; q[3]=(R[k_,j_]-R[j_,k_])/s; q[j_]=(R[j_,i]+R[i,j_])/s; q[k_]=(R[k_,i]+R[i,k_])/s; return q
for s,sx in(('Left',1),('Right',-1)):
    for k in names:
        prev=NB[s+'Hand']; pn=ni[s+'Hand']
        for i in range(3):
            a=np.array([FJ[k][i][0]*sx,YJ[k][i],FJ[k][i][1]]); b=np.array([FJ[k][i+1][0]*sx,YJ[k][i+1],FJ[k][i+1][1]]); Yv=b-a; Yv/=np.linalg.norm(Yv); upv=np.array([0,1.,0]) if k!='Thumb' else np.array([-.35*sx,.80,.48]); Xv=np.cross(Yv,upv); Xv/=np.linalg.norm(Xv); Zv=np.cross(Xv,Yv); m=np.eye(4); m[:3,0],m[:3,1],m[:3,2],m[:3,3]=Xv,Yv,Zv,a
            loc=np.linalg.inv(prev)@m; an=-np.radians(CURL[k][i]); R=loc[:3,:3]@np.array([[1,0,0],[0,np.cos(an),-np.sin(an)],[0,np.sin(an),np.cos(an)]]); nodes.append({'name':f'mixamorig:{s}Hand{k}{i+1}','translation':[float(v) for v in loc[:3,3]],'rotation':[float(v) for v in quat(R)]}); me=len(nodes)-1; nodes[pn].setdefault('children',[]).append(me); joints.append(me); binds.append(m); prev=m; pn=me
def rx(a): return np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
TIGHT={'idle':1.0,'walk_loop':1.15,'jog_fwd_loop':1.9,'jump_loop':.55}; fk=[]; extra=[]
for s in('Left','Right'):
    for k in names:
        for i in range(3): fk.append((ni[s+'Hand'] and [q for q,n_ in enumerate(nodes) if n_['name']==f'mixamorig:{s}Hand{k}{i+1}'][0],CURL[k][i]))
for a in g.j['animations']:
    T_=TIGHT.get(a['name'],1.0); times=[g.get(a['samplers'][c['sampler']]['input']).ravel() for c in a['channels']]; dur=max(t.max() for t in times); ti=len(g.j['accessors'])+0; g.j['accessors'].append({'bufferView':-1,'byteOffset':0,'componentType':5126,'count':2,'type':'SCALAR','min':[0.0],'max':[float(dur)]}); extra.append(np.array([0,dur],'<f4').tobytes())
    for n_i,(nd,c0) in enumerate(fk):
        q0=np.array(nodes[nd]['rotation']); d_=-np.radians(c0*(T_-1)*(1 if 'Thumb' not in nodes[nd]['name'] else .6)); h_=np.array([np.sin(d_/2),0,0,np.cos(d_/2)]); x0,y0,z0,w0=q0; x1,y1,z1,w1=h_; q_=np.array([w0*x1+x0*w1+y0*z1-z0*y1,w0*y1-x0*z1+y0*w1+z0*x1,w0*z1+x0*y1-y0*x1+z0*w1,w0*w1-x0*x1-y0*y1-z0*z1])
        g.j['accessors'].append({'bufferView':-1,'byteOffset':0,'componentType':5126,'count':2,'type':'VEC4'}); extra.append(np.array([q_,q_],'<f4').tobytes()); a['samplers'].append({'input':ti,'output':len(g.j['accessors'])-1,'interpolation':'LINEAR'}); a['channels'].append({'sampler':len(a['samplers'])-1,'target':{'node':nd,'path':'rotation'}})
sk['joints']=joints; IB=np.stack([np.linalg.inv(m).T.ravel() for m in binds]).astype('<f4')
# ---- 5. paint: streaks on the sleeves, the smudge on the bracelet and the ragged patch inside the thigh
Lc=lambda z:.3756+np.clip((.029-z)/.040,-.2,1.2)*.0064; Rc=lambda z:.3922+np.clip((.029-z)/.040,-.2,1.2)*.0056
skinv=(C[:,0]>105)&(C[:,0]>C[:,2]*1.45)&(C[:,1]<C[:,0]*.75)&(C[:,1]>C[:,0]*.42); blackv=(C.max(1)<62)&(C[:,0]-C[:,2]<16)
def only(mask,n):
    m=mask.astype(float); a=spread(C*m[:,None],n,.7); b_=spread(m,n,.7); return a/np.maximum(b_,1e-9)[:,None],b_>1e-4
thighv=(y>.350)&(y<.594)&(ax<.21)&(C[:,0]>C[:,1]*1.15);
# edges between skin and cloth: decide which side each point is on, smooth that line, and paint each side its own colour
lumv=C.mean(1); goldv=(C[:,2]<C[:,0]*.17)&(C[:,0]>75)
EDG=[('collar',(y>.855)&(y<.955)&(ax<.115)&~hair&~ear,(lumv>74)&~goldv,blackv,34),('hem',(y>.525)&(y<.625)&(ax<.21),(C[:,0]>66)&(C[:,1]<C[:,0]*.80)&~clothy,clothy,4),
     ('boots',(y>.285)&(y<.405)&(ax<.21),(C[:,0]>128),(C[:,0]<92)&(C[:,0]>C[:,1]*1.2),40)]
def only2(mask,n):
    m=mask.astype(float); a_=spread(C*m[:,None],n,.7); b2=spread(m,n,.7); med=np.median(C[mask],0); g_=sm(.0005,.01,b2)[:,None]; return a_/np.maximum(b2,1e-9)[:,None]*g_+med*(1-g_)
from scipy.sparse.csgraph import connected_components as CC_
def tidy(l):
    lu=np.zeros(nu,bool); lu[inv]=l
    for v in(True,False):
        m=np.where(lu==v)[0]; k,c_=CC_(M[m][:,m],directed=False); n=np.bincount(c_); lu[m[n[c_]<150]]=not v
    return lu[inv]
edges=[]; edgev=np.zeros(N0,bool)
ridge=((P-spread(P,8,.6))*Nn).sum(1); chain=(z>0)&(y>.868)&(y<.950)&(((np.abs(ax-(.004+(y-.888)*.70))<.0075)&(ridge>.00045)&(y>.884))|(np.hypot(x,y-.882)<.0155)); chain=spread(chain.astype(float),1)>.2; print('necklace points kept',chain.sum())
for nme,reg,sk2,cl2,n_ in EDG:
    lab_=spread(np.where(sk2,1.,np.where(cl2,0.,.5)),9 if nme=='hem' else 14,.6); f_=spread(tidy(lab_>.5).astype(float),n_,.6); band_=reg&(spread(((f_>.04)&(f_<.96)).astype(float),10,.6)>.02); band_=band_&(~chain if nme=='collar' else True); edges.append((nme,band_,f_,only(((y<.535)&(y>.36)&(ax<.21))&skinv,1500)[0] if nme=='hem' else only2(sk2&reg&(lab_>.9),120),only2(cl2&reg&(lab_<.1),120))); edgev|=band_; print(nme,'edge points',band_.sum())
wristv=(ax>.385)&(ax<.432)&(y>.84); slv=(ax>.13)&(ax<.385)&(y>.80)
t1,k1=only(thighv&skinv&(y<.535)&(y>.36),1500); t2,k2=only(wristv&skinv&(C[:,0]>150),40); t3,k3=only(slv&blackv,60); goldc=np.median(C[(ax>.379)&(ax<.390)&(y>.84)&(C[:,0]>190)&(C[:,2]<60)],0); print('gold',goldc)
_d=thighv&(y>.515); print('pale band points',_d.sum(),'have a target',(k1&_d).sum(),'pass',((C[:,1]<C[:,0]*.80)&(C[:,0]>60)&_d).sum(),'their colour',np.median(C[_d],0),'target',np.median(t1[_d&k1],0) if (_d&k1).any() else None)
Tc=np.where(thighv[:,None],t1,np.where((ax>Rc(z))[:,None],t2,t3)); okv=np.where(thighv,k1&(C[:,0]>60)&(C[:,1]<C[:,0]*.80),np.where(ax>Rc(z),k2,k3)); new=tex.copy(); got=np.zeros((th,tw),bool); part=thighv|wristv|slv; part&=~edgev; ft=I[part[I].all(1)&okv[I].all(1)]; print('repainting',len(ft),'triangles')
uvp=(UV%1)*[tw,th]
for f_ in ft:
    q=uvp[f_]; lo=np.floor(q.min(0)-1).astype(int); hi=np.ceil(q.max(0)+1).astype(int)
    if (hi-lo).max()>60: continue
    lo=np.maximum(lo,0); hi=np.minimum(hi,[tw,th]); gx,gy=np.meshgrid(np.arange(lo[0],hi[0]),np.arange(lo[1],hi[1])); a,b,c=q; dn=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
    if abs(dn)<1e-9: continue
    w0=((b[1]-c[1])*(gx+.5-c[0])+(c[0]-b[0])*(gy+.5-c[1]))/dn; w1=((c[1]-a[1])*(gx+.5-c[0])+(a[0]-c[0])*(gy+.5-c[1]))/dn; w2=1-w0-w1; m=(w0>-.35)&(w1>-.35)&(w2>-.35); inside=(w0>=0)&(w1>=0)&(w2>=0); m&=inside|~got[gy,gx]
    if not m.any(): continue
    ww=np.stack([w0[m],w1[m],w2[m]],1); pos=ww@P[f_]; tg=ww@Tc[f_]; Y_,X_=gy[m],gx[m]; now=tex[Y_,X_]; axx=np.abs(pos[:,0])
    if thighv[f_].all(): k=sm(.352,.372,pos[:,1])*sm(.596,.590,pos[:,1])*.95; k=k*((now[:,0]>55)&(now[:,1]<now[:,0]*.80))
    else:
        L_,R_=Lc(pos[:,2]),Rc(pos[:,2]); cuff=(axx>L_)&(axx<R_); hd_=axx>=R_; tg=np.where(cuff[:,None],goldc*(.80+.20*sm(.875,.905,pos[:,1]))[:,None],tg); far=np.linalg.norm(now-tg,axis=1); k=np.where(cuff,.85,np.where(hd_,sm(.428,.405,axx)*.9,sm(10,26,far)))
    new[Y_,X_]=now+(tg-now)*k[:,None]; got[Y_[inside[m]],X_[inside[m]]]=True
for nme,band_,f_,cs,cc in edges:
    got2=np.zeros((th,tw),bool)
    for t_ in I[band_[I].any(1)&(~chain[I].any(1) if nme=='collar' else True)]:
        q=uvp[t_]; lo=np.maximum(np.floor(q.min(0)-1).astype(int),0); hi=np.minimum(np.ceil(q.max(0)+1).astype(int),[tw,th])
        if (hi-lo).max()>60 or (hi<=lo).any(): continue
        gx,gy=np.meshgrid(np.arange(lo[0],hi[0]),np.arange(lo[1],hi[1])); a,b,c=q; dn=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(dn)<1e-9: continue
        w0=((b[1]-c[1])*(gx+.5-c[0])+(c[0]-b[0])*(gy+.5-c[1]))/dn; w1=((c[1]-a[1])*(gx+.5-c[0])+(a[0]-c[0])*(gy+.5-c[1]))/dn; w2=1-w0-w1; m=(w0>-.35)&(w1>-.35)&(w2>-.35); inside=(w0>=0)&(w1>=0)&(w2>=0); m&=inside|~got2[gy,gx]
        if not m.any(): continue
        ww=np.stack([w0[m],w1[m],w2[m]],1); fv=ww@f_[t_]; Y_,X_=gy[m],gx[m]; now=tex[Y_,X_]; lu=now.mean(1); isgold=(now[:,2]<now[:,0]*.21)&(now[:,0]>70)&False
        side=sm(.44,.56,fv)[:,None]; A_=ww@cs[t_]; B_=ww@cc[t_]; base_=A_*side+B_*(1-side); near2=np.linalg.norm(now-base_,axis=1); k=(sm(12,34,near2) if nme=='boots' else np.where(fv>.5,sm(3,12,near2),sm(12,34,near2)))*(~isgold); new[Y_,X_]=now+(base_-now)*k[:,None]; got2[Y_[inside[m]],X_[inside[m]]]=True
bio=io.BytesIO(); Image.fromarray(np.clip(new+.5,0,255).astype(np.uint8)).save(bio,'WEBP',quality=94,method=6); newimg=bio.getvalue(); iv=g.j['images'][0]['bufferView']; g.j['images'][0]['mimeType']='image/webp'
# ---- write it all back
n=len(Pf); vb=np.zeros((n,52),np.uint8); a,o0,st,t,c=g.loc(A['POSITION']); base0=g.j['bufferViews'][a['bufferView']].get('byteOffset',0)
def col(name,arr):
    ac=g.j['accessors'][A[name]]; oo=ac.get('byteOffset',0); b=arr.tobytes(); vb[:,oo:oo+len(b)//n]=np.frombuffer(b,np.uint8).reshape(n,-1); ac['count']=n
    if name=='POSITION': ac['min']=arr.min(0).tolist(); ac['max']=arr.max(0).tolist()
col('POSITION',Pf.astype('<f4')); col('NORMAL',Nf.astype('<f4')); col('TEXCOORD_0',Uf.astype('<f4')); col('JOINTS_0',o.astype('u1')); col('WEIGHTS_0',w4.astype('<f4'))
views=g.j['bufferViews']; raw=[bytes(g.b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]) for v in views]; vi=g.j['accessors'][A['POSITION']]['bufferView']; ii=g.j['accessors'][p['indices']]; bi=g.j['accessors'][sk['inverseBindMatrices']]
raw[vi]=vb.tobytes(); raw[ii['bufferView']]=If.astype('<u4').tobytes(); ii['count']=If.size; ii.pop('min',None); ii.pop('max',None); raw[bi['bufferView']]=IB.tobytes(); bi['count']=len(IB); bi.pop('byteOffset',None)
raw[iv]=newimg
off_=0; nv=len(views); blob=b''
for ac in g.j['accessors']:
    if ac.get('bufferView')==-1: ac['bufferView']=nv; ac['byteOffset']=len(blob); blob+=extra.pop(0)
views.append({'buffer':0,'byteOffset':0,'byteLength':len(blob)}); raw.append(blob)
b=bytearray()
for v,r in zip(views,raw): b+=b'\0'*(-len(b)%4); v['byteOffset']=len(b); v['byteLength']=len(r); b+=r
g.b=b; g.j['buffers'][0]['byteLength']=len(b); g.save(OUT); print('points',N0,'->',n,'bones',len(joints),'size',len(b))
if 'lab' in opt: np.savez('lab.npz',hair=hair,top=top,ear=ear,hs=headskin,dark=dark,chroma=chroma,lum=lum)
