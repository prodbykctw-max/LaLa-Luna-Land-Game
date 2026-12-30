import sys; from glb import *
g=G(sys.argv[1]); N=g.j['nodes']; sk=g.j['skins'][0]; ibm=g.norm(sk['inverseBindMatrices']).reshape(-1,4,4); par={c:i for i,n in enumerate(N) for c in n.get('children',[])}; nm={k:N[k]['name'].split(':')[-1] for k in sk['joints']}; B={nm[k]:np.linalg.inv(ibm[i].T) for i,k in enumerate(sk['joints'])}; p=g.j['meshes'][0]['primitives'][0]; A=p['attributes']; P=g.norm(A['POSITION']); J=g.get(A['JOINTS_0']).astype(int); W=g.norm(A['WEIGHTS_0']); names=[nm[k] for k in sk['joints']]
print('bones',len(names)); 
for k in sk['joints'][:22]: print(f"{nm[k]:14s} parent {nm.get(par.get(k),'-'):14s} at",B[nm[k]][:3,3].round(3))
print('weights sum worst off',np.abs(W.sum(1)-1).max().round(5),'points with no bone',(W.sum(1)<.5).sum())
mir=lambda n:n.replace('Left','#').replace('Right','Left').replace('#','Right')
print('left/right joint mismatch worst',max(np.abs(B[n][:3,3]*[-1,1,1]-B[mir(n)][:3,3]).max() for n in names).round(4))
# is each joint in the middle of the limb it bends
I=g.get(p['indices']).reshape(-1,3).astype(int)
def cut(n,axis,lo,hi):
    v=B[n][:3,3]; T=P[I]; s=T[:,:,axis]-v[axis]; m=(s.min(1)<0)&(s.max(1)>0)&(np.abs(T-v).max((1,2))<.075); q=[]
    for t,d in zip(T[m],s[m]):
        for a,b in((0,1),(1,2),(2,0)):
            if d[a]*d[b]<0: r=d[a]/(d[a]-d[b]); q.append(t[a]+(t[b]-t[a])*r)
    q=np.array(q); o=[i for i in range(3) if i!=axis]; c=(q.max(0)+q.min(0))/2; print(f'{n:14s} off centre', {("x","y","z")[i]:round(float(v[i]-c[i]),3) for i in o},'limb size',np.ptp(q[:,o],0).round(3))
for n in('LeftForeArm','LeftHand'): cut(n,0,0,0)
for n in('LeftLeg','LeftFoot'): cut(n,1,0,0)
# stray attachments: points tied to a bone far from it
seg={}
for n in names:
    ch=[nm[c] for c in N[sk['joints'][names.index(n)]].get('children',[]) if c in nm]; seg[n]=(B[n][:3,3],np.mean([B[c][:3,3] for c in ch],0) if ch else B[n][:3,3]+B[n][:3,1]*.05)
bad=np.zeros(len(P)); 
for i,n in enumerate(names):
    w=np.where(J==i,W,0).sum(1); a,b=seg[n]; v=b-a; t=np.clip(((P-a)@v)/(v@v+1e-9),0,1); d=np.linalg.norm(P-(a+t[:,None]*v),axis=1); lim=.24 if n in('Head','Neck') else .17 if n in('Hips','Spine','Spine1','Spine2') else .11; bad+=w*(d>lim)
print('points mostly tied to a far-off bone',(bad>.3).sum(),'of',len(P)); L=np.array([n.startswith('Left') for n in names]); R=np.array([n.startswith('Right') for n in names]); wl=(L[J]*W).sum(1); wr=(R[J]*W).sum(1); print('left side pulled by right bones',((P[:,0]>.03)&(wr>.05)).sum(),'right by left',((P[:,0]<-.03)&(wl>.05)).sum())
