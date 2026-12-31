// Moving-camera ray tracer for glossy marbles on baked sets. SIMD kernels; the host is host.cpp.
#include "embree4/rtcore.isph"

#define MF 24
#define SF 10
typedef float<3> float3;

struct Scn {
  RTCScene st, dy;
  uniform float* uniform V; uniform float* uniform N; uniform float* uniform UV; uniform float* uniform VC;
  uniform int* uniform T; uniform int* uniform TM; uniform int* uniform TG;
  uniform float* uniform amb; uniform float* uniform key;
  uniform float* uniform tmp;
  uniform float* uniform mats; uniform float* uniform glow;
  uniform float* uniform bulbs;
  uniform int nv, nt, nsT, nsV, G, nb, nglow;
  uniform float gain[4];
  uniform float kd[3], kc[3], ku[3], kv[3];
  uniform float ktan, hl;
  // sky
  uniform int skymode; uniform float sky0[3], sky1[3], aur[3]; uniform float stars, moon;
  // marbles
  uniform int nm; uniform float* uniform mp; uniform float* uniform ms; uniform float* uniform mq;
  uniform float* uniform cube; uniform float* uniform mkey;
  // 3D occlusion grid, 2D shadow grid
  uniform int gx, gy, gz; uniform float gmin[3]; uniform float gcs, aoR; uniform int* uniform gst; uniform int* uniform git;
  uniform int hx, hy; uniform float hmin[2]; uniform float hcs, tmaxk; uniform int* uniform hst; uniform int* uniform hit_;
  uniform int npl; uniform float* uniform pl;
  uniform float cam[3], fw[3], rt[3], up[3]; uniform float tanx, tany;
  uniform float fogc[3]; uniform float fogd; uniform float fogz0, fogzh;
  uniform float t;
  uniform float* uniform tex; uniform int tw, th;
  uniform int W, H;
  uniform float aostr;
  uniform float dynoff;      // how far off the surface those rays start (raise it if round parts show a dashed shadow line)
  uniform int glassm;        // 1 when some marbles are clear glass (pattern 7): their shadows are tinted and carry a bright spot
  uniform int dynkey;        // >0: sun shadows of the set and its moving parts are traced per pixel with this many rays, instead of baked
};

static inline float3 L3(uniform float* uniform a, int i) { float3 r = {a[3*i], a[3*i+1], a[3*i+2]}; return r; }
static inline float dot(float3 a, float3 b) { return a.x*b.x + a.y*b.y + a.z*b.z; }
static inline float3 norm(float3 a) { return a * rsqrt(max(1e-20f, dot(a, a))); }
static inline float3 cross(float3 a, float3 b) { float3 r = {a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x}; return r; }
static inline float3 mk(float x, float y, float z) { float3 r = {x, y, z}; return r; }
static inline uniform float3 mku(uniform const float* uniform a) { uniform float3 r = {a[0], a[1], a[2]}; return r; }
static inline float sat(float x) { return clamp(x, 0.0f, 1.0f); }
static inline float smooth(float a, float b, float x) { float t = sat((x - a) / (b - a)); return t*t*(3 - 2*t); }
static inline float fracf(float x) { return x - floor(x); }
static inline float3 mix3(float3 a, float3 b, float t) { return a + (b - a) * t; }
static inline float stepf(float e, float x) { return x < e ? 0.0f : 1.0f; }
static inline float3 min3(float3 a, float m) { return mk(min(a.x, m), min(a.y, m), min(a.z, m)); }
static inline float square_(float x) { return x*x; }
static inline float lum(float3 c) { return 0.2126f*c.x + 0.7152f*c.y + 0.0722f*c.z; }

static inline unsigned int hashu(unsigned int x) {
  x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x;
}
static inline float h01(unsigned int x) { return (hashu(x) >> 8) * (1.0f / 16777216.0f); }
static inline float hash2(int x, int y) { return h01((unsigned int)x * 0x8da6b343U ^ (unsigned int)y * 0xd8163841U); }
static inline float hash3(int x, int y, int z) { return h01((unsigned int)x * 0x8da6b343U ^ (unsigned int)y * 0xd8163841U ^ (unsigned int)z * 0xcb1ab31fU); }
static float vnoise(float x, float y) {
  float fx = floor(x), fy = floor(y); int ix = (int)fx, iy = (int)fy;
  float u = x - fx, v = y - fy; u = u*u*(3-2*u); v = v*v*(3-2*v);
  float a = hash2(ix, iy), b = hash2(ix+1, iy), c = hash2(ix, iy+1), d = hash2(ix+1, iy+1);
  return a + (b-a)*u + (c-a)*v + (a-b-c+d)*u*v;
}
static inline float fbm(float x, float y) { return 0.55f*vnoise(x, y) + 0.3f*vnoise(x*2.13f+7, y*2.13f+3) + 0.15f*vnoise(x*4.7f+1, y*4.7f+9); }

static inline float yper(float x, float y, uniform float L, uniform float f, uniform int oct) {   // noise that repeats every L metres in y
  float q = y - floor(y/L)*L; float a = oct > 1 ? fbm(x*f, q*f) : vnoise(x*f, q*f); uniform float w = min(5.0f, L*0.3f);
  cif (q > L - w) { float b = oct > 1 ? fbm(x*f, (q - L)*f) : vnoise(x*f, (q - L)*f); a = a + (b - a)*smooth(L - w, L, q); }
  return a;
}

static inline float3 rainbow(float h) {      // 0..1 round the colour wheel, linear light, strong colours
  float x = fracf(h)*6; float r = sat(abs(x - 3) - 1), g = sat(2 - abs(x - 2)), b = sat(2 - abs(x - 4));
  return mk(0.012f + 0.95f*r*r, 0.012f + 0.78f*g*g, 0.012f + 0.95f*b*b);
}

static float3 sky(uniform Scn* uniform S, float3 d) {
  float3 z = mku(S->sky0), h = mku(S->sky1);
  float e = max(0.0f, d.z);
  float k0 = max(0.0f, 1 - e); float k = k0*k0*k0;
  float3 c = mix3(z, h, k);
  if (d.z < 0) c = h * (1 + 0.6f * d.z);
  if (S->skymode == 2) {     // a summer day: deep blue overhead, a pale horizon, small clouds
    float k1 = exp(-e*5.5f); c = mix3(z, h, k1);
    cif (d.z > 0.015f) {
      float q = 1/(d.z + 0.06f); float n = fbm(d.x*q*1.6f + 3, d.y*q*1.6f), n2 = fbm(d.x*q*4.1f, d.y*q*4.1f + 7);
      float cl = smooth(0.50f, 0.78f, n*0.75f + n2*0.30f) * smooth(0.015f, 0.12f, d.z);
      c = mix3(c, mk(1.0f, 1.0f, 1.02f)*(h.x + h.y + h.z)*0.42f, cl*0.9f);
    }
    return c;
  }
  if (S->skymode == 3) {     // a white studio with two big windows, seen in the reflections
    cif (d.z > 0.12f) {
      float u = d.x/d.z, v = d.y/d.z; float w = 0.05f; float g = 0;
      float a = smooth(-1.75f, -1.75f + w, u)*smooth(-0.35f, -0.35f - w, u)*smooth(0.10f, 0.10f + w, v)*smooth(1.60f, 1.60f - w, v);
      a *= (1 - smooth(0.07f, 0.04f, abs(u + 1.05f)))*(1 - smooth(0.07f, 0.04f, abs(v - 0.85f)));
      float b = smooth(0.70f, 0.70f + w, u)*smooth(1.90f, 1.90f - w, u)*smooth(-1.3f, -1.3f + w, v)*smooth(0.9f, 0.9f - w, v)*0.55f;
      c = c + (a + b)*S->stars*mk(1.0f, 0.985f, 0.95f);
    }
    return c;
  }
  if (S->skymode == 1) {
    // stars
    if (S->stars > 0) {
      cif (d.z > 0.02f) {
        float u = atan2(d.y + 1e-7f, d.x + 1e-7f) * 46.0f * sqrt(max(0.0f, 1 - d.z*d.z) + 0.05f), v = asin(clamp(d.z, -1.0f, 1.0f)) * 46.0f;
        int iu = (int)floor(u), iv = (int)floor(v);
        float r = hash2(iu, iv);
        float cx = 0.25f + 0.5f*hash2(iu+917, iv), cy = 0.25f + 0.5f*hash2(iu, iv+331);
        float dx = u - iu - cx, dy = v - iv - cy;
        float s = exp(-(dx*dx + dy*dy) * 260.0f) * (r > 0.72f ? (r - 0.72f) * 3.5f : 0);
        s *= 0.75f + 0.25f * sin(S->t * (2 + 3*r) + 40*r);
        c = c + mk(0.9f, 0.95f, 1.1f) * (s * S->stars * smooth(0.02f, 0.25f, d.z));
      }
    }
    // aurora curtains
    if (S->aur[0] + S->aur[1] + S->aur[2] > 0) {
      cif (d.z > 0.0f) {
        float a = atan2(d.y + 1e-7f, d.x + 1e-7f);
        float el = asin(clamp(d.z, -1.0f, 1.0f));
        float w = 0.32f + 0.10f*sin(a*2.3f + S->t*0.10f) + 0.05f*sin(a*5.1f - S->t*0.16f);
        float q = (el - w) * 5.0f;
        float curt = q > 0 ? exp(-q*1.6f) : exp(q*14.0f);
        float ray = 0.55f + 0.45f*vnoise(a*24.0f + S->t*0.35f, 3.0f) ;
        float3 g = mku(S->aur);
        float3 pk = mk(g.y*0.55f, g.x*0.3f, g.y*0.75f);
        c = c + mix3(g, pk, sat(q*0.7f)) * (curt * ray * (0.6f + 0.4f*sin(a*1.4f + 1.0f)));
      }
    }
    if (S->moon > 0) {
      float3 L = mku(S->kd); float m = dot(d, L);
      c = c + mk(1.0f, 0.96f, 0.88f) * (S->moon * (smooth(0.9990f, 0.9993f, m) * 3 + 0.35f*pow(max(0.0f, m), 220.0f) + 0.10f*pow(max(0.0f, m), 24.0f)));
    }
  }
  return c;
}

