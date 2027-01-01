"""One straight-line float64 specification, compiled to four CPU implementations and CUDA."""
import ast
import math
import os
import ctypes as C
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
LIB = ROOT / 'build'
SUFFIX = '.dll' if os.name == 'nt' else '.so'
# A fixed ground, crank, connecting rod and follower. Angles are supplied as unit vectors.
# Preserve the positive circle-intersection branch of architect.trace.
OPS = {}
def op(name, inputs, equations, outputs):
    OPS[name] = (inputs.split(), equations.strip().splitlines(), outputs.split())

op('motion','d a b c co si', '''
x = a * co
y = a * si
u = d - x
v = -y
w = sqrt(u*u + v*v)
pr = (b*b - c*c + w*w) / (2.0*w)
ht = sqrt(max(0.0, b*b - pr*pr))
tx = x + (u*pr - v*ht)/w
ty = y + (v*pr + u*ht)/w
''','d x y tx ty')

# Point to nonincident bar distances and short-link guard from architect.clearance.
points=[('0.0','0.0'),('d','0.0'),('x','y'),('tx','ty')]
edges=[(0,2),(2,3),(1,3)]
eq=[]
ds=[]
for j,(left,right) in enumerate(edges):
    (lx,ly),(rx,ry)=points[left],points[right]
    eq.extend([f'vx{j} = {rx} - {lx}', f'vy{j} = {ry} - {ly}', f'll{j} = vx{j}*vx{j} + vy{j}*vy{j}'])
    ds.append(f'll{j}')
    for k,(px,py) in enumerate(points):
        if k in (left,right): continue
        i = str(4*j+k)
        eq.extend([f'ex{i} = {px} - {lx}', f'ey{i} = {py} - {ly}',
                   f't{i} = min(1.0, max(0.0,(ex{i}*vx{j} + ey{i}*vy{j}) / ll{j}))',
                   f'ax{i} = ex{i} - t{i}*vx{j}', f'ay{i} = ey{i} - t{i}*vy{j}',
                   f'sq{i} = ax{i}*ax{i} + ay{i}*ay{i}'])
        ds.append(f'sq{i}')
closest=ds[0]
for item in ds[1:]:
    closest=f'min({closest},{item})'
op('clearance','d x y tx ty','\n'.join(eq+[f'gap = sqrt({closest})']),'gap')

# Spanwise rectangular link blank with two end extensions. Eight XYZ corners and volume.
op('geometry','a width depth', '''
x0 = -width/2.0
x1 = a + width/2.0
y0 = -width/2.0
y1 = width/2.0
z0 = 0.0
vol = (x1-x0)*width*depth
''',' '.join(f'{x} {y} {z}' for z in ('z0','depth') for x,y in
             [('x0','y0'),('x1','y0'),('x1','y1'),('x0','y1')])+' vol')

# Straight link clamped in a fixture and loaded transversely at a rigid 5 mm extension.
op('beam','a width depth force modulus', '''
inertia = depth*width*width*width/12.0
bend = force / (modulus*inertia)
dy = bend*(a*a*a/3.0 + 5.0*a*a + 25.0*a)
strain = bend*(a+5.0)*width/2.0
''','dy strain')
# The exact 17-station capacity integral in Run 35. Coordinates interleaved as r,z.
eq=[]
for j in range(16):
    eq.append(f'term{j} = (z{j+1}-z{j})*(r{j}*r{j}+r{j}*r{j+1}+r{j+1}*r{j+1})')
# Exactly match NumPy's 16-element pairwise reduction, including addition order.
for j in range(8):
    eq.append(f'pair{j} = term{j} + term{j+8}')
eq.append('sum16 = ((pair0 + pair1) + (pair2 + pair3)) + ((pair4 + pair5) + (pair6 + pair7))')
op('frustum',' '.join(f'r{i} z{i}' for i in range(17)),
   '\n'.join(eq+['capacity = sum16*3.141592653589793/3.0']),'capacity')

def expr(node, lang):
    if isinstance(node,ast.Name): return node.id
    if isinstance(node,ast.Constant): return str(node.value)+('f64' if lang in ('rust','blood') else '')
    if isinstance(node,ast.UnaryOp): return '(-'+expr(node.operand,lang)+')'
    if isinstance(node,ast.BinOp):
        sym={ast.Add:'+',ast.Sub:'-',ast.Mult:'*',ast.Div:'/'}[type(node.op)]
        return '('+expr(node.left,lang)+' '+sym+' '+expr(node.right,lang)+')'
    assert isinstance(node,ast.Call)
    f=node.func.id
    args=[expr(a,lang) for a in node.args]
    if lang in ('rust','blood'):
        return '('+args[0]+').'+f+'('+','.join(args[1:])+')'
    if lang=='go': f='math.'+f.title()
    if lang=='cuda' and f!='sqrt': f='f'+f
    return f+'('+','.join(args)+')'

