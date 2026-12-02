"""toon3d: the renderer of the 3D ball-head Shorts. OpenGL 3.3 through moderngl on a headless EGL context, so it runs
on a CPU (Mesa llvmpipe) in a cloud session, or on a GPU when there is one.

What it draws, per frame:
  1. a sun shadow map (orthographic, fitted around the action, soft PCF)
  2. opaque toon-shaded meshes into a 4x MSAA float target: a soft two-tone sun ramp, sky/ground ambient, up to
     four lamps, rim light, specular, shadows, height fog; ball heads get an ink face decal and painted hair
  3. inverted-hull ink outlines around the characters and anything with ink > 0
  4. the sky (an equirectangular painted texture) behind everything
  5. alpha sprites (puffs, sweat, decals), multiply blobs (contact shadows) and additive glows
  6. a screen-space ink pass: lines on silhouettes and creases of everything flagged edges=1
It returns float RGBA: linear colour in RGB and view depth in metres in A, for post3d.finish().

Cut-outs (the references' method, Nov 30 2026): people are drawn flat, each in its own level orthographic pass into an
atlas (a fixed upper-left "studio" light, ink, no shadows, no fog), then stood in the scene as screen-facing cards at
one depth each. Cards hide what's behind them, get hidden by what's in front, take the scene's light as a tint and fog,
cast no shadows and draw no screen-space edges. Their pixels come back with a negative depth, so post3d can keep
them sharper than the set.
"""
import math

import numpy as np
import moderngl

# ---------------------------------------------------------------- settings
MSAA = 4
SHADOW = 2048
MAXP = 4                     # lamps (point lights) per frame
INK = (0.075, 0.062, 0.058)  # the outline / face ink: a warm near-black, as in the references
EDGE_PX = 1.6                # screen-space ink line width at 1080 px wide (scaled with the frame width)
ATLAS = 2560                 # cut-out atlas size (px, square)


# ---------------------------------------------------------------- matrices
def perspective(fovy_deg, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fovy_deg) / 2)
    m = np.zeros((4, 4), np.float64)
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = 2 * far * near / (near - far)
    m[3, 2] = -1
    return m


def ortho(r, near, far):
    m = np.eye(4)
    m[0, 0] = m[1, 1] = 1.0 / r
    m[2, 2] = -2.0 / (far - near)
    m[2, 3] = -(far + near) / (far - near)
    return m


def look_at(eye, target, up=(0, 0, 1), roll=0.0):
    eye, target, up = (np.asarray(a, np.float64) for a in (eye, target, up))
    f = target - eye
    f /= np.linalg.norm(f)
    if abs(np.dot(f, up / np.linalg.norm(up))) > 0.999:
        up = np.array([0, 1.0, 0])
    s = np.cross(f, up)
    s /= np.linalg.norm(s)
    u = np.cross(s, f)
    if roll:
        c, sn = math.cos(roll), math.sin(roll)
        s, u = s * c + u * sn, -s * sn + u * c
    m = np.eye(4)
    m[0, :3], m[1, :3], m[2, :3] = s, u, -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m


# ---------------------------------------------------------------- shaders
VS = """
#version 330
uniform mat4 M; uniform mat4 VP; uniform mat3 NM; uniform vec4 uvx;
in vec3 in_pos; in vec3 in_nrm; in vec2 in_uv; in vec3 in_col;
out vec3 v_w; out vec3 v_n; out vec2 v_uv; out vec3 v_c; out vec3 v_l;
void main(){
  vec4 w = M*vec4(in_pos, 1.0);
  v_w = w.xyz; v_n = normalize(NM*in_nrm); v_uv = in_uv*uvx.zw + uvx.xy; v_c = in_col; v_l = in_pos;
  gl_Position = VP*w;
}
"""

