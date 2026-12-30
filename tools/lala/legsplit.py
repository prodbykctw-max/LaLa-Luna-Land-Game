# Where her knee falls along the leg.  python3 legsplit.py IN.glb OUT.glb [knee=.347]
# Dec 30: her thighs were short and her shins long (hip joint .587, knee .377, ankle .12; crotch .553), knee joint 0.68 of
# crotch height. Real women: knee joint about .285 of stature (Winter: shank .246 + foot .039), crotch .480 (ANSUR II
# women, median), so 0.59; Winter's thigh .245 and shank .246 put the knee half way from hip to ankle. Her boot heel
# (about .03) is taken off before the ratio. Hip and ankle stay where they are, so her height, feet and stride length
# do not change; the knee and everything shaped round it slide down the leg. Vertex order is kept.
import sys; from glb import *; from scipy.interpolate import PchipInterpolator
SRC,OUT=sys.argv[1:3]; opt=dict(a.split('=') for a in sys.argv[3:]); KN=float(opt.get('knee',.347))
g=G(SRC); p=g.j['meshes'][0]['primitives'][0]; A=p['attributes']; P=g.norm(A['POSITION']); Nn=g.norm(A['NORMAL']); J=g.get(A['JOINTS_0']).astype(int); W=g.norm(A['WEIGHTS_0'])
sk=g.j['skins'][0]; nodes=g.j['nodes']; nm=[nodes[k]['name'].replace('mixamorig:','') for k in sk['joints']]
ibm=g.norm(sk['inverseBindMatrices']).reshape(-1,4,4); BM=[np.linalg.inv(m.T) for m in ibm]; jy={n:BM[i][:3,3].copy() for i,n in enumerate(nm)}
hp,kn,an=[(jy['Left'+b][1]+jy['Right'+b][1])/2 for b in('UpLeg','Leg','Foot')]
crotch=P[(np.abs(P[:,0])<.012)&(P[:,1]>.4)&(P[:,1]<.7),1].min()
print('was  hip %.3f knee %.3f ankle %.3f crotch %.3f | thigh %.3f shank %.3f  knee/crotch (heel off) %.3f'%(hp,kn,an,crotch,hp-kn,kn-an,(kn-.03)/(crotch-.03)))
print('now  hip %.3f knee %.3f ankle %.3f            | thigh %.3f shank %.3f  knee/crotch (heel off) %.3f'%(hp,KN,an,hp-KN,KN-an,(KN-.03)/(crotch-.03)))
f=PchipInterpolator([-.1,an,kn,hp,hp+.2],[-.1,an,KN,hp,hp+.2]); df=f.derivative()
leg=np.zeros(len(P))
for i,n in enumerate(nm):
    if any(k in n for k in('UpLeg','Leg','Foot','Toe')): leg+=np.where(J==i,W,0).sum(1)
leg=np.clip(leg,0,1)*(P[:,1]<hp+.05)
Q=P.copy(); Q[:,1]=P[:,1]+(f(P[:,1])-P[:,1])*leg
d=1+(df(P[:,1])-1)*leg; Nq=Nn.copy(); Nq[:,1]/=d; Nq/=np.linalg.norm(Nq,axis=1,keepdims=True)
print('points moved',(np.abs(Q-P).max(1)>1e-5).sum(),'most',np.abs(Q-P).max().round(4))
NB=[m.copy() for m in BM]
for i,n in enumerate(nm):
    if n in('LeftLeg','RightLeg'): NB[i][1,3]=f(BM[i][1,3])
ni={n['name'].replace('mixamorig:',''):i for i,n in enumerate(nodes)}; par={c:i for i,n in enumerate(nodes) for c in n.get('children',[])}; bi={n:i for i,n in enumerate(nm)}
newT={}
for n in('LeftLeg','RightLeg','LeftFoot','RightFoot'):
    pn=nodes[par[ni[n]]]['name'].replace('mixamorig:',''); newT[n]=(np.linalg.inv(NB[bi[pn]])@np.r_[NB[bi[n]][:3,3],1])[:3]; nodes[ni[n]]['translation']=[float(v) for v in newT[n]]
done=set(); tr=0
for a in g.j['animations']:
    for c in a['channels']:
        b=nodes[c['target']['node']]['name'].replace('mixamorig:','')
        if c['target']['path']=='translation' and b in newT:
            s=a['samplers'][c['sampler']]['output']
            if s in done: continue
            done.add(s); t_=g.get(s); g.put(s,np.tile(newT[b],(len(t_),1)).astype('<f4')); tr+=1
print('translation tracks rewritten',tr)
g.put(A['POSITION'],Q.astype('<f4')); g.put(A['NORMAL'],Nq.astype('<f4')); g.put(sk['inverseBindMatrices'],np.stack([np.linalg.inv(m).T.ravel() for m in NB]).astype('<f4'))
g.save(OUT); print('saved',OUT)