static inline void initray(RTCRayHit& r, float3 o, float3 d, float tn, float tf) {
  r.ray.org_x = o.x; r.ray.org_y = o.y; r.ray.org_z = o.z; r.ray.tnear = tn;
  r.ray.dir_x = d.x; r.ray.dir_y = d.y; r.ray.dir_z = d.z; r.ray.time = 0;
  r.ray.tfar = tf; r.ray.mask = -1; r.ray.id = 0; r.ray.flags = 0;
  r.hit.geomID = RTC_INVALID_GEOMETRY_ID; r.hit.primID = RTC_INVALID_GEOMETRY_ID; r.hit.instID[0] = RTC_INVALID_GEOMETRY_ID;
}

// kind: 0 miss, 1 triangle, 2 marble
static void trace(uniform Scn* uniform S, float3 o, float3 d, float tn, float tf, uniform bool coh,
                  int& kind, int& prim, float& u, float& v, float& t) {
  RTCRayHit rh; initray(rh, o, d, tn, tf);
  uniform RTCIntersectArguments args; rtcInitIntersectArguments(&args);
  args.flags = coh ? RTC_RAY_QUERY_FLAG_COHERENT : RTC_RAY_QUERY_FLAG_INCOHERENT;
  rtcIntersectV(S->st, &rh, &args);
  kind = 0; prim = -1; u = 0; v = 0;
  if (rh.hit.geomID != RTC_INVALID_GEOMETRY_ID) { kind = 1; prim = rh.hit.primID; u = rh.hit.u; v = rh.hit.v; }
  if (S->dy != NULL) {
    rh.hit.geomID = RTC_INVALID_GEOMETRY_ID;
    rtcIntersectV(S->dy, &rh, &args);
    if (rh.hit.geomID != RTC_INVALID_GEOMETRY_ID) {
      if (rh.hit.geomID == 0) { kind = 1; prim = rh.hit.primID + S->nsT; u = rh.hit.u; v = rh.hit.v; }
      else { kind = 2; prim = rh.hit.primID; }
    }
  }
  t = rh.ray.tfar;
}

struct Surf { float3 P, N, alb, emis, E; float spec, metal, K, rough; float glass; int id; };

static float3 beech(float a, float b, float p0, float dist, float3 light, float3 dark) {
  float g0 = fbm(a*0.35f*p0 + 40, b*2.6f*p0), g1 = vnoise(a*1.1f*p0 + 45, b*26*p0), g2 = vnoise(a*2.6f*p0 + 43, b*88*p0);
  float ring = 0.5f + 0.5f*sin((b*5.0f + g0*3.4f)*p0*4.2f);
  float3 c = mix3(light, dark, sat(0.10f + 0.50f*ring*ring + 0.30f*(g1 - 0.4f)));
  float fleck = smooth(0.74f, 0.90f, vnoise(a*7.5f*p0 + 60, b*52*p0)) * sat(1.4f - dist*0.16f);     // beech's little dark ticks
  return c * (0.93f + 0.13f*g2*sat(1.3f - dist*0.12f)) * (1 - 0.24f*fleck);
}