FS = """
#version 330
#define MAXP %d
uniform vec3 cam; uniform mat4 V;
uniform vec3 sun_dir; uniform vec3 sun_col; uniform vec3 amb_top; uniform vec3 amb_bot;
uniform vec2 ramp; uniform float sh_dark;
uniform int np_; uniform vec4 Pp[MAXP]; uniform vec4 Pc[MAXP];
uniform sampler2DShadow shmap; uniform mat4 SVP; uniform float sh_soft; uniform int has_sh;
uniform sampler2D tex; uniform int tmode; uniform int wuv; uniform float wsc;
uniform vec3 tint; uniform vec3 emit; uniform float spec; uniform float shin; uniform float rim; uniform vec3 rim_col;
uniform float recv; uniform float edges; uniform float oid; uniform float gloss_rim; uniform float unlit;
uniform int kind; uniform sampler2D faceT; uniform sampler2D hairT; uniform vec3 skin; uniform float face_k;
uniform vec2 face_off; uniform float hair_on; uniform float face_on;
uniform vec3 fog_col; uniform float fog_d; uniform float fog_start; uniform float fog_max;
uniform float alpha_mul; uniform vec2 mramp; uniform float sh_amt; uniform float cut_mode;
uniform float hk_on; uniform vec3 hk_dir; uniform vec3 hk_lit; uniform vec3 hk_sh; uniform vec2 hk_ramp;
uniform vec3 hk_skin;
in vec3 v_w; in vec3 v_n; in vec2 v_uv; in vec3 v_c; in vec3 v_l;
layout(location=0) out vec4 o_col;
layout(location=1) out vec4 o_nrm;
const vec2 PD[12] = vec2[](vec2(-0.326,-0.406),vec2(-0.840,-0.074),vec2(-0.696,0.457),vec2(-0.203,0.621),
 vec2(0.962,-0.195),vec2(0.473,-0.480),vec2(0.519,0.767),vec2(0.185,-0.893),vec2(0.507,0.064),vec2(0.896,0.412),
 vec2(-0.322,-0.933),vec2(-0.792,-0.598));
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
float shadow(vec3 w, vec3 n){
  vec4 p = SVP*vec4(w + n*0.01, 1.0); p.xyz = p.xyz*0.5 + 0.5;
  if (p.x<0.0||p.x>1.0||p.y<0.0||p.y>1.0||p.z>1.0) return 1.0;
  float b = 0.0008 + 0.002*(1.0 - max(dot(n, sun_dir), 0.0));
  float s = 0.0; vec2 ts = vec2(sh_soft/%d.0);
  float r = hash(gl_FragCoord.xy)*6.2831; mat2 rot = mat2(cos(r),-sin(r),sin(r),cos(r));
  for (int i=0;i<12;i++) s += texture(shmap, vec3(p.xy + rot*PD[i]*ts, p.z - b));
  return s/12.0;
}
vec3 srgb2lin(vec3 c){ return pow(max(c, vec3(0.0)), vec3(2.2)); }   // MSAA can extrapolate colours below 0
vec3 tri_tex(vec3 w, vec3 N){
  vec3 a = abs(N); vec3 c;
  if (a.z > a.x && a.z > a.y) c = texture(tex, w.xy*wsc).rgb;
  else if (a.x > a.y) c = texture(tex, w.yz*wsc).rgb;
  else c = texture(tex, w.xz*wsc).rgb;
  return c;
}
void main(){
  vec3 N = normalize(v_n); if (!gl_FrontFacing) N = -N;
  vec3 Vv = normalize(cam - v_w);
  vec3 alb = srgb2lin(v_c*tint); vec3 E = emit; float a_out = 1.0;
  if (tmode==1){ vec3 tx = wuv==1 ? tri_tex(v_w, N) : texture(tex, v_uv).rgb; alb *= srgb2lin(tx); }
  if (tmode==2){ E += srgb2lin(texture(tex, v_uv).rgb)*emit.r; alb = vec3(0.0); }
  if (tmode==3){ vec4 tx = texture(tex, v_uv); if (tx.a < 0.5) discard; alb *= srgb2lin(tx.rgb); }
  if (tmode==4){ vec4 tx = texture(tex, v_uv); alb = mix(alb, srgb2lin(tx.rgb), tx.a); }
  float ink_here = 0.0; float fa_ = 0.0; vec3 fcol = vec3(0.0);
  if (kind==1){                       // ball head: skin, painted hair (equirect), face decal (front projection)
    vec3 p = normalize(v_l);
    alb = srgb2lin(skin);
    if (hair_on > 0.5){
      float az = atan(p.x, -p.y); float pol = acos(clamp(p.z, -1.0, 1.0));
      // explicit gradients, taking the seam-free one, so there's no mip seam down the back of the head
      float ua = az/6.28318 + 0.5; float ub = fract(ua + 0.5); float hv = 1.0 - pol/3.14159;
      float ax = dFdx(ua), ay = dFdy(ua), bx = dFdx(ub), by = dFdy(ub);
      vec2 gx = vec2(abs(ax) <= abs(bx) ? ax : bx, dFdx(hv)), gy = vec2(abs(ay) <= abs(by) ? ay : by, dFdy(hv));
      vec4 hr = textureGrad(hairT, vec2(ua, hv), gx, gy);
      alb = mix(alb, srgb2lin(hr.rgb), hr.a);
    }
    if (face_on > 0.5 && p.y < 0.2){
      vec2 fuv = vec2(p.x, p.z)*face_k + 0.5 + face_off;
      vec4 f = texture(faceT, fuv);
      fa_ = f.a*smoothstep(0.2, -0.05, p.y);
      fcol = srgb2lin(f.rgb);
    }
  }
  vec3 col;
  if (unlit > 0.5){ col = alb + E; }
  else {
    float ndl = dot(N, sun_dir);
    float sh = (has_sh==1 && recv > 0.5) ? shadow(v_w, N) : 1.0;
    vec2 rp = mramp.y > mramp.x ? mramp : ramp;
    float lit = smoothstep(rp.x, rp.y, ndl);
    lit *= mix(1.0, sh, sh_amt);
    vec3 amb = mix(amb_bot, amb_top, N.z*0.5 + 0.5);
    float flum = 1.0;
    if (kind==1 && hk_on > 0.5){      // the reference's heads: warm cream where the key light falls, light blue below
      float d = dot(N, hk_dir);
      float l = smoothstep(hk_ramp.x, hk_ramp.y, d)*mix(1.0, sh, sh_amt*0.5);
      vec3 lc = mix(hk_sh, hk_lit*(0.94 + 0.06*clamp(d, 0.0, 1.0)), l);
      col = (alb/max(hk_skin, vec3(1e-3)))*lc;
      flum = clamp(dot(lc, vec3(0.3333))/max(dot(hk_lit, vec3(0.3333)), 1e-3), 0.35, 1.0);
    } else {
      col = alb*(amb + sun_col*lit);
      vec3 H = normalize(sun_dir + Vv);
      float sp = pow(max(dot(N, H), 0.0), shin);
      col += sun_col*spec*smoothstep(0.45, 0.55, sp)*lit*0.9 + sun_col*spec*sp*0.25*lit;
      float rf = pow(1.0 - max(dot(N, Vv), 0.0), 3.0);
      col += rim*rf*rim_col*(0.35 + 0.65*lit);
      flum = clamp(dot(amb + sun_col*lit, vec3(0.3333))/1.6, 0.35, 1.0);
    }
    for (int i=0;i<MAXP;i++){
      if (i>=np_) break;
      vec3 d = Pp[i].xyz - v_w; float dist = length(d); vec3 L = d/dist;
      float rr = dist/max(Pp[i].w, 0.001); float win = clamp(1.0 - rr*rr, 0.0, 1.0);
      float att = win*win/(1.0 + dist*dist*0.6);
      float dl = smoothstep(ramp.x, ramp.y, dot(N, L));
      col += alb*Pc[i].rgb*att*(0.25 + 0.75*dl);
    }
    col += E;
    if (fa_ > 0.0){                         // the face: ink stays ink, eye whites take a little of the light
      col = mix(col, fcol*flum*1.25, fa_);
    }
  }
  if (cut_mode > 0.5){ o_col = vec4(col*alpha_mul, alpha_mul); o_nrm = vec4(0.0); return; }
  float vd = -(V*vec4(v_w, 1.0)).z;
  float f = clamp((1.0 - exp(-fog_d*max(vd - fog_start, 0.0))), 0.0, fog_max);
  col = mix(col, fog_col, f);
  o_col = vec4(col*alpha_mul, vd);
  vec3 vn = normalize(mat3(V)*N);
  o_nrm = vec4(vn*0.5 + 0.5, edges > 0.5 ? 0.5 + 0.5*fract(oid*0.6180339) : 0.0);
}
""" % (MAXP, SHADOW)

