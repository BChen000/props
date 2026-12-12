// loophop: ray tracer for the "Where does it loop?" marble Short.
// One glossy marble, glass tiles (boxes turned about z) that light up from the impact point, a nebula sky with
// procedural stars, motion streaks, bloom and ACES. Reads fixed-size frame records written by choreo.py and
// writes raw RGB24 frames to stdout.
//   loophop scenes.bin sky.bin W H SPP f0 f1 > frames.rgb
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { float x, y, z; } v3;
static inline v3 V(float x, float y, float z) { v3 r = {x, y, z}; return r; }
static inline v3 add(v3 a, v3 b) { return V(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline v3 sub(v3 a, v3 b) { return V(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline v3 mul(v3 a, float s) { return V(a.x * s, a.y * s, a.z * s); }
static inline v3 mulv(v3 a, v3 b) { return V(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline v3 norm(v3 a) { float l = sqrtf(dot(a, a)); return mul(a, 1.0f / (l > 1e-20f ? l : 1e-20f)); }
static inline v3 mix3(v3 a, v3 b, float t) { return add(mul(a, 1 - t), mul(b, t)); }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float smoothstep(float a, float b, float x) { float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }

#define HDR_FLOATS 22
#define MAX_SLABS 64
#define SLAB_FLOATS 16
#define MAX_STREAKS 600
#define REC_FLOATS (HDR_FLOATS + MAX_SLABS * SLAB_FLOATS + MAX_STREAKS * 8)

typedef struct { v3 c; float hx, hy, hz, cy, sy; v3 col; float fill, flash, ix, iy, pad; float br; } Slab;

// look (linear RGB), shared with settings.py through style.json values
static v3 C_UNLIT, C_EDGE, C_MARBLE;
static float BASE_GLOW = 0.55f;
static const float EXPOSURE = 1.05f;

static int W, H, SPP;
static int SW, SH;
static float *sky;

// frame state
static v3 cam, cf, cr, cu; static float tanfov;
static v3 mc; static float mr; static v3 Ld;
static Slab sl[MAX_SLABS]; static int ns;
static float stk[MAX_STREAKS * 8]; static int nst;

static v3 hexlin(const char *h) {
    unsigned r, g, b; sscanf(h + 1, "%02x%02x%02x", &r, &g, &b);
    float c[3] = {r / 255.f, g / 255.f, b / 255.f};
    for (int i = 0; i < 3; i++) c[i] = c[i] <= 0.04045f ? c[i] / 12.92f : powf((c[i] + 0.055f) / 1.055f, 2.4f);
    return V(c[0], c[1], c[2]);
}

// ---------------- sky ----------------
static inline uint32_t hash2(int a, int b, int c) {
    uint32_t h = (uint32_t)a * 0x8da6b343u ^ (uint32_t)b * 0xd8163841u ^ (uint32_t)c * 0xcb1ab31fu;
    h ^= h >> 13; h *= 0x5bd1e995u; h ^= h >> 15; return h;
}
static inline float u01(uint32_t h) { return (h & 0xffffff) / 16777216.0f; }

static v3 stars(v3 d) {
    float ax = fabsf(d.x), ay = fabsf(d.y), az = fabsf(d.z);
    int face; float u, v;
    if (ax >= ay && ax >= az) { face = d.x > 0 ? 0 : 1; u = d.y / ax; v = d.z / ax; }
    else if (ay >= az) { face = d.y > 0 ? 2 : 3; u = d.x / ay; v = d.z / ay; }
    else { face = d.z > 0 ? 4 : 5; u = d.x / az; v = d.y / az; }
    const float G = 560.f;
    float gu = (u * 0.5f + 0.5f) * G, gv = (v * 0.5f + 0.5f) * G;
    int iu = (int)floorf(gu), iv = (int)floorf(gv);
    v3 out = V(0, 0, 0);
    for (int dj = -1; dj <= 1; dj++)
        for (int di = -1; di <= 1; di++) {
            uint32_t h = hash2(iu + di, iv + dj, face);
            if (u01(h) > 0.13f) continue;
            uint32_t h2 = hash2(h, 7, 11), h3 = hash2(h2, 3, 5);
            float su = iu + di + u01(h2), sv = iv + dj + u01(h3);
            float du = gu - su, dv = gv - sv;
            float r2 = du * du + dv * dv;
            float b = powf(u01(hash2(h3, 1, 2)), 5.0f) * 9.0f + 0.15f;
            float sz = 0.055f + 0.05f * u01(hash2(h3, 9, 9));
            float g = expf(-r2 / (sz * sz)) * b;
            float tint = u01(hash2(h2, 5, 6));
            v3 col = tint < 0.33f ? V(0.75f, 0.85f, 1.0f) : (tint < 0.66f ? V(1.0f, 0.86f, 0.95f) : V(1, 1, 1));
            out = add(out, mul(col, g));
        }
    return out;
}

static v3 sky_dir(v3 d) {
    float u = atan2f(d.x, d.y) / (2 * (float)M_PI) + 0.5f;
    float v = acosf(clampf(d.z, -1, 1)) / (float)M_PI;
    float x = u * SW - 0.5f, y = v * SH - 0.5f;
    int x0 = (int)floorf(x), y0 = (int)floorf(y);
    float fx = x - x0, fy = y - y0;
    v3 acc = V(0, 0, 0);
    for (int j = 0; j < 2; j++)
        for (int i = 0; i < 2; i++) {
            int xx = ((x0 + i) % SW + SW) % SW, yy = clampf(y0 + j, 0, SH - 1);
            float w = (i ? fx : 1 - fx) * (j ? fy : 1 - fy);
            float *p = sky + 3 * (yy * SW + xx);
            acc = add(acc, V(p[0] * w, p[1] * w, p[2] * w));
        }
    return add(acc, stars(d));
}

// ---------------- intersection ----------------
typedef struct { float t; int type, idx; v3 p, n, pl, nl; } Hit;

static inline float hit_sphere(v3 o, v3 d, v3 c, float r) {
    v3 oc = sub(o, c);
    float b = dot(oc, d), cc = dot(oc, oc) - r * r, disc = b * b - cc;
    if (disc < 0) return 1e30f;
    float s = sqrtf(disc), t = -b - s;
    if (t > 1e-3f) return t;
    t = -b + s;
    return t > 1e-3f ? t : 1e30f;
}

static inline int hit_slab(v3 o, v3 d, const Slab *s, float tmax, float *tout, v3 *nl, v3 *pl) {
    v3 q = sub(o, s->c);
    // cheap bounding-sphere reject
    float br = s->br;
    float b = dot(q, d), cc = dot(q, q) - br * br;
    if (cc > 0 && (b > 0 || b * b - cc < 0)) return 0;
    v3 ol = V(s->cy * q.x + s->sy * q.y, -s->sy * q.x + s->cy * q.y, q.z);
    v3 dl = V(s->cy * d.x + s->sy * d.y, -s->sy * d.x + s->cy * d.y, d.z);
    float h[3] = {s->hx, s->hy, s->hz}, oo[3] = {ol.x, ol.y, ol.z}, dd[3] = {dl.x, dl.y, dl.z};
    float t0 = -1e30f, t1 = 1e30f; int ax = -1; float sg = 0;
    for (int i = 0; i < 3; i++) {
        float inv = 1.0f / (fabsf(dd[i]) > 1e-12f ? dd[i] : 1e-12f);
        float a = (-h[i] - oo[i]) * inv, c = (h[i] - oo[i]) * inv;
        float sgn = -1;
        if (a > c) { float tmp = a; a = c; c = tmp; sgn = 1; }
        if (a > t0) { t0 = a; ax = i; sg = sgn * (dd[i] > 0 ? 1 : -1) * (inv > 0 ? 1 : -1); }
        if (c < t1) t1 = c;
    }
    if (t0 > t1 || t1 < 1e-3f || t0 < 1e-3f || t0 >= tmax) return 0;
    *tout = t0;
    float nn[3] = {0, 0, 0};
    nn[ax] = dd[ax] > 0 ? -1.f : 1.f;
    (void)sg;
    *nl = V(nn[0], nn[1], nn[2]);
    *pl = add(ol, mul(dl, t0));
    return 1;
}

static Hit trace(v3 o, v3 d, int skip_marble) {
    Hit h; h.t = 1e30f; h.type = 0; h.idx = -1;
    if (!skip_marble) {
        float t = hit_sphere(o, d, mc, mr);
        if (t < h.t) { h.t = t; h.type = 1; }
    }
    for (int i = 0; i < ns; i++) {
        float t; v3 nl, pl;
        if (hit_slab(o, d, &sl[i], h.t, &t, &nl, &pl)) { h.t = t; h.type = 2; h.idx = i; h.nl = nl; h.pl = pl; }
    }
    if (h.type) h.p = add(o, mul(d, h.t));
    if (h.type == 1) h.n = mul(sub(h.p, mc), 1.0f / mr);
    if (h.type == 2) {
        const Slab *s = &sl[h.idx];
        h.n = V(s->cy * h.nl.x - s->sy * h.nl.y, s->sy * h.nl.x + s->cy * h.nl.y, h.nl.z);
    }
    return h;
}

// ---------------- shading ----------------
static const v3 KEY = {1.55f, 1.42f, 1.30f};
static const v3 AMB_TOP = {0.075f, 0.055f, 0.16f};
static const v3 AMB_BOT = {0.035f, 0.02f, 0.06f};

static float marble_shadow(v3 p) {
    v3 v = sub(mc, p);
    float pr = dot(v, Ld);
    if (pr <= 0) return 1;
    v3 perp = sub(v, mul(Ld, pr));
    float dist = sqrtf(dot(perp, perp));
    float w = mr * 0.18f + pr * 0.09f;
    return smoothstep(mr - w, mr + w, dist);
}

static float marble_ao(v3 p) {
    float h = mc.z - p.z;
    if (h < 0) return 1;
    float dx = mc.x - p.x, dy = mc.y - p.y;
    float r2 = dx * dx + dy * dy;
    float spread = mr * mr * (0.55f + 0.35f * h);
    float a = expf(-r2 / spread) * expf(-fmaxf(0, h - mr) / 2.2f);
    return 1 - 0.78f * a;
}

static v3 shade(v3 o, v3 d, int depth, float *zout);

static v3 tile_glow_on(v3 p, v3 n) {
    v3 acc = V(0, 0, 0);
    for (int i = 0; i < ns; i++) {
        const Slab *s = &sl[i];
        if (s->fill <= 0) continue;
        v3 lp = add(s->c, V(0, 0, s->hz));
        v3 l = sub(lp, p);
        float d2 = dot(l, l);
        if (d2 > 160) continue;
        float il = 1.0f / sqrtf(d2);
        float nd = dot(n, mul(l, il));
        if (nd <= 0) continue;
        float cover = clampf(s->fill / 2.6f, 0, 1);
        float e = (BASE_GLOW + s->flash) * cover;
        acc = add(acc, mul(s->col, e * nd * 7.5f / (d2 + 2.0f)));
    }
    return acc;
}

static v3 shade_slab(Hit *h, v3 d, int depth) {
    const Slab *s = &sl[h->idx];
    v3 pl = h->pl, nl = h->nl;
    float hx = s->hx, hy = s->hy, hz = s->hz;
    // distance to the face's edges, and a bevelled normal
    float e1, e2; v3 n2 = nl;
    const float BW = 0.11f, BEND = 1.15f;
    if (fabsf(nl.z) > 0.5f) {
        e1 = hx - fabsf(pl.x); e2 = hy - fabsf(pl.y);
        if (e1 < BW) n2.x += (pl.x > 0 ? 1 : -1) * (1 - e1 / BW) * BEND;
        if (e2 < BW) n2.y += (pl.y > 0 ? 1 : -1) * (1 - e2 / BW) * BEND;
    } else if (fabsf(nl.x) > 0.5f) {
        e1 = hy - fabsf(pl.y); e2 = hz - fabsf(pl.z);
        if (e1 < BW) n2.y += (pl.y > 0 ? 1 : -1) * (1 - e1 / BW) * BEND;
        if (e2 < BW) n2.z += (pl.z > 0 ? 1 : -1) * (1 - e2 / BW) * BEND;
    } else {
        e1 = hx - fabsf(pl.x); e2 = hz - fabsf(pl.z);
        if (e1 < BW) n2.x += (pl.x > 0 ? 1 : -1) * (1 - e1 / BW) * BEND;
        if (e2 < BW) n2.z += (pl.z > 0 ? 1 : -1) * (1 - e2 / BW) * BEND;
    }
    n2 = norm(n2);
    v3 n = norm(V(s->cy * n2.x - s->sy * n2.y, s->sy * n2.x + s->cy * n2.y, n2.z));
    float e = fminf(e1, e2);
    float line = expf(-(e * e) / (0.045f * 0.045f));
    int top = nl.z > 0.5f;

    // light-up: colour spreads from the impact point
    float L = 0, front = 0;
    if (s->fill > 0) {
        float dx = pl.x - s->ix, dy = pl.y - s->iy, dz = top ? 0 : (hz - pl.z) * 1.2f;
        float dist = sqrtf(dx * dx + dy * dy + dz * dz);
        L = 1 - smoothstep(s->fill - 0.5f, s->fill, dist);
        if (s->fill < 7) front = expf(-((dist - s->fill) * (dist - s->fill)) / 0.045f) * (1 - s->fill / 7);
    }
    v3 alb = mix3(C_UNLIT, mul(s->col, 0.32f), L);
    float glow = (BASE_GLOW + s->flash) * L * (top ? 1.0f : 0.62f);
    if (nl.z < -0.5f) glow *= 0.35f;
    v3 emis = mul(s->col, glow);
    emis = add(emis, mul(add(mul(s->col, 1.4f), V(0.35f, 0.35f, 0.35f)), front * 1.0f));
    v3 edgecol = mix3(mul(C_EDGE, 0.55f), add(mul(s->col, 1.5f), V(0.25f, 0.25f, 0.25f)), L);
    emis = add(emis, mul(edgecol, line * (0.8f + 0.6f * L)));

    float sh = marble_shadow(h->p), ao = top ? marble_ao(h->p) : 1;
    float nlite = fmaxf(0, dot(n, Ld));
    v3 amb = mix3(AMB_BOT, AMB_TOP, 0.5f + 0.5f * n.z);
    v3 lit = add(mul(KEY, nlite * sh), mul(amb, ao));
    v3 col = add(mulv(alb, lit), mul(emis, 0.55f + 0.45f * ao));
    // gloss: glassy clearcoat
    float cosv = fmaxf(0, -dot(d, n));
    float F = 0.045f + 0.955f * powf(1 - cosv, 5);
    if (top) F = fminf(1, F * 1.6f + 0.03f);
    v3 hv = norm(sub(Ld, d));
    float sp = powf(fmaxf(0, dot(n, hv)), 220) * 2.2f * sh;
    col = add(col, mul(KEY, sp * (top ? 1 : 0.5f)));
    if (depth == 0) {
        v3 r = sub(d, mul(n, 2 * dot(d, n)));
        float z;
        v3 rc = shade(add(h->p, mul(n, 1e-3f)), norm(r), 1, &z);
        col = add(col, mul(rc, F * ao));
    } else {
        col = add(col, mul(mix3(AMB_BOT, AMB_TOP, 0.6f), F * 2));
    }
    return col;
}

static v3 shade_marble(Hit *h, v3 d, int depth) {
    v3 n = h->n;
    float nl = dot(n, Ld);
    float wrap = fmaxf(0, (nl + 0.05f) / 1.05f);
    v3 amb = mix3(AMB_BOT, AMB_TOP, 0.5f + 0.5f * n.z);
    v3 glow = tile_glow_on(h->p, n);
    v3 diff = add(add(mul(KEY, wrap * 1.1f), mul(amb, 0.9f)), glow);
    v3 col = mulv(C_MARBLE, diff);
    v3 hv = norm(sub(Ld, d));
    float nh = fmaxf(0, dot(n, hv));
    col = add(col, mul(KEY, powf(nh, 520) * 10.0f + powf(nh, 45) * 0.3f));
    float cosv = fmaxf(0, -dot(d, n));
    float F = 0.05f + 0.95f * powf(1 - cosv, 5);
    if (depth == 0) {
        v3 r = sub(d, mul(n, 2 * dot(d, n)));
        float z;
        v3 rc = shade(add(h->p, mul(n, 1e-3f)), norm(r), 1, &z);
        // clear coat plus a little gold-tinted mirror
        col = add(col, mul(rc, F * 0.95f));
        col = add(col, mulv(rc, mul(C_MARBLE, 0.22f)));
    }
    return col;
}

static v3 shade(v3 o, v3 d, int depth, float *zout) {
    Hit h = trace(o, d, 0);
    if (!h.type) { *zout = 1e30f; return sky_dir(d); }
    *zout = h.t;
    v3 c = h.type == 1 ? shade_marble(&h, d, depth) : shade_slab(&h, d, depth);
    float fogd = h.t - 70.f;
    if (fogd > 0) {
        float f = 1 - expf(-fogd / 95.f);
        c = mix3(c, sky_dir(d), f * 0.92f);
    }
    return c;
}

// ---------------- post ----------------
static void gblur(float *img, int w, int h, float sigma) {
    int r = (int)ceilf(sigma * 3);
    float *k = malloc(sizeof(float) * (2 * r + 1)), ks = 0;
    for (int i = -r; i <= r; i++) { k[i + r] = expf(-0.5f * i * i / (sigma * sigma)); ks += k[i + r]; }
    for (int i = 0; i <= 2 * r; i++) k[i] /= ks;
    float *tmp = malloc(sizeof(float) * 3 * w * h);
    #pragma omp parallel for
    for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++) {
            float a[3] = {0, 0, 0};
            for (int i = -r; i <= r; i++) {
                int xx = x + i; xx = xx < 0 ? 0 : (xx >= w ? w - 1 : xx);
                for (int c = 0; c < 3; c++) a[c] += img[3 * (y * w + xx) + c] * k[i + r];
            }
            for (int c = 0; c < 3; c++) tmp[3 * (y * w + x) + c] = a[c];
        }
    #pragma omp parallel for
    for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++) {
            float a[3] = {0, 0, 0};
            for (int i = -r; i <= r; i++) {
                int yy = y + i; yy = yy < 0 ? 0 : (yy >= h ? h - 1 : yy);
                for (int c = 0; c < 3; c++) a[c] += tmp[3 * (yy * w + x) + c] * k[i + r];
            }
            for (int c = 0; c < 3; c++) img[3 * (y * w + x) + c] = a[c];
        }
    free(tmp); free(k);
}

static inline float aces(float x) {
    x *= EXPOSURE;
    float a = 2.51f, b = 0.03f, c = 2.43f, d = 0.59f, e = 0.14f;
    return clampf((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1);
}

static int project(v3 p, float *sx, float *sy, float *z) {
    v3 r = sub(p, cam);
    *z = dot(r, cf);
    if (*z < 0.5f) return 0;
    float k = (H * 0.5f) / (*z * tanfov);
    *sx = W * 0.5f + dot(r, cr) * k;
    *sy = H * 0.5f - dot(r, cu) * k;
    return 1;
}

int main(int argc, char **argv) {
    if (argc < 8) { fprintf(stderr, "usage: loophop scenes.bin sky.bin W H SPP f0 f1\n"); return 1; }
    W = atoi(argv[3]); H = atoi(argv[4]); SPP = atoi(argv[5]);
    int f0 = atoi(argv[6]), f1 = atoi(argv[7]);
    C_UNLIT = hexlin(getenv("C_UNLIT") ? getenv("C_UNLIT") : "#120f24");
    C_EDGE = hexlin(getenv("C_EDGE") ? getenv("C_EDGE") : "#a99bff");
    C_MARBLE = hexlin(getenv("C_MARBLE") ? getenv("C_MARBLE") : "#ffc22e");
    if (getenv("BASE_GLOW")) BASE_GLOW = atof(getenv("BASE_GLOW"));
    FILE *fs = fopen(argv[2], "rb");
    int hdr[2]; if (fread(hdr, 4, 2, fs) != 2) return 2;
    SW = hdr[0]; SH = hdr[1];
    sky = malloc(sizeof(float) * 3 * SW * SH);
    if (fread(sky, sizeof(float), 3 * SW * SH, fs) != (size_t)(3 * SW * SH)) return 2;
    fclose(fs);
    FILE *fsc = fopen(argv[1], "rb");
    float *rec = malloc(sizeof(float) * REC_FLOATS);
    float *hdrbuf = malloc(sizeof(float) * 3 * W * H);
    float *zbuf = malloc(sizeof(float) * W * H);
    int qw = W / 4, qh = H / 4;
    float *q1 = malloc(sizeof(float) * 3 * qw * qh), *q2 = malloc(sizeof(float) * 3 * qw * qh);
    uint8_t *out = malloc(3 * W * H);
    // rotated-grid sample offsets
    float so[16][2]; int ns_ = SPP;
    if (SPP == 1) { so[0][0] = so[0][1] = 0.5f; }
    else if (SPP == 4) { float g[4][2] = {{0.375f, 0.125f}, {0.875f, 0.375f}, {0.125f, 0.625f}, {0.625f, 0.875f}}; memcpy(so, g, sizeof g); }
    else { int k = (int)sqrtf(SPP); ns_ = k * k; for (int j = 0; j < k; j++) for (int i = 0; i < k; i++) { so[j * k + i][0] = (i + 0.5f) / k; so[j * k + i][1] = (j + 0.5f) / k; } }

    for (int f = f0; f < f1; f++) {
        fseek(fsc, (long)f * REC_FLOATS * 4, SEEK_SET);
        if (fread(rec, 4, REC_FLOATS, fsc) != REC_FLOATS) { fprintf(stderr, "short read at frame %d\n", f); return 3; }
        cam = V(rec[0], rec[1], rec[2]); cf = V(rec[3], rec[4], rec[5]); cr = V(rec[6], rec[7], rec[8]); cu = V(rec[9], rec[10], rec[11]);
        tanfov = rec[12]; mc = V(rec[13], rec[14], rec[15]); mr = rec[16]; Ld = norm(V(rec[17], rec[18], rec[19]));
        ns = (int)rec[20]; nst = (int)rec[21];
        for (int i = 0; i < ns; i++) {
            float *p = rec + HDR_FLOATS + i * SLAB_FLOATS;
            Slab *s = &sl[i];
            s->c = V(p[0], p[1], p[2]); s->hx = p[3]; s->hy = p[4]; s->hz = p[5]; s->cy = p[6]; s->sy = p[7];
            s->col = V(p[8], p[9], p[10]); s->fill = p[11]; s->flash = p[12]; s->ix = p[13]; s->iy = p[14];
            s->br = sqrtf(s->hx * s->hx + s->hy * s->hy + s->hz * s->hz) + 0.01f;
        }
        memcpy(stk, rec + HDR_FLOATS + MAX_SLABS * SLAB_FLOATS, sizeof(float) * 8 * nst);

        #pragma omp parallel for schedule(dynamic, 4)
        for (int y = 0; y < H; y++)
            for (int x = 0; x < W; x++) {
                v3 acc = V(0, 0, 0); float zc = 1e30f;
                for (int s = 0; s < ns_; s++) {
                    float px = (2 * (x + so[s][0]) / W - 1) * tanfov * W / H;
                    float py = (1 - 2 * (y + so[s][1]) / H) * tanfov;
                    v3 d = norm(add(cf, add(mul(cr, px), mul(cu, py))));
                    float z;
                    v3 c = shade(cam, d, 0, &z);
                    acc = add(acc, c);
                    if (z * dot(d, cf) < zc) zc = z * dot(d, cf);
                }
                acc = mul(acc, 1.0f / ns_);
                float *o = hdrbuf + 3 * (y * W + x);
                o[0] = acc.x; o[1] = acc.y; o[2] = acc.z;
                zbuf[y * W + x] = zc;
            }

        // motion streaks, depth tested against the scene
        for (int i = 0; i < nst; i++) {
            float *q = stk + 8 * i;
            float ax, ay, az, bx, by, bz;
            if (!project(V(q[0], q[1], q[2]), &ax, &ay, &az)) continue;
            if (!project(V(q[3], q[4], q[5]), &bx, &by, &bz)) continue;
            float bright = q[6], wpx = 0.9f * q[7] * (W / 1080.0f) + 0.35f;
            int x0 = (int)floorf(fminf(ax, bx) - 3), x1 = (int)ceilf(fmaxf(ax, bx) + 3);
            int y0 = (int)floorf(fminf(ay, by) - 3), y1 = (int)ceilf(fmaxf(ay, by) + 3);
            if (x1 < 0 || y1 < 0 || x0 >= W || y0 >= H) continue;
            if ((x1 - x0) * (y1 - y0) > 400000) continue;
            x0 = x0 < 0 ? 0 : x0; y0 = y0 < 0 ? 0 : y0; x1 = x1 >= W ? W - 1 : x1; y1 = y1 >= H ? H - 1 : y1;
            float dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy + 1e-6f;
            float near = fminf(1.f, az / 6.f);
            v3 col = mul(V(0.70f, 0.78f, 1.0f), bright * 1.25f * near);
            for (int yy = y0; yy <= y1; yy++)
                for (int xx = x0; xx <= x1; xx++) {
                    float t = ((xx + 0.5f - ax) * dx + (yy + 0.5f - ay) * dy) / l2;
                    t = clampf(t, 0, 1);
                    float ex = ax + dx * t - (xx + 0.5f), ey = ay + dy * t - (yy + 0.5f);
                    float dd = sqrtf(ex * ex + ey * ey);
                    float a = 1 - smoothstep(wpx * 0.5f, wpx * 0.5f + 1.0f, dd);
                    if (a <= 0) continue;
                    float zs = az + (bz - az) * t;
                    if (zs > zbuf[yy * W + xx]) continue;
                    a *= (1 - t) * (1 - t);
                    float *o = hdrbuf + 3 * (yy * W + xx);
                    o[0] += col.x * a; o[1] += col.y * a; o[2] += col.z * a;
                }
        }

        // bloom at quarter size, two radii
        #pragma omp parallel for
        for (int y = 0; y < qh; y++)
            for (int x = 0; x < qw; x++) {
                float a[3] = {0, 0, 0};
                for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) {
                    float *p = hdrbuf + 3 * ((4 * y + j) * W + 4 * x + i);
                    for (int c = 0; c < 3; c++) a[c] += p[c];
                }
                for (int c = 0; c < 3; c++) { float v = a[c] / 16 - 0.75f; v = v > 0 ? v : 0; q1[3 * (y * qw + x) + c] = v; q2[3 * (y * qw + x) + c] = v; }
            }
        gblur(q1, qw, qh, 2.5f * W / 1080.f);
        gblur(q2, qw, qh, 11.f * W / 1080.f);

        #pragma omp parallel for
        for (int y = 0; y < H; y++)
            for (int x = 0; x < W; x++) {
                float fx = (x + 0.5f) / 4 - 0.5f, fy = (y + 0.5f) / 4 - 0.5f;
                int ix = (int)floorf(fx), iy = (int)floorf(fy);
                float ax = fx - ix, ay = fy - iy;
                float b[3] = {0, 0, 0};
                for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) {
                    int xx = clampf(ix + i, 0, qw - 1), yy = clampf(iy + j, 0, qh - 1);
                    float w = (i ? ax : 1 - ax) * (j ? ay : 1 - ay);
                    for (int c = 0; c < 3; c++) b[c] += w * (0.55f * q1[3 * (yy * qw + xx) + c] + 0.75f * q2[3 * (yy * qw + xx) + c]);
                }
                float vx = (x + 0.5f) / W - 0.5f, vy = (y + 0.5f) / H - 0.5f;
                float vig = 1 - 0.55f * powf(vx * vx * 1.6f + vy * vy * 0.9f, 1.15f) * 1.6f;
                uint32_t hh = hash2(x, y, f);
                float dith = (u01(hh) - 0.5f) / 255.f;
                for (int c = 0; c < 3; c++) {
                    float v = (hdrbuf[3 * (y * W + x) + c] + b[c] * 0.42f) * vig;
                    v = aces(v);
                    v = v <= 0.0031308f ? 12.92f * v : 1.055f * powf(v, 1 / 2.4f) - 0.055f;
                    v = clampf(v + dith, 0, 1);
                    out[3 * (y * W + x) + c] = (uint8_t)(v * 255.f + 0.5f);
                }
            }
        fwrite(out, 1, 3 * W * H, stdout);
        fflush(stdout);
    }
    return 0;
}
