"""自查和交付用的预览：直接用 GLSL 光栅化，照规格的两段平涂公式着色。

亮面 = color×贴图，暗面 = shade×贴图，再乘顶点色 R；太阳投影是 8192 阴影贴图；夜景里窗按顶点色 B 亮灯，招牌和灯自发光。
云端没有 GPU，EEVEE 一帧十几秒，这里一帧不到一秒，所以每轮能多看几个角度。
"""
import math
from pathlib import Path
import bpy
import gpu
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

gpu.init()
KIND = dict(opaque=0, ground=1, cutout=2, glass=3, window=4, sign=5, lamp=6, water=7, sea=8, flat=0)
W, H, SS = 1280, 720, 2


def lin(h): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16)/255 for i in (0, 2, 4))


# 每个材质一份、每帧一份的参数块
UBO = "struct Frame{mat4 LVP;mat4 NVP;mat4 IVP;vec4 sun;vec4 eye;vec4 mode;vec4 res;};struct Mat{vec4 color;vec4 shade;vec4 para;};"

SKY_FN = """
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float s=0.0,a=0.5;for(int i=0;i<4;i++){s+=a*vn(p);p=p*2.03+vec2(17.1,9.2);a*=0.5;}return s;}
vec3 grad(vec3 d,float night){float t=clamp(d.z,0.0,1.0);if(night>0.5)return mix(vec3(.24,.27,.50),vec3(.055,.075,.20),pow(t,.55))+vec3(.30,.18,.22)*exp(-t*9.0);return mix(vec3(.80,.925,.985),vec3(.33,.62,.94),pow(t,.52));}
vec4 cumulus(vec2 q,float cells,float seed,float e0,float e1,float s0,float s1,float dens){
 float w=6.2831853/cells;float c0=floor(q.x/w);vec2 jit=vec2(vn(q*34.0+seed)-.5,vn(q*34.0+seed+40.0)-.5)*.016+vec2(vn(q*13.0+seed)-.5,vn(q*13.0+seed+9.0)-.5)*.030;vec2 p=q+jit;
 float best=0.0;vec3 n=vec3(0,0,1);float lo=1.0;
 for(int i=-1;i<=1;i++){float c=mod(c0+float(i),cells);float k=c+seed*17.0;if(h21(vec2(k,3.1))>dens)continue;
  float sz=mix(s0,s1,h21(vec2(k,5.7)));vec2 o=vec2((c0+float(i)+.5+(h21(vec2(k,1.3))-.5)*.7)*w,mix(e0,e1,h21(vec2(k,2.9))));
  if(abs(p.x-o.x)>sz*1.7||p.y<o.y-sz*.12||p.y>o.y+sz*1.2)continue;
  for(int j=0;j<13;j++){float f=float(j);float u=(h21(vec2(k,f+11.0))*2.0-1.0);float hh=1.0-u*u;float r=sz*mix(.16,.42,hh*(.45+.55*h21(vec2(k,f+31.0))));vec2 cc=o+vec2(u*sz*1.15,r*.25+sz*hh*.62*h21(vec2(k,f+51.0)));vec2 dd=(p-cc)/r;float dl=dot(dd,dd);
   if(dl<1.0){float z=sqrt(1.0-dl)*r+f*.0004;if(p.y>o.y-.004&&z>best){best=z;n=vec3(dd,sqrt(1.0-dl));lo=(p.y-o.y)/sz;}}}}
 return vec4(n,best>0.0?1.0+lo:0.0);}
vec3 skyr(vec3 d,float night){vec3 c=grad(d,night);if(night>0.5)return c;float az=atan(d.y,d.x);return mix(c,vec3(1.0),.75*smoothstep(.55,.66,fbm(vec2(cos(az),sin(az))*2.6+d.z*4.0)));}
vec3 sky(vec3 d,float night){
 float t=clamp(d.z,0.0,1.0);vec3 c=grad(d,night);
 if(night>0.5){vec2 g=vec2(atan(d.y,d.x)*60.0,asin(clamp(d.z,-1.0,1.0))*60.0);float s=h21(floor(g));vec2 f=fract(g)-.5;if(s>.965&&t>.05)c+=vec3(.9,.92,1.0)*smoothstep(.16,.02,length(f-(vec2(h21(floor(g)+3.0),h21(floor(g)+7.0))-.5)*.6))*(s-.95)*18.0;return c;}
 float az=atan(d.y,d.x)+3.14159265,el=asin(clamp(d.z,-1.0,1.0));
 float wis=smoothstep(.56,.86,fbm(vec2(cos(az),sin(az))*2.2+vec2(el*2.0,el*7.0)+31.0))*smoothstep(.16,.5,el)*.42;c=mix(c,vec3(1),wis);
 for(int l=0;l<3;l++){vec4 m=l==0?cumulus(vec2(az,el),17.0,3.0,.02,.10,.07,.13,.75):l==1?cumulus(vec2(az,el),9.0,1.0,.13,.30,.17,.30,.80):cumulus(vec2(az,el),7.0,7.0,.52,.72,.18,.30,.62);
  if(m.w>0.0){float s=dot(m.xyz,normalize(vec3(.42,.80,.34)))+.35*(m.w-1.0)+.16*(vn(vec2(az,el)*21.0)-.5);vec3 w=mix(vec3(.74,.84,.965),mix(vec3(.88,.935,.995),vec3(1.0,1.0,.995),smoothstep(.46,.50,s)),smoothstep(.10,.14,s));c=mix(w,vec3(.88,.945,.99),l==0?.45:.0);}}
 return c;}
"""