# inverted-hull ink outline
OVS = """
#version 330
uniform mat4 M; uniform mat4 VP; uniform mat3 NM; uniform vec3 cam; uniform float ink_w; uniform float ink_px;
uniform float ink_max; uniform float px_k; uniform float ortho_pw;
in vec3 in_pos; in vec3 in_nrm;
out float v_vd; uniform mat4 V;
void main(){
  vec4 w = M*vec4(in_pos, 1.0);
  vec3 n = normalize(NM*in_nrm);
  float dist = length(cam - w.xyz);
  float pw = ortho_pw > 0.0 ? ortho_pw : px_k*dist;   // metres per pixel at this distance
  float wd = clamp(ink_w, ink_px*pw, ink_max*pw);
  w.xyz += n*wd;
  v_vd = -(V*w).z;
  gl_Position = VP*w;
}
"""
OFS = """
#version 330
uniform vec3 ink_col; uniform vec3 fog_col; uniform float fog_d; uniform float fog_start; uniform float fog_max;
uniform float cut_mode;
in float v_vd;
layout(location=0) out vec4 o_col;
layout(location=1) out vec4 o_nrm;
void main(){
  if (cut_mode > 0.5){ o_col = vec4(pow(ink_col, vec3(2.2)), 1.0); o_nrm = vec4(0.0); return; }
  float f = clamp((1.0 - exp(-fog_d*max(v_vd - fog_start, 0.0))), 0.0, fog_max);
  o_col = vec4(mix(pow(ink_col, vec3(2.2)), fog_col, f), v_vd);
  o_nrm = vec4(0.5, 0.5, 1.0, 0.0);
}
"""

SVS = """
#version 330
uniform mat4 M; uniform mat4 SVP; in vec3 in_pos;
void main(){ gl_Position = SVP*M*vec4(in_pos, 1.0); }
"""
SFS = """
#version 330
void main(){}
"""

# sky: a full-screen triangle at the far plane, sampling an equirectangular painting by view direction
KVS = """
#version 330
in vec2 in_p; out vec2 v_p;
void main(){ v_p = in_p; gl_Position = vec4(in_p, 1.0, 1.0); }
"""
KFS = """
#version 330
uniform mat4 IVP; uniform sampler2D skyT; uniform vec3 sun_dir; uniform vec3 sun_glow; uniform float sky_mul;
uniform float sky_yaw;
in vec2 v_p;
layout(location=0) out vec4 o_col;
layout(location=1) out vec4 o_nrm;
void main(){
  vec4 a = IVP*vec4(v_p, -1.0, 1.0); vec4 b = IVP*vec4(v_p, 1.0, 1.0);
  vec3 d = normalize(b.xyz/b.w - a.xyz/a.w);
  float az = atan(d.x, d.y) + sky_yaw; float el = asin(clamp(d.z, -1.0, 1.0));
  vec2 uv = vec2(fract(az/6.28318 + 0.5), clamp(0.5 + el/3.14159, 0.0, 1.0));
  vec3 c = pow(texture(skyT, uv).rgb, vec3(2.2))*sky_mul;
  float sd = max(dot(d, sun_dir), 0.0);
  c += sun_glow*(pow(sd, 900.0)*8.0 + pow(sd, 60.0)*0.25);
  o_col = vec4(c, 1000.0);
  o_nrm = vec4(0.5, 0.5, 1.0, 0.0);
}
"""

# sprites: alpha (mode 0), multiply (mode 1, contact shadows) and additive (mode 2, glows)
AVS = """
#version 330
uniform mat4 M; uniform mat4 VP; uniform mat4 V;
in vec3 in_pos; in vec2 in_uv; in vec3 in_col;
out vec2 v_uv; out vec3 v_c; out float v_vd;
void main(){ vec4 w = M*vec4(in_pos, 1.0); v_uv = in_uv; v_c = in_col; v_vd = -(V*w).z; gl_Position = VP*w; }
"""
AFS = """
#version 330
uniform int amode; uniform sampler2D tex; uniform int has_tex; uniform vec4 acol; uniform float soft;
in vec2 v_uv; in vec3 v_c; in float v_vd;
layout(location=0) out vec4 o_col;
layout(location=1) out vec4 o_nrm;
void main(){
  vec4 c = has_tex==1 ? texture(tex, v_uv) : vec4(1.0);
  if (has_tex==0){ float r = length(v_uv*2.0 - 1.0); c.a = soft > 0.0 ? smoothstep(1.0, 1.0 - soft, r) : 1.0; }
  c.rgb = pow(c.rgb, vec3(2.2));
  c *= acol; c.rgb *= v_c;
  if (amode==0) o_col = vec4(c.rgb, c.a);
  else if (amode==1) o_col = vec4(0.0, 0.0, 0.0, c.a);
  else o_col = vec4(c.rgb*c.a, 0.0);
  o_nrm = vec4(0.0);
}
"""

# cut-out cards: corners in view space, the atlas texture, the scene's light as a tint, fog by the card's depth
CVS = """
#version 400
uniform mat4 P; uniform vec3 c0; uniform vec3 cx; uniform vec3 cy; uniform vec4 uvr;
in vec2 in_p;
out vec2 v_uv; out float v_vd;
void main(){
  vec3 vp = c0 + cx*in_p.x + cy*in_p.y;
  v_uv = mix(uvr.xy, uvr.zw, in_p); v_vd = -vp.z;
  gl_Position = P*vec4(vp, 1.0);
}
"""
CFS = """
#version 400
uniform sampler2D cutT; uniform vec3 light;
uniform vec3 fog_col; uniform float fog_d; uniform float fog_start; uniform float fog_max;
in vec2 v_uv; in float v_vd;
layout(location=0) out vec4 o_col;
layout(location=1) out vec4 o_nrm;
void main(){
  vec4 c = texture(cutT, v_uv);
  float dz = fract(dot(gl_FragCoord.xy, vec2(0.7548777, 0.5698403)));
  int n = int(clamp(floor(c.a*4.0 + dz), 0.0, 4.0));
  if (n == 0) discard;
  gl_SampleMask[0] = (1 << n) - 1;
  vec3 col = c.rgb/max(c.a, 1e-3)*light;
  float f = clamp((1.0 - exp(-fog_d*max(v_vd - fog_start, 0.0))), 0.0, fog_max);
  o_col = vec4(mix(col, fog_col, f), v_vd);
  o_nrm = vec4(0.0);
}
"""

