import json,struct,numpy as np
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
class G:
    def __init__(s,f):
        b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; s.j=json.loads(b[20:20+n]); o=20+n; m=struct.unpack('<I',b[o:o+4])[0]; s.b=bytearray(b[o+8:o+8+m])
    def loc(s,i):
        a=s.j['accessors'][i]; v=s.j['bufferViews'][a['bufferView']]; t=CT[a['componentType']]; c=NC[a['type']]; return a,v.get('byteOffset',0)+a.get('byteOffset',0),v.get('byteStride') or c*t().itemsize,t,c
    def get(s,i):
        a,o,st,t,c=s.loc(i); sz=t().itemsize; r=np.ndarray((a['count'],c),t,bytes(s.b),o,(st,sz)).copy(); return r
    def norm(s,i):
        r=s.get(i); a=s.j['accessors'][i]
        if a.get('normalized'): r=r.astype(np.float64)/np.iinfo(r.dtype).max
        return r.astype(np.float64)
    def put(s,i,arr):
        a,o,st,t,c=s.loc(i); sz=t().itemsize; w=np.ndarray((a['count'],c),t,s.b,o,(st,sz)); 
        if a.get('normalized'): arr=np.round(arr*np.iinfo(t).max)
        w[...]=arr.astype(t)
        if 'min' in a: a['min']=w.min(0).tolist(); a['max']=w.max(0).tolist()
    def save(s,f):
        j=json.dumps(s.j,separators=(',',':')).encode(); j+=b' '*(-len(j)%4); b=bytes(s.b)+b'\0'*(-len(s.b)%4); open(f,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b)