static void texture(uniform Scn* uniform S, int type, int m, float a, float b, float3 P, float3 V, float dist, Surf& s) {
  const uniform float* uniform M = S->mats;
  float p0 = M[m*MF+12], p1 = M[m*MF+13], p2 = M[m*MF+14], p3 = M[m*MF+15];
  float3 c2 = {M[m*MF+18], M[m*MF+19], M[m*MF+20]};
  foreach_unique (ty in type) {
    if (ty == 1) {          // candy stripe
      float f = fracf(a*p0 + b*p1);
      float w = 0.02f + dist*0.0015f*(abs(p0)+abs(p1));
      float k = smooth(0.0f, w, f) - smooth(0.5f, 0.5f + w, f);
      s.alb = mix3(s.alb, c2, sat(k));
    } else if (ty == 2) {   // wallpaper: faint chevrons in columns
      float x = a / p0; float f = fracf(x) - 0.5f; float ix = floor(x);
      float y = b / p0 * 1.6f + abs(f) * 1.6f;
      float g = fracf(y);
      float w = 0.05f + dist*0.004f;
      float line = (smooth(0.0f, w, g) - smooth(0.16f, 0.16f+w, g)) + 0.6f*(smooth(0.30f, 0.30f+w, g) - smooth(0.36f, 0.36f+w, g));
      float edge = 1 - smooth(0.0f, 0.03f + dist*0.003f, 0.5f - abs(f));
      float fade = sat(1.25f - dist*0.045f);
      s.alb = mix3(s.alb, c2, sat((line + edge*0.8f) * p2 * fade));
      float g1 = fbm(a*0.7f, b*0.7f);
      s.alb = s.alb * (0.86f + 0.24f*g1);
      s.alb = s.alb * (1 - p3 * (1 - smooth(0.0f, 0.5f, b)) * (0.35f + 0.65f*fbm(a*3, b*1.2f)));
    } else if (ty == 3) {   // carpet
      float fade = sat(1.3f - dist*0.10f);
      float n = vnoise(a*p0, b*p0) * 0.6f + vnoise(a*p0*2.3f, b*p0*2.3f)*0.4f;
      float n2 = fbm(a*0.6f + 3, b*0.6f);
      s.alb = s.alb * ((1 + (n - 0.5f)*p1*fade) * (0.80f + 0.36f*n2));
    } else if (ty == 4) {   // ceiling tiles
      float fx = fracf(a/p0), fy = fracf(b/p1);
      float w = 0.012f + dist*0.0009f;
      float e = min(min(fx, 1-fx)*p0, min(fy, 1-fy)*p1);
      float ln = 1 - smooth(w, w*1.8f, e);
      float n = vnoise(a*70, b*70);
      s.alb = s.alb * (1 - 0.10f*sat(1.2f - dist*0.15f)*(n > 0.72f ? 1.0f : 0.0f)) * (0.92f + 0.12f*hash2((int)floor(a/p0), (int)floor(b/p1)));
      s.alb = mix3(s.alb, c2, ln * 0.75f);
    } else if (ty == 5) {   // wood planks along a, width p0
      float r = b / p0; float ir = floor(r); float fr = r - ir;
      float off = hash2((int)ir, 5) * p1; float q = (a + off) / p1; float iq = floor(q); float fq = q - iq;
      float hh = hash2((int)ir, (int)iq + 77);
      float gr = fbm(a*1.7f + hh*31, b*26 + hh*17);
      float gr2 = vnoise(a*6 + hh*11, b*110);
      float3 c = mix3(s.alb, c2, sat(0.15f + 0.75f*gr + 0.25f*(hh - 0.5f)));
      c = c * (0.88f + 0.2f*gr2*sat(1.2f - dist*0.12f) + 0.22f*(hh - 0.5f));
      float w = 0.0035f + dist*0.0006f;
      float e = min(min(fr, 1-fr)*p0, min(fq, 1-fq)*p1);
      s.alb = c * (0.45f + 0.55f*smooth(0.0f, w*2, e));
    } else if (ty == 6) {   // brick p0 x p1
      float r = b / p1; float ir = floor(r); float fr = r - ir;
      float q = a / p0 + 0.5f*fracf(ir*0.5f)*2*0.5f; float iq = floor(q); float fq = q - iq;
      float hh = hash2((int)ir, (int)iq);
      float w = p2 + dist*0.0006f;
      float e = min(min(fr, 1-fr)*p1, min(fq, 1-fq)*p0);
      float3 c = s.alb * (0.72f + 0.5f*hh) * (0.86f + 0.28f*vnoise(a*42, b*42));
      s.alb = mix3(c2, c, smooth(w*0.6f, w*1.4f, e));
    } else if (ty == 7) {   // dots
      float x = a/p0, y = b/p0; float iy = floor(y); x += 0.5f*fracf(iy*0.5f)*2*0.5f;
      float dx = fracf(x) - 0.5f, dy = fracf(y) - 0.5f; float r = sqrt(dx*dx+dy*dy);
      s.alb = mix3(s.alb, c2, 1 - smooth(p1, p1 + 0.03f + dist*0.004f, r));
    } else if (ty == 8) {   // little snowflakes
      float x = a/p0, y = b/p0; float iy = floor(y); x += 0.5f*fracf(iy*0.5f)*2*0.5f;
      float dx = fracf(x) - 0.5f, dy = fracf(y) - 0.5f; float r = sqrt(dx*dx+dy*dy); float an = atan2(dy, dx);
      float sx = abs(fracf(an*(6/(2*PI)) + 0.5f) - 0.5f) * (2*PI/6);
      float along = r*cos(sx), side = r*sin(sx);
      float aw = 0.018f + dist*0.004f;
      float arm = (1 - smooth(0.022f, 0.022f+aw, side)) * (1 - smooth(0.36f, 0.36f+aw, along));
      float br = abs(side - (along - 0.17f)*0.8f); float br2 = abs(side - (along - 0.26f)*0.8f);
      float tw = (1 - smooth(0.016f, 0.016f+aw, br)) * stepf(0.17f, along) * (1 - smooth(0.09f, 0.10f, side));
      float tw2 = (1 - smooth(0.016f, 0.016f+aw, br2)) * stepf(0.26f, along) * (1 - smooth(0.06f, 0.07f, side));
      s.alb = mix3(s.alb, c2, sat(max(arm, max(tw, tw2))));
    } else if (ty == 9) {   // plaid
      float x = fracf(a/p0), y = fracf(b/p0); float w = 0.02f + dist*0.004f;
      float bx = smooth(0.30f, 0.30f+w, x) - smooth(0.70f, 0.70f+w, x), by = smooth(0.30f, 0.30f+w, y) - smooth(0.70f, 0.70f+w, y);
      float lx = smooth(0.08f, 0.08f+w, x) - smooth(0.12f, 0.12f+w, x), ly = smooth(0.08f, 0.08f+w, y) - smooth(0.12f, 0.12f+w, y);
      s.alb = mix3(s.alb, c2, 0.45f*(bx + by));
      s.alb = mix3(s.alb, mk(0.85f, 0.62f, 0.16f), sat(0.8f*(lx + ly)));
    } else if (ty == 10) {  // square tiles
      float x = a/p0, y = b/p0; float fx = fracf(x), fy = fracf(y); float w = p1 + dist*0.0009f;
      float e = min(min(fx, 1-fx), min(fy, 1-fy))*p0;
      float hh = hash2((int)floor(x), (int)floor(y));
      float k = smooth(w*0.6f, w*1.5f, e);
      s.alb = mix3(c2, s.alb * (0.90f + 0.14f*hh), k); s.spec = s.spec * k;
    } else if (ty == 11) {  // snow
      float n = fbm(P.x*0.9f, P.y*0.9f + P.z*0.7f);
      s.alb = s.alb * (0.90f + 0.12f*n);
      cif (dist < 14) {
        float cs = 0.020f + dist*0.0030f;
        int ix = (int)floor(P.x/cs), iy = (int)floor(P.y/cs), iz = (int)floor(P.z/cs);
        float h = hash3(ix, iy, iz);
        float g = fracf(h*57 + V.x*3.1f + V.y*4.3f + V.z*2.7f);
        float sp = (g > 0.988f ? 1.0f : 0.0f) * sat(1.3f - dist*0.09f) * p0;
        s.emis = s.emis + (s.E + mku(S->kc)*s.K) * (sp * 2.2f);
      }
      float n2 = vnoise(P.x*11, P.y*11 + P.z*9), n3 = vnoise(P.x*27+5, P.y*27 + P.z*22);
      s.alb = s.alb * (1 + (0.09f*(n2 - 0.5f) + 0.09f*(n3 - 0.5f)) * sat(1.2f - dist*0.06f));
    } else if (ty == 12) {  // ice sheet with a painted-over-time image: tex = (paint time, mask, r, g, b)
      float n = fbm(P.x*0.8f, P.y*0.8f);
      float n2 = fbm(P.x*3.2f + 9, P.y*3.2f);
      float cr = abs(vnoise(P.x*0.9f + n2*0.7f, P.y*0.9f) - 0.5f);
      float3 c = mix3(s.alb, c2, sat(n*1.2f - 0.1f));
      c = c + mk(0.10f, 0.13f, 0.15f) * ((1 - smooth(0.0f, 0.012f + dist*0.0015f, cr)) * 0.8f);
      s.alb = c;
      cif (S->tex != NULL && abs(a) < 1 && abs(b) < 1) {
        float fx = (a*0.5f + 0.5f) * (S->tw - 1), fy = (b*0.5f + 0.5f) * (S->th - 1);
        int ix = clamp((int)fx, 0, S->tw - 2), iy = clamp((int)fy, 0, S->th - 2);
        float wx = fx - ix, wy = fy - iy;
        float3 em = {0, 0, 0}; float cov = 0;
        for (uniform int q = 0; q < 4; q++) {
          int jj = ((iy + (q >> 1)) * S->tw + ix + (q & 1)) * 5;
          float w = ((q & 1) ? wx : 1 - wx) * ((q >> 1) ? wy : 1 - wy);
          float age = S->t - S->tex[jj];
          float on = smooth(0.0f, 0.10f, age) * S->tex[jj+1];
          float hot = 1 + 2.2f*exp(-max(age, 0.0f)*1.6f);
          em = em + mk(S->tex[jj+2], S->tex[jj+3], S->tex[jj+4]) * (w*on*hot); cov += w*on;
        }
        s.emis = s.emis + em * p0;
        s.alb = mix3(s.alb, mk(0.8f, 0.85f, 0.9f), 0.5f*cov);
      }
    } else if (ty == 13) {  // peppermint swirl: a,b local xy
      float r = sqrt(a*a + b*b); float an = atan2(b, a) / (2*PI) * p0 + r*p1;
      float f = fracf(an); float w = (0.004f + dist*0.0012f) * p0 / max(0.15f, 6.28f*r) ;
      w = clamp(w, 0.01f, 0.25f);
      float k = smooth(0.0f, w, f) - smooth(0.5f, 0.5f + w, f);
      s.alb = mix3(s.alb, c2, sat(k));
    } else if (ty == 14) {  // knit
      float x = a/p0, y = b/p0; float fx = abs(fracf(x) - 0.5f); float f = fracf(y + fx*1.1f);
      float k = 0.65f + 0.35f*smooth(0.0f, 0.35f, f)*(1 - smooth(0.75f, 1.0f, f)); k *= 0.85f + 0.3f*smooth(0.0f, 0.12f, fx);
      s.alb = s.alb * k;
    } else if (ty == 15) {  // checker
      int k = ((int)floor(a/p0) + (int)floor(b/p0)) & 1;
      if (k) s.alb = c2;
      float e = min(min(fracf(a/p0), 1 - fracf(a/p0)), min(fracf(b/p0), 1 - fracf(b/p0))) * p0;
      s.alb = s.alb * (0.75f + 0.25f*smooth(0.0f, 0.008f + dist*0.0008f, e));
    } else if (ty == 16) {  // gingerbread
      float n = vnoise(P.x*30 + P.z*11, P.y*30 + P.z*23), m2 = fbm(P.x*3 + P.z, P.y*3 + P.z*2);
      s.alb = s.alb * (0.82f + 0.28f*m2) * (1 - 0.25f*(n > 0.78f ? 1.0f : 0.0f)*sat(1.2f - dist*0.05f));
    } else if (ty == 21) {  // a painted wall: colour bands along (p0, p1) in x, z that repeat, and light rings from S->tex = rows of x, z, time, r, g, b, size, 0
      float q = fracf(P.x*p0 + P.z*p1)*6; int iq = (int)q; float fq = q - iq; fq = fq*fq*(3 - 2*fq);
      const uniform float C[7][3] = {{0.95f,0.030f,0.20f},{0.96f,0.105f,0.020f},{1.0f,0.175f,0.012f},{0.93f,0.045f,0.16f},{0.42f,0.030f,0.60f},{0.11f,0.075f,0.80f},{0.95f,0.030f,0.20f}};
      s.alb = mk(C[iq][0], C[iq][1], C[iq][2])*(1 - fq) + mk(C[iq+1][0], C[iq+1][1], C[iq+1][2])*fq;
      if (S->tex != NULL) {
        for (uniform int j = 0; j < S->tw; j++) {
          uniform float* uniform h = S->tex + 8*j; uniform float age = S->t - h[2];
          if (age > 0 && age < 6.5f) {
            float dx = P.x - h[0], dz = P.z - h[1]; float r2 = dx*dx + dz*dz; uniform float R = h[6];
            cif (r2 < 16.0f*R*R) {
              float r = sqrt(r2); uniform float grow = 1 - exp(-age/0.10f), life = exp(-age/0.42f), keep_ = min(1.0f, (6.5f - age)*0.8f);
              uniform float rr = 3.3f*R*(1 - exp(-age/0.36f)); float edge = R*grow;
              float disc_ = 1 - smooth(edge - 0.05f*R - dist*0.0012f, edge, r);
              float3 hc = mk(h[3], h[4], h[5]);
              s.alb = mix3(s.alb, hc, disc_*0.88f*keep_) * (1 + 0.35f*disc_*smooth(edge - 0.12f*R, edge - 0.04f*R, r));
              float ring = exp(-square_((r - rr)/(0.030f*R + 0.028f*rr))) * life;
              s.emis = s.emis + hc*(ring*1.05f + exp(-r2/(1.7f*R*R))*life*0.42f) + mk(1, 0.9f, 0.8f)*(ring*0.10f);
            }
          }
        }
      }
    } else if (ty == 23) {  // a toy track that lights up piece by piece: a = distance along it, S->tex = cells of p1 metres from p0 on, each (time it lights, r, g, b)
      float x = (a - p0)/p1; int ix = clamp((int)x, 0, S->tw - 1);
      float age = S->t - S->tex[4*ix]; float3 hc = mk(S->tex[4*ix+1], S->tex[4*ix+2], S->tex[4*ix+3]);
      float on = smooth(0.0f, 0.035f, age); float3 hot = hc*(1.7f*exp(-max(age, 0.0f)*4.2f) + 0.10f) + mk(1, 0.95f, 0.85f)*(0.8f*exp(-max(age, 0.0f)*22));
      s.alb = mix3(s.alb, hc, on); s.emis = hot*on;
    } else if (ty == 24) {  // a round rug: rings of c2 every p0 metres out to p1
      float r = sqrt(a*a + b*b); float f = fracf(r/p0); float k = smooth(0.0f, 0.04f, f) - smooth(0.42f, 0.46f, f);
      s.alb = mix3(s.alb, c2, k*(1 - smooth(p1, p1 + 0.1f, r))) * (0.90f + 0.2f*vnoise(a*6, b*6)*sat(1.3f - dist*0.02f));
    } else if (ty == 20) {  // carved beech: a runs along the grain and repeats every p1 metres (0: never), b across; p0 = how fine
      float3 c = beech(a, b, p0, dist, s.alb, c2);
      if (p1 > 0) {
        float q = a - floor(a/p1)*p1; float w = min(6.0f, p1*0.3f);
        c = beech(q, b, p0, dist, s.alb, c2);
        cif (q > p1 - w) c = mix3(c, beech(q - p1, b, p0, dist, s.alb, c2), smooth(p1 - w, p1, q));
      }
      s.alb = c;
    } else if (ty == 19) {  // beach and shallow sea in one: a = height of the sand over the still water, p0 = loop seconds, p1 = loop metres
      float L_ = p1;
      foreach_unique (Lp in L_) {
        float ph = 2*PI*S->t/p0;
        float tide = 0.030f*sin(3*ph + P.x*0.35f) + 0.05f*(yper(P.x, P.y, Lp, 0.55f, 1) - 0.5f);
        float ha = a - tide;
        float n1 = yper(P.x, P.y, Lp, 0.8f, 2), n2 = yper(P.x + 31, P.y, Lp, 9.0f, 1), n3 = yper(P.x + 7, P.y, Lp, 34.0f, 1);
        float fine = sat(1.25f - dist*0.045f);
        float rip = sin(P.x*2.3f + P.y*(2*PI*floor(Lp*0.62f)/Lp) + n1*21.0f);
        float3 sand = s.alb * (0.84f + 0.22f*n1 + (0.14f*(n2 - 0.5f) + 0.26f*(n3 - 0.5f))*fine + 0.030f*rip*fine);
        sand = sand * (0.60f + 0.40f*smooth(0.01f, 0.22f, ha));                       // wet sand is darker
        float dp = max(0.0f, -ha); float under = smooth(0.012f, -0.012f, ha);
        // light bent by the ripples: a net of bright lines on the bottom
        float wx = yper(P.x + 0.10f*sin(2*ph), P.y, Lp, 1.1f, 1), wy = yper(P.x + 13, P.y, Lp, 1.1f, 1);
        float v1 = yper(P.x + 1.1f*wx + 0.12f*sin(3*ph), P.y + 0.9f*wy + 0.12f*cos(3*ph), Lp, 1.55f, 1), v2 = yper(P.x + 5 - 1.0f*wy + 0.10f*cos(4*ph), P.y + 1.1f*wx - 0.10f*sin(4*ph), Lp, 2.3f, 1);
        float ca = min(abs(v1 - 0.5f), abs(v2 - 0.5f)); float net = 0.55f*exp(-ca*ca/0.0011f) + 0.55f*exp(-ca/0.06f);
        sand = sand * (1 + under*(net*1.15f*exp(-dp*0.55f) - 0.10f)*sat(1.5f - dist*0.022f));
        float3 kk = mk(exp(-dp*2.6f), exp(-dp*0.62f), exp(-dp*0.55f));
        float3 sea = mk(sand.x*kk.x, sand.y*kk.y + 0.30f*(1 - kk.y), sand.z*kk.z + 0.36f*(1 - kk.z)) ;
        float3 cc = mix3(sand, sea, under);
        // foam where the water thins out, sliding with the tide
        float fb = yper(P.x, P.y + 0.2f*sin(ph), Lp, 3.4f, 2);
        float foam = under * (1 - smooth(0.0f, 0.085f + 0.10f*(fb - 0.4f), dp)) * smooth(0.28f, 0.52f, fb + 0.20f*(1 - smooth(0.0f, 0.03f, dp)));
        foam = max(foam, 0.75f*under*smooth(0.60f, 0.72f, fb)*exp(-square_(dp - 0.17f)/0.0012f));
        s.alb = mix3(cc, mk(0.92f, 0.95f, 0.95f), sat(foam));
        float g1 = yper(P.x + 0.15f*sin(2*ph) + 0.12f, P.y, Lp, 2.1f, 1) - yper(P.x + 0.15f*sin(2*ph) - 0.12f, P.y, Lp, 2.1f, 1), g2 = yper(P.x, P.y + 0.15f*cos(2*ph) + 0.12f, Lp, 2.1f, 1) - yper(P.x, P.y + 0.15f*cos(2*ph) - 0.12f, Lp, 2.1f, 1);
        s.N = norm(s.N + mk(g1, g2, 0) * (0.34f * under * (1 - sat(foam))));
        s.spec = 0.045f * under * (1 - 0.8f*sat(foam));
      }
    } else if (ty == 17) {  // water: moving ripples for the reflection
      float e1 = sin(P.x*2.1f + S->t*0.9f) + sin(P.y*2.7f - S->t*0.7f) + 0.6f*sin((P.x + P.y)*4.3f + S->t*1.6f);
      float e2 = cos(P.x*2.4f - S->t*0.8f) + cos(P.y*2.2f + S->t*1.0f) + 0.6f*cos((P.x - P.y)*4.9f - S->t*1.4f);
      s.N = norm(s.N + mk(e1, e2, 0) * (0.018f * p0));
    }
  }
}