VS = "void main(){vN=nrm;vP=pos;vU=uvw;vC=col;gl_Position=VP*vec4(pos,1.0);}"
FS = SKY_FN+"""
float tap(sampler2D t,vec3 q,float b){return (q.z-b>texture(t,q.xy).r)?0.0:1.0;}
float shad(vec3 p,vec3 n,float off){
 vec3 a=(fr.NVP*vec4(p+n*(off>.1?off:.016),1.0)).xyz*0.5+0.5;
 if(fr.eye.w>.5&&a.x>.002&&a.y>.002&&a.x<.998&&a.y<.998&&a.z<1.0&&a.z>0.0){float e=.55/4096.0;return (tap(near,a+vec3(-e,-e*.4,0),fr.sun.w)+tap(near,a+vec3(e*.4,-e,0),fr.sun.w)+tap(near,a+vec3(e,e*.4,0),fr.sun.w)+tap(near,a+vec3(-e*.4,e,0),fr.sun.w))*.25;}
 vec3 q=(fr.LVP*vec4(p+n*max(off,.035),1.0)).xyz*0.5+0.5;if(q.x<0.0||q.y<0.0||q.x>1.0||q.y>1.0||q.z>1.0)return 1.0;return tap(shadow,q,fr.res.z);}
void main(){
 int kind=int(mt.para.x+0.5);vec4 t=texture(tex,vU);if(kind==2&&t.a<0.5)discard;
 vec3 n=normalize(vN);vec3 v=fr.eye.xyz-vP;float dist=length(v);v/=max(dist,1e-4);
 float nl=dot(n,fr.sun.xyz);float l=step(0.0,nl)*shad(vP,n*sign(nl+1e-5),kind==2&&vC.g>.02?.40:0.0);float ao=vC.r;float mode=fr.mode.x;vec3 c;
 if(mode>1.5&&mode<2.5){if(kind==1&&mt.color.g>mt.color.r+.08){vec2 q=vP.xy;float s=sin(q.x*.31+1.7*sin(q.y*.17+.4))*sin(q.y*.36+1.3*sin(q.x*.21+2.0))+.5*sin(q.x*.83+q.y*.47)*sin(q.y*.71-q.x*.39);ao=min(1.0,ao/(.945+.055*clamp(s*1.4,-1.0,1.0)));}float k=.60+.40*max(nl,0.0)*l+.08*n.z;c=vec3(.95,.945,.94)*k*mix(.72,1.0,(ao-.55)/.45);if(kind==2)c*=mix(vec3(1),t.rgb,.12);fragColor=vec4(c,kind==3?.35:1.0);return;}
 if(mode<0.5){
  c=mix(mt.shade.rgb,mt.color.rgb,l)*t.rgb*ao;
  if(kind==7){float f=pow(1.0-max(v.z,0.0),3.0);c=mix(c,skyr(reflect(-v,vec3(0,0,1)),0.0),.18+.45*f);}
  if(kind==8){float f=pow(1.0-max(v.z,0.0),4.0);float w=vn(vP.xy*vec2(.05,.28))*vn(vP.xy*vec2(.02,.11)+7.0);c=mix(vec3(.15,.50,.80),vec3(.30,.64,.89),f*.85);c+=vec3(.45,.42,.35)*smoothstep(.42,.6,w)*(1.0-.5*f);}
  if(kind==4){vec3 r=reflect(-v,n);float f=pow(1.0-abs(dot(v,n)),3.0);c=mix(c,skyr(normalize(vec3(r.xy,abs(r.z)+.1)),0.0),.10+.35*f);}
  if(kind==6)c=max(c,vec3(1.0,.965,.86)*t.rgb*.98);
  float a=1.0;if(kind==3){float f=pow(1.0-abs(dot(v,n)),2.0);vec3 r=reflect(-v,n);c=mix(c,skyr(normalize(vec3(r.xy,abs(r.z)+.1)),0.0),.5);a=mt.para.z+.45*f+t.r*0.04;}
  float g=1.0-exp(-max(dist-70.0,0.0)/fr.mode.z);c=mix(c,vec3(.78,.90,.975),g*(kind==8?.34:1.0));fragColor=vec4(c,a);return;}
 vec3 alb=mt.color.rgb*t.rgb,sh=mt.shade.rgb*t.rgb;c=(sh*vec3(.23,.27,.50)+alb*vec3(.10,.13,.22)*l*step(0.0,nl))*ao;
 int cnt=int(fr.mode.y+.5);vec3 e=vec3(0);
 for(int i=0;i<cnt;i++){vec4 a=texelFetch(lamps,ivec2(i,0),0);vec3 d=a.xyz-vP;float r=length(d);if(r>a.w)continue;vec4 b=texelFetch(lamps,ivec2(i,1),0);float k=1.0-r/a.w;k=k*k*(3.0-2.0*k);float w=dot(n,d/max(r,.01));if(kind==2)w=(abs(w)*.5+.5)*.6;k*=smoothstep(-.05,.25,w)*.75+.25*step(-.05,w);k=floor(k*7.0+.5)/7.0*.35+k*.65;e+=b.rgb*k;}
 c+=alb*(e*1.12/(vec3(1.0)+.52*e))*mix(.8,1.0,ao);
 float nt=mt.para.y;
 if(kind==4){float on=step(.42,vC.b);float gl=dot(t.rgb,vec3(.33));c=mix(c*1.05,t.rgb*mix(vec3(1.0,.80,.50),vec3(1.0,.90,.70),gl)*nt*.92,on);vec3 r=reflect(-v,n);c+=skyr(normalize(vec3(r.xy,abs(r.z)+.1)),1.0)*.16*(1.0-on);}
 if(kind==5)c=t.rgb*(.42+.40*nt);if(kind==6)c=t.rgb*vec3(1.0,.90,.68)*(.6+.35*nt);if(kind==7){c+=skyr(reflect(-v,vec3(0,0,1)),1.0)*.55;}
 if(kind==8)c=vec3(.08,.13,.28)+vec3(.10,.10,.16)*smoothstep(.4,.6,vn(vP.xy*vec2(.05,.28)));
 float a=1.0;if(kind==3){c+=skyr(reflect(-v,n),1.0)*.2;a=.32;}
 float g=1.0-exp(-max(dist-60.0,0.0)/(fr.mode.z*.9));c=mix(c,vec3(.17,.20,.40),g);fragColor=vec4(c,a);}
"""


