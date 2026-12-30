import sys; from glb import *
from scipy.spatial import ConvexHull
def M(f):
    g=G(f); p=g.j['meshes'][0]['primitives'][0]; P=g.norm(p['attributes']['POSITION']); I=g.get(p['indices']).reshape(-1,3).astype(int); sk=g.j['skins'][0]; ibm=g.norm(sk['inverseBindMatrices']).reshape(-1,4,4); j={g.j['nodes'][k]['name'].split(':')[1]:np.linalg.inv(ibm[i].T)[:3,3] for i,k in enumerate(sk['joints'])}
    a,e,w=[j[k][0] for k in('LeftArm','LeftForeArm','LeftHand')]; x=P[:,0]; tip=x.max(); print(f,'shoulder %.3f elbow %.3f wrist %.3f tip %.3f | upper %.3f fore %.3f hand %.3f'%(a,e,w,tip,e-a,w-e,tip-w))
    def cut(X):
        T=P[I]; s=T[:,:,0]-X; m=(s.min(1)<0)&(s.max(1)>0)&(T[:,:,1].min(1)>.78); pts=[]
        for t,d in zip(T[m],s[m]):
            for u,v in((0,1),(1,2),(2,0)):
                if d[u]*d[v]<0: r=d[u]/(d[u]-d[v]); pts.append((t[u]+(t[v]-t[u])*r)[1:])
        q=np.array(pts); h=ConvexHull(q); return h.area,np.ptp(q[:,0]),np.ptp(q[:,1]),(q.max(0)+q.min(0))/2
    for n,s0,s1 in(('upper',a,e),('fore',e,w)):
        for f_ in(0,.15,.3,.5,.7,.85,1):
            c,h,d,m=cut(s0+(s1-s0)*f_); print('  %s %3d%%  girth %.3f = %.1f cm   high %.3f deep %.3f  mid y %.3f z %.3f'%(n,f_*100,c,c/1.074*162.6,h,d,*m))
M(sys.argv[1])