static void tri_surf(uniform Scn* uniform S, int prim, float u, float v, float3 o, float3 d, float t, uniform bool full, Surf& s) {
  int i0 = S->T[3*prim], i1 = S->T[3*prim+1], i2 = S->T[3*prim+2]; int m = S->TM[prim];
  float w = 1 - u - v;
  const uniform float* uniform M = S->mats; int mb = m*MF;
  s.P = o + d*t;
  s.N = norm(L3(S->N, i0)*w + L3(S->N, i1)*u + L3(S->N, i2)*v);
  if (dot(s.N, d) > 0) s.N = s.N * -1.0f;
  float3 vc = L3(S->VC, i0)*w + L3(S->VC, i1)*u + L3(S->VC, i2)*v;
  s.alb = mk(M[mb], M[mb+1], M[mb+2]) * vc;
  s.spec = M[mb+3]; s.metal = M[mb+4]; s.rough = M[mb+11]; s.glass = M[mb+21];
  float3 E = {0, 0, 0};
  uniform int G = S->G;
  for (uniform int g = 0; g < G; g++) {
    uniform float gg = S->gain[g];
    if (gg != 0) {
      float3 e = mk(S->amb[(i0*G+g)*3], S->amb[(i0*G+g)*3+1], S->amb[(i0*G+g)*3+2])*w
               + mk(S->amb[(i1*G+g)*3], S->amb[(i1*G+g)*3+1], S->amb[(i1*G+g)*3+2])*u
               + mk(S->amb[(i2*G+g)*3], S->amb[(i2*G+g)*3+1], S->amb[(i2*G+g)*3+2])*v;
      E = E + e*gg;
    }
  }
  s.E = E;
  s.K = S->key[i0]*w + S->key[i1]*u + S->key[i2]*v;
  float3 em = {M[mb+5], M[mb+6], M[mb+7]};
  int g = (int)M[mb+8]; int gl = S->TG[prim];
  float gn = S->gain[g];
  if (gl >= 0) gn *= S->glow[gl];
  s.emis = em * vc * gn;
  int ty = (int)M[mb+10];
  s.id = m;
  cif (ty > 0) {
    float a = S->UV[2*i0]*w + S->UV[2*i1]*u + S->UV[2*i2]*v, b = S->UV[2*i0+1]*w + S->UV[2*i1+1]*u + S->UV[2*i2+1]*v;
    texture(S, ty, m, a, b, s.P, d, full ? t : t + 3, s);
  }
  if (M[mb+23] > 0) {        // a pad that takes on its colour (the vertex colour) from the middle outwards; its glow track holds the seconds since the hit
    float3 pale = mk(M[mb], M[mb+1], M[mb+2]); float age = gl >= 0 ? S->glow[gl] : 0;
    float a = S->UV[2*i0]*w + S->UV[2*i1]*u + S->UV[2*i2]*v;
    float front = (age - 0.0005f)*M[mb+23]; float on = age > 0 ? smooth(front, front - 0.22f, a) : 0;
    float ndv = abs(dot(s.N, d)); float q = ndv*1.25f + a*0.55f;             // a soft shift of hue with the angle, like soap film
    float3 film = mk(0.5f + 0.5f*cos(6.2832f*q), 0.5f + 0.5f*cos(6.2832f*(q + 0.33f)), 0.5f + 0.5f*cos(6.2832f*(q + 0.67f)));
    float3 on_ = vc * (0.80f + 0.42f*lum(film)) + film*0.075f;
    s.alb = mix3(pale, on_, on); s.spec = s.spec + (0.09f - s.spec)*on;
    s.emis = on_ * (on * (0.16f + 2.4f*exp(-age*5.5f))) + mk(1, 0.96f, 0.88f) * (age > 0 ? 2.2f*exp(-square_((a - front)/0.07f))*exp(-age*7) : 0);
  }
  float hitk = M[mb+9];
  if (hitk > 0 && gl >= 0) s.emis = s.emis + s.alb * (hitk * S->glow[gl]);
}