# screen-space ink on silhouettes, creases and object boundaries of everything flagged edges=1
EVS = KVS
EFS = """
#version 330
uniform sampler2D colT; uniform sampler2D nrmT; uniform vec2 px; uniform float thick; uniform vec3 ink_col;
uniform float dthr; uniform float nthr; uniform float edge_amt;
in vec2 v_p;
out vec4 o;
const vec2 D[8] = vec2[](vec2(1,0),vec2(-1,0),vec2(0,1),vec2(0,-1),vec2(0.707,0.707),vec2(-0.707,0.707),
                         vec2(0.707,-0.707),vec2(-0.707,-0.707));
void main(){
  vec2 uv = v_p*0.5 + 0.5;
  vec4 c = texture(colT, uv); vec4 n = texture(nrmT, uv);
  float e = 0.0;
  if (n.a > 0.01){
    vec3 nc = n.xyz*2.0 - 1.0;
    for (int i=0;i<8;i++){
      vec2 o2 = uv + D[i]*thick*px;
      float d2 = texture(colT, o2).a; vec4 n2 = texture(nrmT, o2);
      float rel = (d2 - c.a)/max(c.a, 0.05);
      e = max(e, smoothstep(dthr, dthr*1.8, rel));
      if (n2.a > 0.01){
        float nd = 1.0 - dot(nc, n2.xyz*2.0 - 1.0);
        e = max(e, smoothstep(nthr, nthr*1.6, nd));
        e = max(e, step(0.004, abs(n2.a - n.a))*step(abs(rel), 0.08)*0.9);
      }
    }
  }
  float fade = clamp(1.0 - (c.a - 40.0)/80.0, 0.0, 1.0);
  float card = (n.b < 0.25 && n.a < 0.01) ? -1.0 : 1.0;      // cut-out cards write a zero normal
  o = vec4(mix(c.rgb, pow(ink_col, vec3(2.2)), e*edge_amt*fade), c.a*card);
}
"""


def _set(prog, name, val):
    if name in prog:
        prog[name].value = val


def _write(prog, name, data):
    if name in prog:
        prog[name].write(data)


def _fmt(prog, attrs):
    """A vertex format for the interleaved pos/nrm/uv/col buffer that skips attributes the program lacks."""
    sizes = dict(in_pos=3, in_nrm=3, in_uv=2, in_col=3)
    parts, names = [], []
    for a in ('in_pos', 'in_nrm', 'in_uv', 'in_col'):
        if a in attrs and a in prog:
            parts.append(f'{sizes[a]}f')
            names.append(a)
        else:
            parts.append(f'{sizes[a] * 4}x')
    return ' '.join(parts), names              # trailing padding kept: it sets the 44-byte stride


class Mesh:
    def __init__(self, r, m):
        self.r = r
        self.cap_v = self.cap_i = 0
        self.vbo = self.ibo = None
        self.upload(m)

    def upload(self, m):
        r = self.r
        p = np.asarray(m['pos'], np.float64)
        if len(p):
            lo, hi = p.min(0), p.max(0)
            self.center = (lo + hi) / 2
            self.radius = float(np.linalg.norm(hi - lo) / 2)
        else:
            self.center, self.radius = np.zeros(3), 0.0
        data = np.hstack([m['pos'], m['nrm'], m['uv'], m['col']]).astype('f4')
        idx = np.ascontiguousarray(m['idx'], dtype='i4')
        nv, ni = len(data), idx.size
        if self.vbo is None or nv > self.cap_v or ni > self.cap_i:
            self.cap_v, self.cap_i = max(nv, 3), max(ni, 3)
            self.vbo = r.ctx.buffer(reserve=self.cap_v * 44)
            self.ibo = r.ctx.buffer(reserve=self.cap_i * 4)
            self.vao = {}
            for key, prog, attrs in (('main', r.prog, ('in_pos', 'in_nrm', 'in_uv', 'in_col')),
                                     ('ink', r.oprog, ('in_pos', 'in_nrm')), ('sh', r.sprog, ('in_pos',)),
                                     ('spr', r.aprog, ('in_pos', 'in_uv', 'in_col'))):
                fmt, names = _fmt(prog, attrs)
                self.vao[key] = r.ctx.vertex_array(prog, [(self.vbo, fmt, *names)], index_buffer=self.ibo,
                                                   index_element_size=4)
        self.vbo.write(data.tobytes())
        self.ibo.write(idx.tobytes())
        self.n = ni
        self.bound = (m['pos'].min(0), m['pos'].max(0))

    def draw(self, key):
        if self.n:
            self.vao[key].render(vertices=self.n)


