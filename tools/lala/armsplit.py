# Where her elbow and wrist fall along the arm.  python3 armsplit.py IN.glb OUT.glb [upper=.188 fore=.150]
# Dec 30: her forearm was short and her hand long (upper arm .192, forearm .137, hand .123 of a .452 shoulder-to-fingertip arm),
# so the bend sat low and the gold cuff sat high. Real people, joint to joint: upper arm .186 and forearm .146 of stature
# (Winter's segment table); ANSUR II women (1,986, median): forearm 240 mm, hand 180 mm, so the hand is .75 of the forearm.
# Shoulder and fingertip stay where they are (her span and reach do not change); the elbow moves up the arm a little,
# the wrist and its cuff move down it, the hand gets shorter. Vertex order is kept, so lala-shadow.idx still fits.
import sys; from glb import *; from scipy.interpolate import PchipInterpolator
SRC,OUT=sys.argv[1:3]; opt=dict(a.split('=') for a in sys.argv[3:]); UP=float(opt.get('upper',.188)); FO=float(opt.get('fore',.150))
g=G(SRC); p=g.j['meshes'][0]['primitives'][0]; A=p['attributes']; P=g.norm(A['POSITION']); Nn=g.norm(A['NORMAL']); J=g.get(A['JOINTS_0']).astype(int); W=g.norm(A['WEIGHTS_0'])
sk=g.j['skins'][0]; nodes=g.j['nodes']; nm=[nodes[k]['name'].replace('mixamorig:','') for k in sk['joints']]
ibm=g.norm(sk['inverseBindMatrices']).reshape(-1,4,4); BM=[np.linalg.inv(m.T) for m in ibm]; jx={n:BM[i][:3,3].copy() for i,n in enumerate(nm)}
sh,el,wr=(abs(jx['LeftArm'][0])+abs(jx['RightArm'][0]))/2,(abs(jx['LeftForeArm'][0])+abs(jx['RightForeArm'][0]))/2,(abs(jx['LeftHand'][0])+abs(jx['RightHand'][0]))/2
tip=np.abs(P[:,0]).max(); HD=tip-wr; HN=tip-(sh+UP+FO)
print('was  shoulder %.3f elbow %.3f wrist %.3f tip %.3f | upper %.3f fore %.3f hand %.3f'%(sh,el,wr,tip,el-sh,wr-el,HD))
ne,nw=sh+UP,sh+UP+FO; print('now  shoulder %.3f elbow %.3f wrist %.3f tip %.3f | upper %.3f fore %.3f hand %.3f'%(sh,ne,nw,tip,UP,FO,HN))
lo=sh+.02   # nothing nearer the body than this moves
f=PchipInterpolator([0,lo,el,wr,tip,tip+.2],[0,lo,ne,nw,tip,tip+.2]); df=f.derivative()
hs=1-(1-HN/HD)*.4   # the hand narrows a little as it shortens, so it keeps its shape
arm=np.zeros(len(P))
for i,n in enumerate(nm):
    if any(k in n for k in('Arm','Hand')) and 'Shoulder' not in n: arm+=np.where(J==i,W,0).sum(1)
arm=np.clip(arm,0,1)
def move(q,k=None):
    q=np.array(q,float); a=np.abs(q[...,0]); s=np.sign(q[...,0]); k=np.ones(a.shape) if k is None else k
    na=a+(f(a)-a)*k; out=q.copy(); out[...,0]=s*na
    hw=np.clip((a-wr)/.012,0,1)*k*(q[...,1]>.80); c=np.array([0,.888,.009])   # the hand's own axis (wrist height and depth)
    for ax_ in(1,2): out[...,ax_]=c[ax_]+(q[...,ax_]-c[ax_])*(1-(1-hs)*hw)
    return out
Q=move(P,arm*(P[:,1]>.80))
d=1+(df(np.abs(P[:,0]))-1)*arm*(P[:,1]>.80); Nq=Nn.copy(); Nq[:,0]/=d; Nq/=np.linalg.norm(Nq,axis=1,keepdims=True)
print('points moved',(np.abs(Q-P).max(1)>1e-5).sum(),'most',np.abs(Q-P).max().round(4))
# joints: every arm and hand bone takes the same move, rotations kept
NB=[m.copy() for m in BM]
for i,n in enumerate(nm):
    if any(k in n for k in('ForeArm','Hand')): NB[i][:3,3]=move(BM[i][:3,3][None],np.ones(1))[0]
ni={n['name'].replace('mixamorig:',''):i for i,n in enumerate(nodes)}; par={c:i for i,n in enumerate(nodes) for c in n.get('children',[])}; bi={n:i for i,n in enumerate(nm)}
newT={}
for i,n in enumerate(nm):
    if not any(k in n for k in('ForeArm','Hand')): continue
    pn=nodes[par[ni[n]]]['name'].replace('mixamorig:',''); newT[n]=(np.linalg.inv(NB[bi[pn]])@np.r_[NB[i][:3,3],1])[:3]; nodes[ni[n]]['translation']=[float(v) for v in newT[n]]
done=set(); tr=0
for a in g.j['animations']:
    for c in a['channels']:
        b=nodes[c['target']['node']]['name'].replace('mixamorig:','')
        if c['target']['path']=='translation' and b in newT:
            s=a['samplers'][c['sampler']]['output']
            if s in done: continue
            done.add(s); t_=g.get(s); g.put(s,np.tile(newT[b],(len(t_),1)).astype('<f4')); tr+=1
print('translation tracks rewritten',tr,'bones moved',len(newT))
g.put(A['POSITION'],Q.astype('<f4')); g.put(A['NORMAL'],Nq.astype('<f4')); g.put(sk['inverseBindMatrices'],np.stack([np.linalg.inv(m).T.ravel() for m in NB]).astype('<f4'))
g.save(OUT); print('saved',OUT)
