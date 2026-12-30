# which triangles stretch most when posed: compare edge lengths in rest and in the clips
import sys; from glb import *
g=G(sys.argv[1]); p=g.j['meshes'][0]['primitives'][0]; A=p['attributes']; P=g.norm(A['POSITION']); I=g.get(p['indices']).reshape(-1,3).astype(int); J=g.get(A['JOINTS_0']).astype(int); W=g.norm(A['WEIGHTS_0']); sk=g.j['skins'][0]; N=g.j['nodes']; ibm=g.norm(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1); par={c:i for i,n in enumerate(N) for c in n.get('children',[])}
def pose(an,f):
    a=[a for a in g.j['animations'] if a['name']==an][0]; loc={}
    for c in a['channels']:
        s=a['samplers'][c['sampler']]; t=g.norm(s['input']).ravel(); v=g.norm(s['output']); k=int(round(f*(len(t)-1))); loc.setdefault(c['target']['node'],{})[c['target']['path']]=v[k]
    M={}
    def m(i):
        if i in M: return M[i]
        n={**N[i],**loc.get(i,{})}; q=np.array(n.get('rotation',[0,0,0,1.]),float); X,Y,Z,w=q/np.linalg.norm(q); R=np.array([[1-2*(Y*Y+Z*Z),2*(X*Y-Z*w),2*(X*Z+Y*w)],[2*(X*Y+Z*w),1-2*(X*X+Z*Z),2*(Y*Z-X*w)],[2*(X*Z-Y*w),2*(Y*Z+X*w),1-2*(X*X+Y*Y)]]); T=np.eye(4); T[:3,:3]=R*np.array(n.get('scale',[1,1,1.])); T[:3,3]=n.get('translation',[0,0,0]); M[i]=m(par[i])@T if i in par else T; return M[i]
    B=np.stack([m(j)@ibm[i] for i,j in enumerate(sk['joints'])]); H=np.c_[P,np.ones(len(P))]; return np.einsum('nk,nkij,nj->ni',W,B[J],H)[:,:3]
E=np.unique(np.sort(np.vstack([I[:,[0,1]],I[:,[1,2]],I[:,[2,0]]]),1),axis=0); L=np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1)
worst=np.zeros(len(E))
for an in('idle','walk_loop','jog_fwd_loop','jump_loop'):
    for f in(0,.25,.5,.75): Q=pose(an,f); worst=np.maximum(worst,np.linalg.norm(Q[E[:,0]]-Q[E[:,1]],axis=1)-L)
mid=(P[E[:,0]]+P[E[:,1]])/2; bad=worst>.008; print(sys.argv[1],'edges stretched over .008:',bad.sum(),'worst',worst.max().round(3))
up=bad&(mid[:,1]>.72)
from collections import Counter
print(Counter([tuple(v) for v in (np.c_[np.round(mid[up,0]*20)/20,np.round(mid[up,1]*20)/20,np.round(mid[up,2]*20)/20]).round(2).tolist()]).most_common(22))
import os
if os.path.exists('lab.npz'):
    z=np.load('lab.npz'); n0=len(z['hair']); nm=[N[k]['name'].replace('mixamorig:','') for k in sk['joints']]
    b=[i for i in np.where(up)[0] if E[i].max()<n0]; b=sorted(b,key=lambda i:-worst[i])
    lab=lambda v:('hair' if z['hair'][v] else 'ear' if z['ear'][v] else 'headskin' if z['hs'][v] else 'body')
    print(Counter([tuple(sorted((lab(E[i,0]),lab(E[i,1]))))+('neck' if abs(mid[i,0])<.075 else 'armpit',) for i in b]))
    for i in b[:200:20]: print(worst[i].round(3),[(lab(v),P[v].round(3).tolist(),z['lum'][v].round(),z['chroma'][v].round(2),[(nm[J[v,k]],W[v,k].round(2)) for k in range(4) if W[v,k]>.05]) for v in E[i]])