static inline float3 cube_eval(uniform Scn* uniform S, int i, float3 n) {
  uniform float* uniform c = S->cube; int b = i*18;
  float3 a = n*n;
  int ox = n.x > 0 ? 0 : 3, oy = n.y > 0 ? 6 : 9, oz = n.z > 0 ? 12 : 15;
  return mk(c[b+ox], c[b+ox+1], c[b+ox+2])*a.x + mk(c[b+oy], c[b+oy+1], c[b+oy+2])*a.y + mk(c[b+oz], c[b+oz+1], c[b+oz+2])*a.z;
}

static void sph_surf(uniform Scn* uniform S, int i, float3 o, float3 d, float t, Surf& s) {
  float3 c = {S->mp[4*i], S->mp[4*i+1], S->mp[4*i+2]};
  s.P = o + d*t; s.N = norm(s.P - c);
  uniform float* uniform M = S->ms; int b = i*SF;
  s.alb = mk(M[b+1], M[b+2], M[b+3]);
  float kind = M[b+7]; int pat = (int)M[b+8];
  s.metal = kind; s.spec = 0.045f; s.rough = 0; s.glass = 0;
  float ek = M[b+9]; float ff = max(0.0f, -dot(s.N, d)); s.emis = s.alb * (ek*(0.28f + 1.5f*ff*ff)) + mk(1, 0.95f, 0.85f)*(ek*0.45f*ff*ff*ff*ff*ff*ff);
  cif (pat > 0) {
    // body-frame normal = q^-1 * N
    float qx = -S->mq[4*i], qy = -S->mq[4*i+1], qz = -S->mq[4*i+2], qw = S->mq[4*i+3];
    float3 q = {qx, qy, qz}; float3 tt = cross(q, s.N) * 2.0f; float3 n = s.N + tt*qw + cross(q, tt);
    float3 c2 = {M[b+4], M[b+5], M[b+6]};
    float w = 0.02f + t*0.0022f/max(0.05f, M[b]) * 0.5f;
    foreach_unique (pt in pat) {
      if (pt == 1) {         // peppermint pinwheel
        float an = atan2(n.y, n.x)/(2*PI)*6 + n.z*0.9f; float f = fracf(an);
        float ww = min(0.3f, w*2/max(0.15f, sqrt(1 - n.z*n.z)));
        float k = smooth(0.0f, ww, f) - smooth(0.5f, 0.5f+ww, f);
        s.alb = mix3(s.alb, c2, sat(k));
      } else if (pt == 2) {  // ornament: a band with a zigzag
        float an = atan2(n.y, n.x)/(2*PI)*10; float zz = abs(fracf(an) - 0.5f)*0.28f - 0.07f;
        float k = 1 - smooth(0.045f, 0.045f + w, abs(n.z - zz));
        k = max(k, 1 - smooth(0.025f, 0.025f+w, abs(abs(n.z) - 0.27f)));
        s.alb = mix3(s.alb, c2, sat(k));
      } else if (pt == 3) {  // candy stripes round the ball
        float f = fracf(n.z*2.2f + 0.25f); float k = smooth(0.0f, w*1.5f, f) - smooth(0.5f, 0.5f+w*1.5f, f);
        s.alb = mix3(s.alb, c2, sat(k));
      } else if (pt == 4) {  // snow dots
        float k = 0;
        for (uniform int j = 0; j < 14; j++) {
          uniform float z = 1 - (j + 0.5f)*2/14.0f; uniform float r = sqrt(1 - z*z), a = j*2.39996f;
          uniform float dx = r*cos(a), dy = r*sin(a);
          k = max(k, smooth(0.955f - w*0.5f, 0.965f, n.x*dx + n.y*dy + n.z*z));
        }
        s.alb = mix3(s.alb, c2, k);
      } else if (pt == 6) {  // rainbow bands, a little twisted
        float r2 = sqrt(max(0.0f, 1 - n.z*n.z)); float an = atan2(n.y + 1e-6f, n.x + 1e-6f);
        s.alb = rainbow(n.z*0.62f + 0.10f*r2*sin(an*2 + n.z*2.2f) + 0.5f);
        float f = fracf((n.z*0.62f + 0.10f*r2*sin(an*2 + n.z*2.2f) + 0.5f)*6); float wl = min(0.4f, w*4);
        s.alb = mix3(s.alb, mk(0.86f, 0.86f, 0.86f), 0.40f*(1 - smooth(0.02f, 0.02f + wl, min(f, 1 - f))));
      } else if (pt == 5) {  // half and half
        s.alb = mix3(s.alb, c2, smooth(-w, w, n.z));
      }
    }
  }
  if (pat > 0 && ek > 0) s.emis = s.alb * (ek*(0.28f + 1.5f*ff*ff));   // a glowing marble with a pattern glows in the pattern's colours
  s.E = cube_eval(S, i, s.N);
  s.K = S->mkey[i] * max(0.0f, dot(s.N, mku(S->kd)));
  s.id = 1000 + i;
}