class Renderer:
    def __init__(self, w=1080, h=1920, msaa=MSAA, shadow=SHADOW):
        self.w, self.h = w, h
        self.ctx = c = moderngl.create_standalone_context(backend='egl')
        self.prog = c.program(vertex_shader=VS, fragment_shader=FS)
        self.oprog = c.program(vertex_shader=OVS, fragment_shader=OFS)
        self.sprog = c.program(vertex_shader=SVS, fragment_shader=SFS)
        self.kprog = c.program(vertex_shader=KVS, fragment_shader=KFS)
        self.aprog = c.program(vertex_shader=AVS, fragment_shader=AFS)
        self.eprog = c.program(vertex_shader=EVS, fragment_shader=EFS)
        self.cprog = c.program(vertex_shader=CVS, fragment_shader=CFS)
        self.quadvbo = c.buffer(np.array([0, 0, 1, 0, 0, 1, 1, 1], 'f4').tobytes())
        self.cvao = c.vertex_array(self.cprog, [(self.quadvbo, '2f', 'in_p')])
        self._atlas = None
        self.rb_c = c.renderbuffer((w, h), 4, samples=msaa, dtype='f2')
        self.rb_n = c.renderbuffer((w, h), 4, samples=msaa, dtype='f1')
        self.rb_d = c.depth_renderbuffer((w, h), samples=msaa)
        self.ms = c.framebuffer([self.rb_c, self.rb_n], self.rb_d)
        self.ms_c = c.framebuffer([self.rb_c])
        self.ms_n = c.framebuffer([self.rb_n])
        self.t_c = c.texture((w, h), 4, dtype='f2')
        self.t_n = c.texture((w, h), 4, dtype='f1')
        for t in (self.t_c, self.t_n):
            t.filter = (moderngl.NEAREST, moderngl.NEAREST)
            t.repeat_x = t.repeat_y = False
        self.f_c = c.framebuffer([self.t_c])
        self.f_n = c.framebuffer([self.t_n])
        self.t_o = c.texture((w, h), 4, dtype='f2')
        self.f_o = c.framebuffer([self.t_o])
        self.shtex = c.depth_texture((shadow, shadow))
        self.shtex.compare_func = '<='
        self.shtex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.shtex.repeat_x = self.shtex.repeat_y = False
        self.shfbo = c.framebuffer(depth_attachment=self.shtex)
        tri = np.array([-1, -1, 3, -1, -1, 3], 'f4')
        self.trivbo = c.buffer(tri.tobytes())
        self.kvao = c.vertex_array(self.kprog, [(self.trivbo, '2f', 'in_p')])
        self.evao = c.vertex_array(self.eprog, [(self.trivbo, '2f', 'in_p')])
        self.meshes, self.textures = {}, {}
        self.white = c.texture((1, 1), 4, bytes([255, 255, 255, 255]))
        self.clear_tex = c.texture((1, 1), 4, bytes([0, 0, 0, 0]))
        _set(self.prog, 'tex', 0)
        _set(self.prog, 'shmap', 1)
        _set(self.prog, 'faceT', 2)
        _set(self.prog, 'hairT', 3)
        _set(self.kprog, 'skyT', 0)
        _set(self.aprog, 'tex', 0)
        _set(self.eprog, 'colT', 0)
        _set(self.eprog, 'nrmT', 1)
        _set(self.cprog, 'cutT', 0)

    # -------------------------------------------------------- assets
    def mesh(self, name, m=None):
        """Uploads mesh m under name (or replaces it); with m=None returns whether it exists."""
        if m is None:
            return name in self.meshes
        if name in self.meshes:
            self.meshes[name].upload(m)
        else:
            self.meshes[name] = Mesh(self, m)
        return name

    def texture(self, name, img=None, repeat=True, mip=True, nearest=False, aniso=8.0):
        if img is None:
            return name in self.textures
        img = np.ascontiguousarray(np.asarray(img)[::-1])
        if img.ndim == 2:
            img = np.dstack([img] * 3)
        if img.shape[2] == 3:
            img = np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])
        t = self.ctx.texture((img.shape[1], img.shape[0]), 4, img.astype(np.uint8).tobytes())
        t.repeat_x = t.repeat_y = repeat
        if nearest:
            t.filter = (moderngl.NEAREST, moderngl.NEAREST)
        elif mip:
            t.build_mipmaps()
            t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
            try:
                t.anisotropy = float(aniso)
            except Exception:
                pass
        if name in self.textures:
            self.textures[name].release()
        self.textures[name] = t
        return name

    # -------------------------------------------------------- per-item draws (main and cut-out passes)
    def _draw_item(self, pr, k, item, env, edges_default):
        mesh, M, mat = item
        M = np.asarray(M, 'f4')
        if abs(np.linalg.det(M[:3, :3].astype(np.float64))) < 1e-14:
            return
        _write(pr, 'M', M.T.tobytes())
        _write(pr, 'NM', np.linalg.inv(M[:3, :3]).T.astype('f4').T.tobytes())
        tx = mat.get('tex')
        (self.textures[tx] if tx else self.white).use(0)
        _set(pr, 'tmode', int(mat.get('tmode', 1 if tx else 0)))
        _set(pr, 'wuv', 1 if mat.get('wsc') else 0)
        _set(pr, 'wsc', float(mat.get('wsc', 1.0)))
        _set(pr, 'uvx', tuple(map(float, mat.get('uvx', (0, 0, 1, 1)))))
        _set(pr, 'tint', tuple(map(float, mat.get('tint', (1, 1, 1)))))
        _set(pr, 'emit', tuple(map(float, mat.get('emit', (0, 0, 0)))))
        _set(pr, 'spec', float(mat.get('spec', 0.0)))
        _set(pr, 'shin', float(mat.get('shin', 40.0)))
        _set(pr, 'rim', float(mat.get('rim', env.get('rim', 0.0))))
        _set(pr, 'rim_col', tuple(map(float, mat.get('rim_col', env.get('rim_col', (1.0, 0.95, 0.85))))))
        _set(pr, 'recv', 1.0 if mat.get('recv', True) else 0.0)
        _set(pr, 'unlit', 1.0 if mat.get('unlit') else 0.0)
        _set(pr, 'edges', float(mat.get('edges', edges_default)))
        _set(pr, 'oid', float(mat.get('oid', k + 1)))
        _set(pr, 'alpha_mul', float(mat.get('alpha', 1.0)))
        _set(pr, 'mramp', tuple(map(float, mat.get('ramp', (0.0, 0.0)))))
        _set(pr, 'sh_amt', float(mat.get('sh_amt', 1.0)))
        kind = 1 if mat.get('head') else 0
        _set(pr, 'kind', kind)
        if kind:
            hd = mat['head']
            (self.textures[hd['face']] if hd.get('face') else self.clear_tex).use(2)
            (self.textures[hd['hair']] if hd.get('hair') else self.clear_tex).use(3)
            _set(pr, 'face_on', 1.0 if hd.get('face') else 0.0)
            _set(pr, 'hair_on', 1.0 if hd.get('hair') else 0.0)
            _set(pr, 'skin', tuple(map(float, hd.get('skin', (0.96, 0.96, 0.95)))))
            _set(pr, 'face_k', float(hd.get('face_k', 0.5)))
            _set(pr, 'face_off', tuple(map(float, hd.get('face_off', (0.0, 0.0)))))
        self.meshes[mesh].draw('main')

    def _visible(self, items, VP, margin=1.15):
        """Indices of the items whose bounding spheres touch the view frustum (Gribb-Hartmann planes)."""
        Pl = np.array([VP[3] + VP[0], VP[3] - VP[0], VP[3] + VP[1], VP[3] - VP[1], VP[3] + VP[2], VP[3] - VP[2]])
        Pl /= np.linalg.norm(Pl[:, :3], axis=1, keepdims=True)
        out = []
        for i, (mesh, M, mat) in enumerate(items):
            me = self.meshes.get(mesh)
            if me is None:
                continue
            M = np.asarray(M, np.float64)
            c = M[:3, :3] @ me.center + M[:3, 3]
            sc = max(np.linalg.norm(M[:3, 0]), np.linalg.norm(M[:3, 1]), np.linalg.norm(M[:3, 2]))
            r = me.radius * sc * margin + mat.get('ink', 0.0) * 4 + 0.05
            if np.all(Pl[:, :3] @ c + Pl[:, 3] > -r):
                out.append(i)
        return out

    def _draw_ink(self, op, items, env, res):
        c = self.ctx
        c.enable(moderngl.CULL_FACE)
        c.front_face = 'ccw'
        c.cull_face = 'front'
        for mesh, M, mat in items:
            ink = mat.get('ink', 0.0)
            if not ink:
                continue
            M = np.asarray(M, 'f4')
            sc = abs(np.linalg.det(M[:3, :3].astype(np.float64))) ** (1 / 3)
            if sc < 1e-7:
                continue
            _write(op, 'M', M.T.tobytes())
            _write(op, 'NM', np.linalg.inv(M[:3, :3]).T.astype('f4').T.tobytes())
            _set(op, 'ink_w', float(ink))
            _set(op, 'ink_px', float(mat.get('ink_px', 2.2) * res))
            _set(op, 'ink_max', float(mat.get('ink_max', 22.0) * res))
            _set(op, 'ink_col', tuple(map(float, mat.get('ink_col', env.get('ink', INK)))))
            self.meshes[mesh].draw('ink')
        c.disable(moderngl.CULL_FACE)

    # -------------------------------------------------------- cut-outs
    def _render_atlas(self, jobs):
        """Draws every cut-out job into its own rectangle of the atlas with a level orthographic camera and the job's
        studio light, then resolves the atlas into a texture. job: items, V, P (4x4), rect (x, y, w, h px), eye,
        sun_dir, env (studio light), pw (metres per atlas px), res (ink px scale)."""
        c = self.ctx
        if self._atlas is None:
            S = ATLAS
            rb_c = c.renderbuffer((S, S), 4, samples=MSAA, dtype='f2')
            rb_d = c.depth_renderbuffer((S, S), samples=MSAA)
            ms = c.framebuffer([rb_c], rb_d)
            t = c.texture((S, S), 4, dtype='f2')
            t.filter = (moderngl.LINEAR, moderngl.LINEAR)
            t.repeat_x = t.repeat_y = False
            self._atlas = (ms, t, c.framebuffer([t]))
        ms, t, ft = self._atlas
        ms.use()
        c.enable(moderngl.DEPTH_TEST)
        c.depth_func = '<'
        c.disable(moderngl.BLEND)
        pr, op = self.prog, self.oprog
        _set(pr, 'cut_mode', 1.0)
        _set(pr, 'has_sh', 0)
        _set(pr, 'np_', 0)
        _set(pr, 'fog_d', 0.0)
        _set(op, 'cut_mode', 1.0)
        _set(op, 'fog_d', 0.0)
        for j in jobs:
            x, y, w, h = j['rect']
            x0, y0 = max(0, x - 1), max(0, y - 1)        # clear a 1 px border too: filtering reads it at the edges
            cr = (x0, y0, min(ATLAS, x + w + 1) - x0, min(ATLAS, y + h + 1) - y0)
            ms.scissor = cr
            ms.clear(0.0, 0.0, 0.0, 0.0, depth=1.0, viewport=cr)
            ms.scissor = (x, y, w, h)
            ms.viewport = (x, y, w, h)
            VP = (np.asarray(j['P']) @ np.asarray(j['V'])).astype('f4').T.tobytes()
            Vf = np.asarray(j['V'], 'f4').T.tobytes()
            e = j['env']
            _write(pr, 'VP', VP)
            _write(pr, 'V', Vf)
            _set(pr, 'cam', tuple(map(float, j['eye'])))
            _set(pr, 'sun_dir', tuple(map(float, j['sun_dir'])))
            _set(pr, 'sun_col', tuple(map(float, e['sun_col'])))
            _set(pr, 'amb_top', tuple(map(float, e['amb_top'])))
            _set(pr, 'amb_bot', tuple(map(float, e['amb_bot'])))
            _set(pr, 'ramp', tuple(map(float, e.get('ramp', (-0.05, 0.25)))))
            c.disable(moderngl.CULL_FACE)
            for k, it in enumerate(j['items']):
                self._draw_item(pr, k, it, dict(rim=0.0), 1.0)
            _write(op, 'VP', VP)
            _write(op, 'V', Vf)
            _set(op, 'cam', tuple(map(float, j['eye'])))
            _set(op, 'px_k', 0.0)
            _set(op, 'ortho_pw', float(j['pw']))
            self._draw_ink(op, j['items'], e, j['res'])
        ms.scissor = None
        ms.viewport = (0, 0, ATLAS, ATLAS)
        _set(pr, 'cut_mode', 0.0)
        _set(op, 'cut_mode', 0.0)
        _set(op, 'ortho_pw', 0.0)
        c.copy_framebuffer(ft, ms)
        return t

    def _draw_cards(self, cards, P, env, atlas):
        c = self.ctx
        cp = self.cprog
        _write(cp, 'P', np.asarray(P, 'f4').T.tobytes())
        _set(cp, 'fog_col', tuple(map(float, env.get('fog_col', (0.7, 0.8, 0.95)))))
        _set(cp, 'fog_d', float(env.get('fog_d', 0.0)))
        _set(cp, 'fog_start', float(env.get('fog_start', 0.0)))
        _set(cp, 'fog_max', float(env.get('fog_max', 1.0)))
        atlas.use(0)
        c.disable(moderngl.CULL_FACE)
        c.disable(moderngl.BLEND)
        for cd in cards:
            _set(cp, 'c0', tuple(map(float, cd['c0'])))
            _set(cp, 'cx', tuple(map(float, cd['cx'])))
            _set(cp, 'cy', tuple(map(float, cd['cy'])))
            _set(cp, 'uvr', tuple(map(float, cd['uvr'])))
            _set(cp, 'light', tuple(map(float, cd['light'])))
            self.cvao.render(moderngl.TRIANGLE_STRIP)

    # -------------------------------------------------------- frame
    def render(self, items, cam, env, sprites=(), lamps=(), cutouts=()):
        """items: [(mesh, M, mat), ...]; cam: dict(eye, target, fov, roll, near, far);
        env: dict(sun_dir, sun_col, amb_top, amb_bot, sky (texture), sky_mul, sky_yaw, sun_glow, fog_col, fog_d,
        fog_start, fog_max, ramp, shadow=dict(center, radius, soft), edges, ink, edge_px, edge_dthr, edge_nthr);
        sprites: [(mesh, M, dict(mode 'alpha'|'mul'|'add', tex, col, a, soft)), ...]; lamps: [dict(pos, col, range)];
        cutouts: [dict(job=..., card=...)] from stage.plan_cutouts (people drawn flat and stood in as cards).
        Returns float32 (h, w, 4): linear RGB and view depth (m) in A (negative on cut-out cards)."""
        c = self.ctx
        w, h = self.w, self.h
        V = look_at(cam['eye'], cam['target'], cam.get('up', (0, 0, 1)), cam.get('roll', 0.0))
        P = perspective(cam['fov'], w / h, cam.get('near', 0.05), cam.get('far', 400.0))
        VP = P @ V
        VPf = VP.astype('f4').T.tobytes()
        Vf = V.astype('f4').T.tobytes()
        eye = tuple(map(float, cam['eye']))
        px_k = 2 * math.tan(math.radians(cam['fov']) / 2) / h
        sd = np.asarray(env.get('sun_dir', (0.4, -0.5, 0.75)), float)
        sd /= np.linalg.norm(sd)
        atlas = self._render_atlas([cu['job'] for cu in cutouts]) if cutouts else None
        # ---- shadow map
        has_sh = 0
        shc = env.get('shadow')
        if shc:
            ctr = np.asarray(shc.get('center', cam['target']), float)
            rad = float(shc.get('radius', 6.0))
            SV = look_at(ctr + sd * rad * 3, ctr, (0, 0, 1) if abs(sd[2]) < 0.97 else (0, 1, 0))
            SP = ortho(rad, 0.1, rad * 6)
            SVP = SP @ SV
            self.shfbo.use()
            self.shfbo.clear(depth=1.0)
            c.enable(moderngl.DEPTH_TEST)
            c.disable(moderngl.BLEND)
            c.disable(moderngl.CULL_FACE)
            _write(self.sprog, 'SVP', SVP.astype('f4').T.tobytes())
            for mesh, M, mat in items:
                if mat.get('cast', True) and not mat.get('unlit'):
                    _write(self.sprog, 'M', np.asarray(M, 'f4').T.tobytes())
                    self.meshes[mesh].draw('sh')
            has_sh = 1
            SVPb = (np.array([[.5, 0, 0, .5], [0, .5, 0, .5], [0, 0, .5, .5], [0, 0, 0, 1]]) @ SVP) * 0 + SVP
            _write(self.prog, 'SVP', SVPb.astype('f4').T.tobytes())
            _set(self.prog, 'sh_soft', float(shc.get('soft', 2.0)))
        _set(self.prog, 'has_sh', has_sh)
        self.shtex.use(1)
        # ---- main pass
        self.ms.use()
        self.ms.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
        c.enable(moderngl.DEPTH_TEST)
        c.depth_func = '<'
        c.disable(moderngl.BLEND)
        c.disable(moderngl.CULL_FACE)
        pr = self.prog
        _write(pr, 'VP', VPf)
        _write(pr, 'V', Vf)
        _set(pr, 'cam', eye)
        _set(pr, 'sun_dir', tuple(map(float, sd)))
        _set(pr, 'sun_col', tuple(map(float, env.get('sun_col', (2.2, 2.0, 1.8)))))
        _set(pr, 'amb_top', tuple(map(float, env.get('amb_top', (0.45, 0.55, 0.75)))))
        _set(pr, 'amb_bot', tuple(map(float, env.get('amb_bot', (0.30, 0.26, 0.22)))))
        _set(pr, 'ramp', tuple(map(float, env.get('ramp', (-0.05, 0.25)))))
        hk = env.get('head_key')
        _set(pr, 'hk_on', 1.0 if hk else 0.0)
        if hk:
            # the key light on heads comes from the camera's upper left and front, measured on the reference
            s_, b_ = V[0, :3].astype(np.float64), V[2, :3].astype(np.float64)
            s_[2] = 0.0
            b_[2] = max(b_[2], 0.0) * 0.5
            s_ /= max(np.linalg.norm(s_), 1e-6)
            b_ /= max(np.linalg.norm(b_), 1e-6)
            cx, cy, cz = hk.get('cam', (-0.38, 0.72, 0.58))
            d = cx * s_ + cy * np.array([0, 0, 1.0]) + cz * b_
            d /= np.linalg.norm(d)
            _set(pr, 'hk_dir', tuple(map(float, d)))
            _set(pr, 'hk_lit', tuple(map(float, hk['lit'])))
            _set(pr, 'hk_sh', tuple(map(float, hk['shade'])))
            _set(pr, 'hk_ramp', tuple(map(float, hk.get('ramp', (0.1, 0.42)))))
            _set(pr, 'hk_skin', tuple(map(float, hk['skin'])))
        _set(pr, 'fog_col', tuple(map(float, env.get('fog_col', (0.7, 0.8, 0.95)))))
        _set(pr, 'fog_d', float(env.get('fog_d', 0.0)))
        _set(pr, 'fog_start', float(env.get('fog_start', 0.0)))
        _set(pr, 'fog_max', float(env.get('fog_max', 1.0)))
        Pp = np.zeros((MAXP, 4), 'f4')
        Pc = np.zeros((MAXP, 4), 'f4')
        for i, l in enumerate(list(lamps)[:MAXP]):
            Pp[i, :3] = l['pos']
            Pp[i, 3] = l.get('range', 6.0)
            Pc[i, :3] = np.asarray(l['col'], float) * l.get('energy', 1.0)
        _set(pr, 'np_', min(len(lamps), MAXP))
        _write(pr, 'Pp', Pp.tobytes())
        _write(pr, 'Pc', Pc.tobytes())
        edges_default = float(env.get('edges', 1.0))
        _set(pr, 'cut_mode', 0.0)
        vis = self._visible(items, VP)
        order = sorted(vis, key=lambda i: np.linalg.norm(np.asarray(items[i][1])[:3, 3] - cam['eye']))
        for k in order:
            self._draw_item(pr, k, items[k], env, edges_default)
        items_vis = [items[k] for k in vis]
        # ---- ink outlines (inverted hull: back faces pushed out along the normals)
        op = self.oprog
        _write(op, 'VP', VPf)
        _write(op, 'V', Vf)
        _set(op, 'cam', eye)
        _set(op, 'px_k', float(px_k))
        _set(op, 'fog_col', tuple(map(float, env.get('fog_col', (0.7, 0.8, 0.95)))))
        _set(op, 'fog_d', float(env.get('fog_d', 0.0)))
        _set(op, 'fog_start', float(env.get('fog_start', 0.0)))
        _set(op, 'fog_max', float(env.get('fog_max', 1.0)))
        c.enable(moderngl.CULL_FACE)
        c.front_face = 'ccw'
        c.cull_face = 'front'
        _set(op, 'ortho_pw', 0.0)
        _set(op, 'cut_mode', 0.0)
        self._draw_ink(op, items_vis, env, w / 1080.0)
        # ---- cut-out cards (people)
        if cutouts:
            self.ms.use()
            self._draw_cards([cu['card'] for cu in cutouts], P, env, atlas)
        c.disable(moderngl.CULL_FACE)
        # ---- sky
        if env.get('sky'):
            c.depth_func = '<='
            IVP = np.linalg.inv(VP).astype('f4')
            _write(self.kprog, 'IVP', IVP.T.tobytes())
            _set(self.kprog, 'sun_dir', tuple(map(float, sd)))
            _set(self.kprog, 'sun_glow', tuple(map(float, env.get('sun_glow', (1.0, 0.9, 0.7)))))
            _set(self.kprog, 'sky_mul', float(env.get('sky_mul', 1.0)))
            _set(self.kprog, 'sky_yaw', float(env.get('sky_yaw', 0.0)))
            self.textures[env['sky']].use(0)
            self.kvao.render()
            c.depth_func = '<'
        # ---- sprites
        if sprites:
            ap = self.aprog
            _write(ap, 'VP', VPf)
            _write(ap, 'V', Vf)
            c.enable(moderngl.BLEND)
            self.ms.depth_mask = False
            for mesh, M, sp in sprites:
                mode = sp.get('mode', 'alpha')
                if mode == 'alpha':
                    c.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA, moderngl.ZERO, moderngl.ONE)
                elif mode == 'mul':
                    c.blend_func = (moderngl.ZERO, moderngl.ONE_MINUS_SRC_ALPHA, moderngl.ZERO, moderngl.ONE)
                else:
                    c.blend_func = (moderngl.ONE, moderngl.ONE, moderngl.ZERO, moderngl.ONE)
                _set(ap, 'amode', {'alpha': 0, 'mul': 1, 'add': 2}[mode])
                tx = sp.get('tex')
                (self.textures[tx] if tx else self.white).use(0)
                _set(ap, 'has_tex', 1 if tx else 0)
                col = tuple(map(float, sp.get('col', (1, 1, 1)))) + (float(sp.get('a', 1.0)),)
                _set(ap, 'acol', col)
                _set(ap, 'soft', float(sp.get('soft', 0.6)))
                _write(ap, 'M', np.asarray(M, 'f4').T.tobytes())
                if sp.get('nodepth'):
                    c.disable(moderngl.DEPTH_TEST)
                self.meshes[mesh].draw('spr')
                if sp.get('nodepth'):
                    c.enable(moderngl.DEPTH_TEST)
            self.ms.depth_mask = True
            c.disable(moderngl.BLEND)
        # ---- resolve and screen-space ink
        c.copy_framebuffer(self.f_c, self.ms_c)
        c.copy_framebuffer(self.f_n, self.ms_n)
        self.f_o.use()
        c.disable(moderngl.DEPTH_TEST)
        ep = self.eprog
        self.t_c.use(0)
        self.t_n.use(1)
        _set(ep, 'px', (1.0 / w, 1.0 / h))
        _set(ep, 'thick', float(env.get('edge_px', EDGE_PX) * w / 1080.0))
        _set(ep, 'ink_col', tuple(map(float, env.get('ink', INK))))
        _set(ep, 'dthr', float(env.get('edge_dthr', 0.04)))
        _set(ep, 'nthr', float(env.get('edge_nthr', 0.35)))
        _set(ep, 'edge_amt', float(env.get('edge_amt', 1.0)))
        self.evao.render()
        raw = self.f_o.read(components=4, dtype='f2')
        return np.frombuffer(raw, np.float16).reshape(h, w, 4)[::-1].astype(np.float32)