def source(lang):
    pre={
        'go': 'package main\nimport "C"\nimport ("math"; "unsafe")\nfunc main() {}\n',
        'rust': '#![allow(unused_parens)]\nuse std::slice;\n',
        'blood': 'namespace eone\n',
        'python': 'from math import sqrt\n',
        'cuda': ''}[lang]
    lines=[pre]
    for name,(inputs,program,outputs) in OPS.items():
        ni,no=len(inputs),len(outputs)
        symbol='e1_'+name
        body={
        'python':f'def {symbol}(src, dst):\n    for i in range(len(src)//{ni}):',
        'rust':f'''#[no_mangle]
pub unsafe extern "C" fn {symbol}(raw:*const f64,n:usize,buf:*mut f64,m:usize) {{
    let src=slice::from_raw_parts(raw,n);
    let dst=slice::from_raw_parts_mut(buf,m);
    for i in 0..n/{ni} {{''',
        'go':f'''//export {symbol}
func {symbol}(raw *C.double,n C.ulonglong,buf *C.double,m C.ulonglong) {{
    src := unsafe.Slice((*float64)(unsafe.Pointer(raw)),int(n))
    dst := unsafe.Slice((*float64)(unsafe.Pointer(buf)),int(m))
    for i:=0; i<len(src)/{ni}; i++ {{''',
        'blood':f'''@export("{symbol}")
pub fn run_{name}(src: [f64], mut dst: [f64]) {{
    for i in 0..(src.len() / {ni}) {{''',
        'cuda':f'''extern "C" __global__ void {symbol}(const double* src, double* dst, long long rows) {{
    long long i = blockDim.x * blockIdx.x + threadIdx.x;
    if(i<rows) {{'''}[lang]
        lines.append(body)
        prefix,assign,tail={'go':('',' := ',''),'rust':('let ',': f64 = ',';'),
           'blood':('let ',': f64 = ',''),'python':('',' = ',''),'cuda':('double ',' = ',';')}[lang]
        for j,key in enumerate(inputs):
            lines.append(f'        {prefix}{key}{assign}src[i*{ni}+{j}]{tail}')
        for stmt in program:
            k,e=stmt.split(' = ')
            lines.append('        '+prefix+k+assign+expr(ast.parse(e,mode='eval').body,lang)+tail)
        for j,key in enumerate(outputs):
            lines.append(f'        dst[i*{no}+{j}] = {key}{tail}')
        lines.append('    }\n}\n' if lang!='python' else '')
    return '\n'.join(lines)+'\n'

def engine(lang):
    if lang=='python':
        ns={}
        exec(compile(source(lang),'scalar.py','exec'),ns)
        return lambda op,s,d: ns['e1_'+op](memoryview(s.ravel()),memoryview(d.ravel()))
    if lang=='cuda':
        import cupy as cp
        mod=cp.RawModule(code=source('cuda'))
        kernels={key:mod.get_function('e1_'+key) for key in OPS}
        def gpu(op,s,d):
            dev=cp.asarray(s)
            out=cp.empty(d.shape,dtype=cp.float64)
            kernels[op](((len(s)+255)//256,),(256,),(dev,out,np.int64(len(s))))
            out.get(out=d)
        return gpu
    lib=C.CDLL(str(LIB/(lang+SUFFIX)))
    bindings={}
    for key in OPS:
        f=getattr(lib,'e1_'+key)
        f.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t]
        f.restype=None
        bindings[key]=f
    def call(op,s,d):
        assert s.flags.c_contiguous and d.flags.c_contiguous and d.flags.writeable
        assert s.dtype==d.dtype==np.float64 and not np.shares_memory(s,d)
        assert s.shape==(len(d),len(OPS[op][0])) and d.shape[1]==len(OPS[op][2]) and len(d)>0
        bindings[op](s.ctypes.data,s.size,d.ctypes.data,d.size)
        if lang=='blood' and lib.blood_last_trap_code()!=0: raise ArithmeticError('Blood trap')
    return call