static inline float3 plights(uniform Scn* uniform S, float3 P, float3 N) {
  float3 r = {0, 0, 0};
  for (uniform int j = 0; j < S->npl; j++) {
    uniform float* uniform q = S->pl + 8*j;
    if (q[4] + q[5] + q[6] > 1e-4f) {
      float3 l = mk(q[0], q[1], q[2]) - P; float d2 = dot(l, l); uniform float R = q[3];
      float w = sat(1 - d2/(R*R)); float k = max(0.0f, dot(N, l)*rsqrt(d2 + 1e-6f)) * w*w / (1 + d2*12/(R*R));
      r = r + mk(q[4], q[5], q[6]) * k;
    }
  }
  return r;
}

static float3 lite(uniform Scn* uniform S, float3 o, float3 d, uniform float maxe, float& tout) {
  int kind, prim; float u, v, t; float3 c;
  trace(S, o, d, 0.0015f, 1e6f, false, kind, prim, u, v, t);
  tout = t;
  cif (kind == 0) c = sky(S, d);
  else {
    Surf s;
    cif (kind == 1) tri_surf(S, prim, u, v, o, d, t, false, s);
    else sph_surf(S, prim, o, d, t, s);
    float3 E = s.E + mku(S->kc)*s.K;
    if (S->npl > 0) E = E + plights(S, s.P, s.N);
    c = s.alb * E + min3(s.emis, maxe);
    if (S->fogd > 0) { float f = 1 - exp(-t*S->fogd); c = mix3(c, mku(S->fogc), f); }
  }
  return c;
}

static void marble_occ(uniform Scn* uniform S, float3 P, float3 N, int self, uniform bool usekey, float& ao, float& ks, float3& caus) {
  ao = 1; ks = 1; caus.x = 0; caus.y = 0; caus.z = 0;
  if (S->nm == 0) return;
  float fx = (P.x - S->gmin[0])/S->gcs, fy = (P.y - S->gmin[1])/S->gcs, fz = (P.z - S->gmin[2])/S->gcs;
  cif (fx >= 0 && fy >= 0 && fz >= 0 && fx < S->gx && fy < S->gy && fz < S->gz) {
    int c = ((int)fz * S->gy + (int)fy) * S->gx + (int)fx;
    int k = S->gst[c], e = S->gst[c+1];
    cwhile (k < e) {
      int i = S->git[k];
      if (i != self) {
        float3 vv = mk(S->mp[4*i], S->mp[4*i+1], S->mp[4*i+2]) - P; float r = S->mp[4*i+3];
        float d2 = dot(vv, vv); float R = r*S->aoR;
        float w = sat(1 - d2/(R*R));
        float ct = dot(N, vv)*rsqrt(d2 + 1e-9f);
        float o = max(0.0f, ct*0.85f + 0.15f) * min(1.0f, r*r/max(d2, r*r*0.9f)) * w;
        if (S->glassm) o *= S->ms[i*SF+8] == 7 ? 0.42f : 1.0f;
        ao *= 1 - S->aostr*o;
      }
      k++;
    }
  }
  if (usekey) {
    uniform float3 L = mku(S->kd), A = mku(S->ku), B = mku(S->kv);
    float hx = (dot(P, A) - S->hmin[0])/S->hcs, hy = (dot(P, B) - S->hmin[1])/S->hcs;
    cif (hx >= 0 && hy >= 0 && hx < S->hx && hy < S->hy) {
      int c = (int)hy * S->hx + (int)hx; int k = S->hst[c], e = S->hst[c+1];
      cwhile (k < e) {
        int i = S->hit_[k];
        if (i != self) {
          float3 vv = mk(S->mp[4*i], S->mp[4*i+1], S->mp[4*i+2]) - P; float r = S->mp[4*i+3];
          float t = dot(vv, L);
          if (t > 0 && t < S->tmaxk*r) {
            float dl = sqrt(max(0.0f, dot(vv, vv) - t*t)); float w = max(0.04f*r, t*S->ktan);
            float peak = min(1.0f, (r*r)/(w*w));
            float o = (1 - smooth(r - w, r + w, dl)) * peak * smooth(S->tmaxk*r, S->tmaxk*r*0.5f, t);
            if (S->glassm) {
              cif (S->ms[i*SF+8] == 7) {      // a glass ball gathers the sun behind it: a dim tinted shadow with a hot spot that is sharpest 1.5 radii away
                float q = t/(1.5f*r); float wc = r*(0.17f + 0.55f*abs(1 - q)); float pk = min(3.4f, 0.30f*r*r/(wc*wc));
                float3 tc = {S->ms[i*SF+1], S->ms[i*SF+2], S->ms[i*SF+3]};
                caus = caus + tc*(1.35f*pk*exp(-dl*dl/(wc*wc)) + 0.24f*o);
                o *= 0.86f;
              }
            }
            ks *= 1 - o;
          }
        }
        k++;
      }
    }
  }
}

