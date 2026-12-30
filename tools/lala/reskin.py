# Re-attach her legs to her own bones. Shape, UVs, texture, clips and vertex order are untouched: only WEIGHTS_0 / JOINTS_0 change.
import sys; from glb import *
src,out=sys.argv[1:3]; g=G(src); p=g.j['meshes'][0]['primitives'][0]; A=p['attributes']; P=g.norm(A['POSITION']); J=g.get(A['JOINTS_0']); W=g.norm(A['WEIGHTS_0']); sk=g.j['skins'][0]
nm=[g.j['nodes'][k]['name'].replace('mixamorig','').replace(':','') for k in sk['joints']]; ix={m:i for i,m in enumerate(nm)}; n=len(P); D=np.zeros((n,len(nm))); np.add.at(D,(np.repeat(np.arange(n),4),J.ravel()),W.ravel()); D/=D.sum(1,keepdims=True)
ibm=g.norm(sk['inverseBindMatrices']).reshape(-1,4,4); jp={m:np.linalg.inv(ibm[i].T)[:3,3] for i,m in enumerate(nm)}
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
x,y,z=P.T; ax=np.abs(x); K=jp['LeftLeg']; H=jp['LeftUpLeg']; F=jp['LeftFoot']
if '-v' in sys.argv:
    for h in np.arange(.06,.64,.03):
        s=(np.abs(y-h)<.006)&(x>.005)&(x<.24)
        print(round(h,2),'x',x[s].min().round(3),x[s].max().round(3),'z',z[s].min().round(3),z[s].max().round(3),'mid',((x[s].min()+x[s].max())/2).round(3),((z[s].min()+z[s].max())/2).round(3))
# which vertices are leg/hip at all (hands and sleeves are not)
arm=sum(D[:,ix[k]] for k in ix if any(q in k for q in('Arm','Hand','Shoulder')))
CROTCH=.566; body=(arm<.5)
left=sm(-.022,.022,x); left=np.where(y<CROTCH-.012,(x>0)*1.,left)          # below the crotch a point belongs to one leg, full stop
# how much is thigh and how much is pelvis: a line from the crotch up to the outside of the hip
r=(ax/.15).clip(0,1); hw=.045+.055*r; line=.570+r*.070; thigh=sm(1,-1,(y-line)/hw)
legshare=np.maximum(thigh,sm(CROTCH,CROTCH-.03,y))
kn=K[1]-.004; bend=sm(.052,-.052,y-kn-(z-.0)*.10)                                    # 0 above the knee, 1 below
ank=sm(.030,-.030,y-F[1])
Ln=np.zeros_like(D)
toeL=D[:,ix['LeftToeBase']]+D[:,ix['RightToeBase']]; footL=D[:,ix['LeftFoot']]+D[:,ix['RightFoot']]; toe=np.where(toeL+footL>1e-6,toeL/np.maximum(toeL+footL,1e-6),0)*ank
for s,q in(('Left',left),('Right',1-left)):
    Ln[:,ix[s+'UpLeg']]=q*legshare*(1-bend); Ln[:,ix[s+'Leg']]=q*legshare*bend*(1-ank); Ln[:,ix[s+'Foot']]=q*legshare*bend*ank*(1-toe); Ln[:,ix[s+'ToeBase']]=q*legshare*bend*ank*toe
Ln[:,ix['Hips']]+=1-legshare
# above the hip the old attachment is fine once the stray leg pull is given back to the pelvis
old=D.copy(); stray=0
for k in ix:
    if any(q in k for q in('UpLeg','Leg','Foot','Toe')): stray=stray+old[:,ix[k]]; old[:,ix[k]]=0
old[:,ix['Hips']]+=stray
m=sm(.80,.735,y)[:,None]*(body[:,None]); new=np.where(body[:,None],Ln*m+old*(1-m),D)
o=np.argsort(-new,1)[:,:4]; w=np.take_along_axis(new,o,1); w/=w.sum(1,keepdims=True); o=np.where(w>0,o,0)
g.put(A['JOINTS_0'],o); g.put(A['WEIGHTS_0'],w); g.save(out); print('changed',(np.abs(new-D).sum(1)>.02).sum(),'of',n)