def _info(vin, iface, name, push=()):
    i = gpu.types.GPUShaderCreateInfo(); i.typedef_source(UBO)
    for a, (t, n) in enumerate(vin): i.vertex_in(a, t, n)
    if iface:
        st = gpu.types.GPUStageInterfaceInfo(name)
        for t, n in iface: st.smooth(t, n)
        i.vertex_out(st)
    for t, n in push: i.push_constant(t, n)
    i.uniform_buf(0, 'Frame', 'fr'); return i


def _shaders():
    vin = [('VEC3', 'pos'), ('VEC3', 'nrm'), ('VEC2', 'uvw'), ('VEC4', 'col')]
    m = _info(vin, [('VEC3', 'vN'), ('VEC3', 'vP'), ('VEC2', 'vU'), ('VEC4', 'vC')], 'im', [('MAT4', 'VP')]); m.uniform_buf(1, 'Mat', 'mt')
    m.sampler(0, 'FLOAT_2D', 'tex'); m.sampler(1, 'FLOAT_2D', 'shadow'); m.sampler(2, 'FLOAT_2D', 'lamps'); m.sampler(3, 'FLOAT_2D', 'near'); m.fragment_out(0, 'VEC4', 'fragColor'); m.vertex_source(VS); m.fragment_source(FS)
    d = _info(vin, [('VEC2', 'vU')], 'id', [('MAT4', 'VP')]); d.sampler(0, 'FLOAT_2D', 'tex'); d.push_constant('FLOAT', 'cut'); d.fragment_out(0, 'VEC4', 'fragColor')
    d.vertex_source("void main(){vU=uvw;gl_Position=VP*vec4(pos,1.0);}"); d.fragment_source("void main(){if(cut>0.5&&texture(tex,vU).a<0.5)discard;fragColor=vec4(1.0);}")
    s = _info([('VEC2', 'pos')], [('VEC2', 'vQ')], 'is'); s.fragment_out(0, 'VEC4', 'fragColor'); s.vertex_source("void main(){vQ=pos;gl_Position=vec4(pos,0.99999,1.0);}")
    s.fragment_source(SKY_FN+"void main(){vec4 a=fr.IVP*vec4(vQ,1.0,1.0);vec3 d=normalize(a.xyz/a.w-fr.eye.xyz);if(fr.mode.x>1.5){float k=clamp(d.z*1.6+.15,0.0,1.0);fragColor=vec4(mix(vec3(.93,.94,.96),vec3(.80,.84,.90),k),1.0);return;}fragColor=vec4(sky(d,fr.mode.x),1.0);}")
    c = gpu.shader.create_from_info; return c(m), c(d), c(s)