static float3 radiance(uniform Scn* uniform S, float3 o, float3 d, float& depth, int& id) {
  float3 C = {0, 0, 0}, Tr = {1, 1, 1};
  float base = 0; bool alive = true; depth = 1e6f; id = -1;
  uniform float3 kc = mku(S->kc); uniform bool usekey = (S->kc[0] + S->kc[1] + S->kc[2]) > 0;
  uniform float3 L = mku(S->kd);
  for (uniform int seg = 0; seg < 4; seg++) {
    cif (alive) {
      int kind, prim; float u, v, t;
      trace(S, o, d, 0.001f, 1e6f, seg == 0, kind, prim, u, v, t);
      cif (kind == 0) { C = C + Tr*sky(S, d); alive = false; }
      else {
        Surf s;
        cif (kind == 1) tri_surf(S, prim, u, v, o, d, t, true, s);
        else sph_surf(S, prim, o, d, t, s);
        if (seg == 0) id = s.id;
        float cv = abs(dot(s.N, d)); float f0 = max(0.0f, 1 - cv); float fr = f0*f0*f0*f0*f0;
        bool ball = false; if (S->glassm && kind == 2) ball = S->ms[prim*SF+8] == 7;
        cif (ball) {
          float3 cc = {S->mp[4*prim], S->mp[4*prim+1], S->mp[4*prim+2]}; float rr = S->mp[4*prim+3];
          float3 tint = {S->ms[prim*SF+1], S->ms[prim*SF+2], S->ms[prim*SF+3]}, rib = {S->ms[prim*SF+4], S->ms[prim*SF+5], S->ms[prim*SF+6]};
          float F = 0.045f + 0.955f*fr;
          float3 r = d - s.N*(2*dot(d, s.N)); float tt; float3 rc = lite(S, s.P + s.N*0.001f, r, 12.0f, tt);
          float hg = 0; if (usekey) { float a = dot(r, L); hg = smooth(0.975f, 0.992f, a)*S->mkey[prim]; }
          C = C + Tr*(rc*F + kc*(hg*S->hl));
          uniform float eta = 1/1.5f; float co = -dot(d, s.N); float k = 1 - eta*eta*(1 - co*co);
          float3 d1 = norm(d*eta + s.N*(eta*co - sqrt(max(0.0f, k)))); float ch = max(0.0f, -2*dot(s.N, d1)*rr);
          // a twisted ribbon inside, so you can see it roll
          float3 qv = {-S->mq[4*prim], -S->mq[4*prim+1], -S->mq[4*prim+2]}; float qw = S->mq[4*prim+3];
          float3 a0 = s.N, a1 = d1*(ch/rr); float3 t0_ = cross(qv, a0)*2.0f, t1_ = cross(qv, a1)*2.0f;
          a0 = a0 + t0_*qw + cross(qv, t0_); a1 = a1 + t1_*qw + cross(qv, t1_);
          float op = 1; float3 rcol = {0, 0, 0};
          for (uniform int j = 0; j < 22; j++) {
            float3 q = a0 + a1*((j + 0.5f)/22); float rq = sqrt(q.x*q.x + q.y*q.y); float lim = 0.42f*sqrt(max(0.0f, 1 - q.z*q.z/0.62f));
            float an = q.z*2.6f; float e1 = q.x*sin(an) - q.y*cos(an), e2 = q.x*cos(an) + q.y*sin(an);
            float dn = (1 - smooth(0.020f, 0.060f, abs(e1 - 0.10f*sin(e2*5)))) * (1 - smooth(lim*0.86f, lim + 0.01f, rq));
            float a = 1 - exp(-dn*ch/rr*2.4f); float side = 0.72f + 0.5f*sat(q.z*0.4f + 0.5f*(e1 > 0 ? 1.0f : 0.0f));
            rcol = rcol + rib*(op*a*side); op *= 1 - a;
          }
          float3 lt = s.E*1.2f + kc*(0.45f*S->mkey[prim]);
          C = C + Tr*(1 - F)*rcol*lt;
          float dq = ch/(2*rr); float3 ab = mk(pow(max(0.02f, tint.x), dq*1.7f), pow(max(0.02f, tint.y), dq*1.7f), pow(max(0.02f, tint.z), dq*1.7f));
          C = C + Tr*(1 - F)*tint*(s.emis.x + s.emis.y + s.emis.z)*op*0.33f;
          Tr = Tr*ab*((1 - F)*op);
          float3 p2 = s.P + d1*ch; float3 n2 = norm(p2 - cc); float c2 = dot(d1, n2); float k2 = 1 - 2.25f*(1 - c2*c2);
          float3 d2 = k2 > 0 ? d1*1.5f + n2*(sqrt(max(0.0f, k2)) - 1.5f*c2) : d1 - n2*(2*c2);
          o = p2 + n2*(0.002f*rr); d = norm(d2); base += t + ch;
        } else cif (s.glass > 0) {
          float F = 0.05f + 0.75f*fr;
          float3 r = d - s.N*(2*dot(d, s.N)); float tt;
          float3 rc = lite(S, s.P + r*0.002f, r, 6.0f, tt);
          float hg = 0;
          if (usekey) { float a = dot(r, L); hg = smooth(0.985f, 0.992f, a); }
          C = C + Tr*(rc*F + kc*(hg*S->hl*0.4f) + s.emis);
          Tr = Tr * s.alb * (1 - F);
          o = s.P + d*0.0015f; base += t;
        } else {
          float ao, ks; float3 caus; int self = kind == 2 ? prim : -1;
          marble_occ(S, s.P, s.N, self, usekey, ao, ks, caus);
          if (usekey && S->dynkey > 0 && S->dy != NULL) {
            uniform float3 KA = mku(S->ku), KB = mku(S->kv); float vis = 0;
            if (kind == 1) s.K = max(0.0f, dot(s.N, L));
            cif (s.K*ks > 0.01f) {
              float3 so = s.P + s.N*S->dynoff;
              for (uniform int q = 0; q < S->dynkey; q++) {
                uniform float rr = sqrt((q + 0.5f)/S->dynkey)*S->ktan, an = q*2.39996f; uniform float3 sd = L + KA*(rr*cos(an)) + KB*(rr*sin(an));
                RTCRay ray; ray.org_x = so.x; ray.org_y = so.y; ray.org_z = so.z; ray.tnear = 0.004f; ray.dir_x = sd.x; ray.dir_y = sd.y; ray.dir_z = sd.z;
                ray.time = 0; ray.tfar = 1e6f; ray.mask = 1; ray.id = 0; ray.flags = 0;
                rtcOccludedV(S->dy, &ray);
                cif (ray.tfar >= 0 && kind == 1) rtcOccludedV(S->st, &ray);
                vis += ray.tfar >= 0 ? 1.0f : 0.0f;
              }
              ks *= vis / S->dynkey; caus = caus * (vis / S->dynkey);
            }
          }
          float3 E = s.E*ao;
          if (usekey) E = E + kc*(s.K*ks);
          if (S->glassm && usekey) E = E + kc*caus*s.K;
          if (S->npl > 0) E = E + plights(S, s.P, s.N);
          float3 col = s.alb*E + s.emis;
          float sp = s.spec;
          cif (sp > 0) {
            float F = sp + (1 - sp)*fr*(1 - 0.7f*s.rough);
            float3 r = d - s.N*(2*dot(d, s.N)); float tt;
            float3 rc = lite(S, s.P + s.N*0.001f, r, 12.0f, tt);
            float hg = 0;
            if (usekey) {
              float a = dot(r, L);
              float vis = kind == 2 ? S->mkey[max(prim, 0)]*ks : (s.K > 0.02f ? ks : 0);
              hg = smooth(0.982f - 0.03f*s.rough, 0.992f, a) * vis * min(1.0f, sp*50);     // nearly matte things barely show the sun
            }
            float occ = 0.35f + 0.65f*ao;
            float3 plast = col*(1 - F) + rc*(F*occ) + kc*(hg*S->hl);
            float3 tint = mix3(s.alb, mk(1, 1, 1), fr);
            float3 met = s.alb*E*0.28f + rc*tint*(0.92f*occ) + kc*tint*(hg*S->hl*1.6f) + s.emis;
            col = mix3(plast, met, s.metal);
          }
          float dd = base + t;
          if (S->fogd > 0) {
            float f = 1 - exp(-dd*S->fogd);
            if (S->fogzh > 0) f *= sat(1 - (s.P.z - S->fogz0)/S->fogzh);
            col = mix3(col, mku(S->fogc), f);
          }
          C = C + Tr*col; alive = false; depth = dd;
        }
      }
    }
  }
  return C;
}

export void shade(uniform Scn* uniform S, uniform int n, const uniform float px[], const uniform float py[], uniform float out[], uniform int ids[]) {
  uniform float3 cam = mku(S->cam), fw = mku(S->fw), rt = mku(S->rt), up = mku(S->up);
  foreach (i = 0 ... n) {
    float sx = (px[i]/S->W*2 - 1)*S->tanx, sy = (1 - py[i]/S->H*2)*S->tany;
    float3 d = norm(fw + rt*sx + up*sy); float3 o = cam; float dep; int id;
    float3 c = radiance(S, o, d, dep, id);
    if (dep < 1e5f) dep = dep * dot(d, fw);
    out[4*i] = c.x; out[4*i+1] = c.y; out[4*i+2] = c.z; out[4*i+3] = dep; ids[i] = id;
  }
}

// ambient cube per marble from 64 fixed directions; blended over time by the host's `keep`
export void light_marbles(uniform Scn* uniform S, uniform int a, uniform int b, const uniform float dirs[], uniform int nd,
                          const uniform int todo[], const uniform float keep[]) {
  for (uniform int q = a; q < b; q++) {
    uniform int i = todo[q];
    uniform float3 c = {S->mp[4*i], S->mp[4*i+1], S->mp[4*i+2]}; uniform float r = S->mp[4*i+3];
    uniform float3 E[6]; uniform float w[6];
    for (uniform int k = 0; k < 6; k++) { E[k].x = 0; E[k].y = 0; E[k].z = 0; w[k] = 0; }
    foreach (j = 0 ... nd) {
      float3 d = {dirs[3*j], dirs[3*j+1], dirs[3*j+2]}; float t;
      float3 L = lite(S, c + d*(r*1.01f), d, 2.5f, t);
      float cc[6] = {max(0.0f, d.x), max(0.0f, -d.x), max(0.0f, d.y), max(0.0f, -d.y), max(0.0f, d.z), max(0.0f, -d.z)};
      for (uniform int k = 0; k < 6; k++) {
        E[k].x += reduce_add(L.x*cc[k]); E[k].y += reduce_add(L.y*cc[k]); E[k].z += reduce_add(L.z*cc[k]); w[k] += reduce_add(cc[k]);
      }
    }
    uniform float kp = keep[i];
    for (uniform int k = 0; k < 6; k++) {
      uniform int o = i*18 + k*3;
      S->cube[o] = S->cube[o]*kp + (1-kp)*E[k].x/w[k]; S->cube[o+1] = S->cube[o+1]*kp + (1-kp)*E[k].y/w[k]; S->cube[o+2] = S->cube[o+2]*kp + (1-kp)*E[k].z/w[k];
    }
    // key visibility of the set over the marble's disc
    if (S->kc[0] + S->kc[1] + S->kc[2] > 0) {
      uniform float3 L = mku(S->kd), A = mku(S->ku), B = mku(S->kv); uniform float vis = 0;
      foreach (j = 0 ... 16) {
        float rr = sqrt((j + 0.5f)/16)*r*0.95f, an = j*2.39996f; float ta = S->ktan*0.7f;
        float ca = cos(an), sa = sin(an);
        float3 o = c + A*(rr*ca) + B*(rr*sa) + L*(r*0.3f); float3 d = norm(L + A*(ta*sin(an*3.1f)) + B*(ta*cos(an*2.3f)));
        RTCRay ray; ray.org_x = o.x; ray.org_y = o.y; ray.org_z = o.z; ray.tnear = r*0.05f; ray.dir_x = d.x; ray.dir_y = d.y; ray.dir_z = d.z;
        ray.time = 0; ray.tfar = 1e6f; ray.mask = -1; ray.id = 0; ray.flags = 0;
        rtcOccludedV(S->st, &ray);
        vis += reduce_add(ray.tfar >= 0 ? 1.0f/16 : 0.0f);
      }
      S->mkey[i] = S->mkey[i]*kp + (1-kp)*vis;
    } else S->mkey[i] = 0;
  }
}

// ---- baking: per-vertex light ----
export void bake_direct(uniform Scn* uniform S, uniform int a, uniform int b, uniform int ns, uniform float bulbk) {
  uniform float3 L = mku(S->kd), A = mku(S->ku), B = mku(S->kv); uniform int G = S->G;
  uniform bool usekey = (S->kc[0] + S->kc[1] + S->kc[2]) > 0;
  for (uniform int i = a; i < b; i++) {
    uniform float3 N = {S->N[3*i], S->N[3*i+1], S->N[3*i+2]}; uniform float3 P = {S->V[3*i], S->V[3*i+1], S->V[3*i+2]};
    P = P + N*0.004f;
    uniform float vis = 0; uniform float cl = N.x*L.x + N.y*L.y + N.z*L.z;
    if (usekey && cl > 0) {
      foreach (j = 0 ... ns) {
        float rr = sqrt((j + 0.5f)/ns)*S->ktan, an = (j*2.39996f) + hash2(i, 3)*6.28f;
        float3 d = norm(L + A*(rr*cos(an)) + B*(rr*sin(an)));
        RTCRay ray; ray.org_x = P.x; ray.org_y = P.y; ray.org_z = P.z; ray.tnear = 0.002f; ray.dir_x = d.x; ray.dir_y = d.y; ray.dir_z = d.z;
        ray.time = 0; ray.tfar = 1e6f; ray.mask = -1; ray.id = 0; ray.flags = 0;
        rtcOccludedV(S->st, &ray);
        vis += reduce_add(ray.tfar >= 0 ? 1.0f : 0.0f);
      }
      vis = vis/ns*cl;
    }
    S->key[i] = vis;
    for (uniform int k = 0; k < G*3; k++) S->amb[i*G*3 + k] = 0;
    // small lamps as point lights
    uniform float acc[12]; for (uniform int k = 0; k < 12; k++) acc[k] = 0;
    for (uniform int g = 0; g < G; g++) {
      uniform float r0 = 0, r1 = 0, r2 = 0;
      foreach (j = 0 ... S->nb) {
        int q = j*8;
        if ((int)S->bulbs[q+7] == g) {
          float3 l = mk(S->bulbs[q], S->bulbs[q+1], S->bulbs[q+2]) - P; float R = S->bulbs[q+3]; float d2 = dot(l, l);
          float c = dot(N, l);
          cif (c > 0 && d2 < R*R) {
            float dl = sqrt(d2); float3 d = l/dl;
            RTCRay ray; ray.org_x = P.x; ray.org_y = P.y; ray.org_z = P.z; ray.tnear = 0.002f; ray.dir_x = d.x; ray.dir_y = d.y; ray.dir_z = d.z;
            ray.time = 0; ray.tfar = max(0.003f, dl*0.92f - 0.02f); ray.mask = -1; ray.id = 0; ray.flags = 0;
            rtcOccludedV(S->st, &ray);
            float w = sat(1 - d2/(R*R)); float k = (ray.tfar >= 0 ? 1.0f : 0.0f) * c/dl / (d2 + 0.012f) * w*w * bulbk;
            r0 += reduce_add(S->bulbs[q+4]*k); r1 += reduce_add(S->bulbs[q+5]*k); r2 += reduce_add(S->bulbs[q+6]*k);
          }
        }
      }
      acc[g*3] = r0; acc[g*3+1] = r1; acc[g*3+2] = r2;
    }
    for (uniform int k = 0; k < G*3; k++) S->amb[i*G*3 + k] = min(acc[k], 6.0f);
  }
}

// one gathered bounce: tmp = direct + albedo-weighted light arriving over the hemisphere (into S->tmp)
export void bake_gather(uniform Scn* uniform S, uniform int a, uniform int b, uniform int ns, uniform int pass) {
  uniform int G = S->G;
  for (uniform int i = a; i < b; i++) {
    uniform float3 N = {S->N[3*i], S->N[3*i+1], S->N[3*i+2]}; uniform float3 P = {S->V[3*i], S->V[3*i+1], S->V[3*i+2]};
    P = P + N*0.004f;
    uniform float3 A; if (abs(N.z) < 0.9f) { A.x = N.y; A.y = -N.x; A.z = 0; } else { A.x = 0; A.y = N.z; A.z = -N.y; }
    A = A * rsqrt(A.x*A.x + A.y*A.y + A.z*A.z);
    uniform float3 B = {N.y*A.z - N.z*A.y, N.z*A.x - N.x*A.z, N.x*A.y - N.y*A.x};
    uniform float acc[12]; for (uniform int k = 0; k < 12; k++) acc[k] = 0;
    uniform float r1 = 0.0f; uniform int sd = i*7919 + pass*104729;
    foreach (j = 0 ... ns) {
      float u1 = (j + h01(sd + j*31))/ns, u2 = fracf(j*0.61803399f + h01(sd));
      float r = sqrt(u1), ph = u2*2*PI;
      float3 d = A*(r*cos(ph)) + B*(r*sin(ph)) + N*sqrt(max(0.0f, 1 - u1));
      int kind, prim; float u, v, t;
      RTCRayHit rh; initray(rh, P, d, 0.002f, 1e6f);
      rtcIntersectV(S->st, &rh);
      cif (rh.hit.geomID == RTC_INVALID_GEOMETRY_ID) {
        float3 c = sky(S, d);
        acc[0] += reduce_add(c.x); acc[1] += reduce_add(c.y); acc[2] += reduce_add(c.z);
      } else {
        int pr = rh.hit.primID; Surf s; tri_surf(S, pr, rh.hit.u, rh.hit.v, P, d, rh.ray.tfar, false, s);
        int m = S->TM[pr]; int i0 = S->T[3*pr], i1 = S->T[3*pr+1], i2 = S->T[3*pr+2]; float uu = rh.hit.u, vv = rh.hit.v; float w = 1 - uu - vv;
        int mg = (int)S->mats[m*MF+8]; float gat = S->mats[m*MF+22];
        for (uniform int g = 0; g < G; g++) {
          float3 e = mk(S->amb[(i0*G+g)*3], S->amb[(i0*G+g)*3+1], S->amb[(i0*G+g)*3+2])*w
                   + mk(S->amb[(i1*G+g)*3], S->amb[(i1*G+g)*3+1], S->amb[(i1*G+g)*3+2])*uu
                   + mk(S->amb[(i2*G+g)*3], S->amb[(i2*G+g)*3+1], S->amb[(i2*G+g)*3+2])*vv;
          if (g == 0) e = e + mku(S->kc)*s.K;
          float3 c = s.alb*e;
          if (mg == g && gat > 0) c = c + mk(S->mats[m*MF+5], S->mats[m*MF+6], S->mats[m*MF+7]);
          acc[g*3] += reduce_add(c.x); acc[g*3+1] += reduce_add(c.y); acc[g*3+2] += reduce_add(c.z);
        }
      }
    }
    for (uniform int k = 0; k < G*3; k++) S->tmp[i*G*3 + k] = acc[k]/ns;
  }
}

// tone curve and pack
export void tonemap(uniform int n, const uniform float r[], const uniform float g[], const uniform float b[], uniform unsigned int8 out[],
                    uniform float ex, uniform int x0, uniform int y, uniform int W, uniform int H, uniform float vig, uniform float fade, uniform int seed) {
  foreach (i = 0 ... n) {
    float u = (x0 + i + 0.5f)/W*2 - 1, v = (y + 0.5f)/H*2 - 1;
    float k = ex * (1 - vig*(u*u*0.5f + v*v*0.5f)) * fade;
    float3 c = {r[i]*k, g[i]*k, b[i]*k};
    // a touch of cross-talk keeps bright colours from clipping to pure primaries
    float l = lum(c); c = mix3(c, mk(l, l, l), 0.12f*sat(l - 0.8f));
    c = (c*(2.51f*c + 0.03f))/(c*(2.43f*c + 0.59f) + 0.14f);
    c.x = pow(sat(c.x), 1/2.2f); c.y = pow(sat(c.y), 1/2.2f); c.z = pow(sat(c.z), 1/2.2f);
    float dn = (h01((unsigned int)((y*W + i) * 31 + seed)) - 0.5f);
    int a0 = (int)clamp(c.x*255 + 0.5f + dn, 0.0f, 255.0f), a1 = (int)clamp(c.y*255 + 0.5f + dn, 0.0f, 255.0f), a2 = (int)clamp(c.z*255 + 0.5f + dn, 0.0f, 255.0f);
    out[3*i] = a0; out[3*i+1] = a1; out[3*i+2] = a2;
  }
}