def _buf(vals): v = np.asarray(vals, np.float32).ravel(); return gpu.types.GPUUniformBuf(gpu.types.Buffer('FLOAT', len(v), v.tolist()))


def _col(m): return [m[r][c] for c in range(4) for r in range(4)]


def look_at(eye, tgt):
    e = Vector(eye); R = (Vector(tgt)-e).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); return (Matrix.Translation(e) @ R).inverted()


def persp(fov, asp, near=.08, far=2400.0):
    f = 1/math.tan(math.radians(fov)/2); return Matrix(((f/asp, 0, 0, 0), (0, f, 0, 0), (0, 0, -(far+near)/(far-near), -2*far*near/(far-near)), (0, 0, -1, 0)))


def ortho(hw, hh, near, far): return Matrix(((1/hw, 0, 0, 0), (0, 1/hh, 0, 0), (0, 0, -2/(far-near), -(far+near)/(far-near)), (0, 0, 0, 1)))


SUN = Vector((.32, -.56, .766)).normalized()


class Viewer:
    """meshes 是 flatten() 的结果加上 C (n,3,4) 顶点色；box 是投影要覆盖的范围。"""
    def __init__(s, meshes, materials, texdir, lamps=(), box=((-88, -76, 0), (88, 74, 31)), sun=SUN, res=8192):
        s.main, s.depth, s.sky = _shaders(); s.mats = materials; s.sun = Vector(sun).normalized(); s.tex = {}; s.batches = []; s.ubo = {}
        fmt = gpu.types.GPUVertFormat()
        for n, k in (('pos', 3), ('nrm', 3), ('uvw', 2), ('col', 4)): fmt.attr_add(id=n, comp_type='F32', len=k, fetch_mode='FLOAT')
        s.white = s._solid()
        for me in meshes:
            for m in sorted(set(me['M'].tolist())):
                i = me['M'] == m; n = int(i.sum())*3; vb = gpu.types.GPUVertBuf(fmt, n)
                for k, a, w in (('pos', 'P', 3), ('nrm', 'N', 3), ('uvw', 'U', 2), ('col', 'C', 4)): vb.attr_fill(k, np.ascontiguousarray(me[a][i].reshape(-1, w), np.float32))
                d = materials[m]; k = KIND[d['kind']]
                if m not in s.ubo:
                    s.ubo[m] = _buf([*lin(d['color']), 1, *lin(d['shade']), 1, k, d.get('night', 0), d.get('alpha', 1), 0])
                    s.tex[m] = s._load(Path(texdir)/d['tex']) if d.get('tex') else s.white
                s.batches.append((m, k, gpu.types.GPUBatch(type='TRIS', buf=vb), me.get('shadow', True)))
        q = gpu.types.GPUVertFormat(); q.attr_add(id='pos', comp_type='F32', len=2, fetch_mode='FLOAT'); vb = gpu.types.GPUVertBuf(q, 3); vb.attr_fill('pos', np.array([[-1, -1], [3, -1], [-1, 3]], np.float32)); s.tri = gpu.types.GPUBatch(type='TRIS', buf=vb)
        s._shadow(box, res); s._lamps(lamps)

    def _solid(s):
        im = bpy.data.images.new('solid', 4, 4); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.ones(64, np.float32)); im.update(); t = gpu.texture.from_image(im); s._w = im; return t

    def _load(s, p):
        im = bpy.data.images.load(str(p), check_existing=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; t = gpu.texture.from_image(im); t.extend_mode('REPEAT'); t.filter_mode(True); t.anisotropic_filter(True); return t

    def _shadow(s, box, res):
        V = look_at(s.sun*150, (0, 0, 0)); c = np.array([[box[i][0], box[j][1], box[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)], float); M = np.array(V); p = c @ M[:3, :3].T+M[:3, 3]; lo, hi = p.min(0), p.max(0)
        T = Matrix.Translation((-(lo[0]+hi[0])/2, -(lo[1]+hi[1])/2, 0)); n, f = -hi[2]-5, -lo[2]+5; s.LVP = ortho((hi[0]-lo[0])/2+.5, (hi[1]-lo[1])/2+.5, n, f) @ T @ V; s.bias = .02/(f-n)
        s.dt = s._depth(s.LVP, res); s.NVP = s.LVP; s.nt = s.dt

    def _depth(s, VP, res, t=None):
        t = t or gpu.types.GPUTexture((res, res), format='DEPTH_COMPONENT32F'); ct = gpu.types.GPUTexture((res, res), format='R8'); fb = gpu.types.GPUFrameBuffer(depth_slot=t, color_slots=[ct])
        with fb.bind():
            fb.clear(color=(1, 1, 1, 1), depth=1.0); gpu.state.depth_test_set('LESS_EQUAL'); gpu.state.depth_mask_set(True); gpu.state.face_culling_set('NONE'); s.depth.bind(); s.depth.uniform_float('VP', VP)
            for m, k, b, sh in s.batches:
                if k in (3, 7, 8) or not sh: continue
                s.depth.uniform_float('cut', 1.0 if k == 2 else 0.0); s.depth.uniform_sampler('tex', s.tex[m]); b.draw(s.depth)
        return t

    def _near(s, eye, tgt, r=24.0):
        """每个机位在近处再画一张细的投影图，不然窗框、挑檐的影子边全是锯齿。"""
        e, d = Vector(eye), (Vector(tgt)-Vector(eye)).normalized(); c = e+d*r*.82; V = look_at(s.sun*150, (0, 0, 0)); q = V @ c; T = Matrix.Translation((-q.x, -q.y, 0)); s.NVP = ortho(r, r, -q.z-90, -q.z+90) @ T @ V
        if s.nt is s.dt: s.nt = gpu.types.GPUTexture((4096, 4096), format='DEPTH_COMPONENT32F')
        s._depth(s.NVP, 4096, s.nt); return .012/180

    def _lamps(s, lamps):
        n = max(1, len(lamps)); a = np.zeros((2, n, 4), np.float32); s.nl = len(lamps)
        for i, l in enumerate(lamps): a[0, i] = (*l['pos'], l['range']); a[1, i, :3] = lin(l['color'])
        s.lt = gpu.types.GPUTexture((n, 2), format='RGBA32F', data=gpu.types.Buffer('FLOAT', a.size, a.ravel().tolist()))

    def shot(s, eye, tgt, fov=52, mode='day', size=(W, H), ss=SS, top=None, fog=1100.0, cull=True):
        """top=(半宽, 半高) 时是正交俯视。"""
        w, h = size[0]*ss, size[1]*ss; V = look_at(eye, tgt)
        if top: V = Matrix(((1, 0, 0, -tgt[0]), (0, 1, 0, -tgt[1]), (0, 0, 1, -200), (0, 0, 0, 1))); Pm = ortho(top[0], top[1], .1, 400)
        else: Pm = persp(fov, w/h)
        VP = Pm @ V; md = {'day': 0, 'night': 1, 'white': 2}[mode]; nb = 0 if top else s._near(eye, tgt); fr = _buf(_col(s.LVP)+_col(s.NVP)+_col(VP.inverted())+[*s.sun, nb, *eye, 0 if top else 1, md, s.nl, fog, 0, w, h, s.bias, 0])
        off = gpu.types.GPUOffScreen(w, h, format='RGBA8')
        with off.bind():
            f = gpu.state.active_framebuffer_get(); f.clear(color=(.93, .94, .96, 1), depth=1.0); st = gpu.state; st.depth_test_set('LESS_EQUAL'); st.depth_mask_set(True); st.blend_set('NONE')
            for ps in (0, 1):
                if ps:
                    if not top: st.face_culling_set('NONE'); st.depth_mask_set(False); s.sky.bind(); s.sky.uniform_block('fr', fr); s.tri.draw(s.sky)
                    st.blend_set('ALPHA'); st.depth_mask_set(False)
                s.main.bind(); s.main.uniform_float('VP', VP); s.main.uniform_block('fr', fr); s.main.uniform_sampler('shadow', s.dt); s.main.uniform_sampler('near', s.nt); s.main.uniform_sampler('lamps', s.lt)
                for m, k, b, _ in s.batches:
                    if (k == 3) != bool(ps): continue
                    st.face_culling_set('NONE' if k in (2, 3) or not cull else 'BACK'); s.main.uniform_block('mt', s.ubo[m]); s.main.uniform_sampler('tex', s.tex[m]); b.draw(s.main)
            st.blend_set('NONE'); st.depth_mask_set(True); st.face_culling_set('NONE'); a = np.array(f.read_color(0, 0, w, h, 4, 0, 'UBYTE'), dtype=np.uint8).reshape(h, w, 4)[::-1, :, :3]
        off.free(); im = Image.fromarray(a); return im.resize(size, Image.LANCZOS) if ss > 1 else im


def sheet(ims, cols=3, w=640, names=None, pad=6):
    """拼联系表。"""
    f = ImageFont.load_default(18); r = [im.resize((w, round(im.height*w/im.width)), Image.LANCZOS) for im in ims]; h = max(i.height for i in r); n = math.ceil(len(r)/cols); S = Image.new('RGB', (cols*(w+pad)-pad, n*(h+pad)-pad), (30, 30, 36)); d = ImageDraw.Draw(S)
    for i, im in enumerate(r):
        x, y = (i % cols)*(w+pad), i//cols*(h+pad); S.paste(im, (x, y))
        if names: t = str(names[i]); d.rectangle((x, y, x+10+d.textlength(t, font=f), y+24), fill=(20, 24, 40)); d.text((x+5, y+2), t, font=f, fill=(255, 255, 255))
    return S


def with_ao(F, ao=None):
    """给 flatten 的结果补上 C。"""
    n = len(F['P']); C = np.ones((n, 3, 4), np.float32); C[..., 1] = F['G']; C[..., 2] = F['B'][:, None]
    if ao is not None: C[..., 0] = ao
    F['C'] = C; return F
