/* render.c: the ray tracer of "More Black Balls Every Round" (Marble Pop).
 *
 *   render static <scene.txt> <static.bin>                 the set without its tiles, once (2x supersampled layers)
 *   render frames <scene.txt> <static.bin> <frames.bin> <f0> <f1>   RGB24 frames f0..f1-1 to stdout
 *
 * The walnut rails, apron, shelf, pads, legs and studio are static: their soft key-light shadows, ambient
 * occlusion and reflection visibility are traced once. Each frame then traces only what moves: the treadmill of
 * cream tiles with its holes (a cell walk through the tile slab), the marbles and black balls (spheres, lit like the
 * marble-raytrace-kit marbles), the falling tile shards (turned boxes), soft sphere shadows, the drop-shadow
 * warnings under falling balls, the glowing pads and bloom. ACES tone curve and vignette as in look.py.
 */
#include <fcntl.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#define INF 1e30f
#define PI 3.14159265358979f

typedef struct { float x, y, z; } V;
static inline V v3(float x, float y, float z) { V r = {x, y, z}; return r; }
static inline V vadd(V a, V b) { return v3(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V vsub(V a, V b) { return v3(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline V vmul(V a, float s) { return v3(a.x * s, a.y * s, a.z * s); }
static inline V vmulv(V a, V b) { return v3(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline V vmad(V a, V b, float s) { return v3(a.x + b.x * s, a.y + b.y * s, a.z + b.z * s); }
static inline float vdot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V vcross(V a, V b) { return v3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline float vlen(V a) { return sqrtf(vdot(a, a)); }
static inline V vnorm(V a) { float l = vlen(a); return l > 0 ? vmul(a, 1.0f / l) : a; }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float maxf(float a, float b) { return a > b ? a : b; }
static inline float minf(float a, float b) { return a < b ? a : b; }
static inline V vlerp(V a, V b, float t) { return v3(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t); }
static inline V reflectv(V d, V n) { return vsub(d, vmul(n, 2 * vdot(d, n))); }

/* ------------------------------------------------------------------ scene */
static int W, H, SW, SH;
static V CP, CF, CR, CU;
static float TANH, SHX, SHY, FOC2;
static V LD, LCOL, LB1, LB2;
static float LANG;
static float T, GAP, HT, LHW, ZFRONT, ZFAR;
static int NCOL;
static V TILEC, WOODC;
static float RAIL[6], APRON[5], CHUTE[3], SHELF[5], LEGS[8];
static int NPAD;
static float PAD_SP, PAD_Z, PAD_Y0, PAD_Y1, PAD_R;
static float FLY, FOGS, FOGD, GLOWX, GLOWY, GLOWR, VIG, EXPO;
static float PAL0[21];
static int NS = 24, NA = 32;
static const float PITK = 0.5f;          /* darkness falls off this fast below the tiles */
static float PITY = -4.0f;               /* the bottom of the pit (set from the rails) */

enum { M_BG = 0, M_FLOOR, M_WOOD, M_DARK, M_PAD, M_CHUTE, M_BRASS, M_PIT };

typedef struct { V mn, mx; int mat; float bev; int grain; } Box;
static Box BX[96];
static int NBX, IAPRON, ILEG0;
static V LEGMN, LEGMX;
static Box SLAB;

static void read_scene(const char *path) {
    FILE *f = fopen(path, "r");
    if (!f) { fprintf(stderr, "no scene %s\n", path); exit(1); }
    char key[64];
    while (fscanf(f, "%63s", key) == 1) {
        if (!strcmp(key, "res")) { if (fscanf(f, "%d %d", &W, &H) != 2) exit(2); }
        else if (!strcmp(key, "cam")) {
            float v[15];
            for (int i = 0; i < 15; i++) if (fscanf(f, "%f", &v[i]) != 1) exit(2);
            CP = v3(v[0], v[1], v[2]); CF = v3(v[3], v[4], v[5]); CR = v3(v[6], v[7], v[8]); CU = v3(v[9], v[10], v[11]);
            TANH = v[12]; SHX = v[13]; SHY = v[14];
        } else if (!strcmp(key, "light")) {
            float v[7];
            for (int i = 0; i < 7; i++) if (fscanf(f, "%f", &v[i]) != 1) exit(2);
            LD = vnorm(v3(v[0], v[1], v[2])); LANG = v[3]; LCOL = v3(v[4], v[5], v[6]);
        } else if (!strcmp(key, "tile")) {
            if (fscanf(f, "%f %f %f %d %f %f %f", &T, &GAP, &HT, &NCOL, &LHW, &ZFRONT, &ZFAR) != 7) exit(2);
        } else if (!strcmp(key, "tilecol")) { if (fscanf(f, "%f %f %f", &TILEC.x, &TILEC.y, &TILEC.z) != 3) exit(2); }
        else if (!strcmp(key, "woodcol")) { if (fscanf(f, "%f %f %f", &WOODC.x, &WOODC.y, &WOODC.z) != 3) exit(2); }
        else if (!strcmp(key, "rail")) { for (int i = 0; i < 6; i++) if (fscanf(f, "%f", &RAIL[i]) != 1) exit(2); }
        else if (!strcmp(key, "apron")) { for (int i = 0; i < 5; i++) if (fscanf(f, "%f", &APRON[i]) != 1) exit(2); }
        else if (!strcmp(key, "chute")) { for (int i = 0; i < 3; i++) if (fscanf(f, "%f", &CHUTE[i]) != 1) exit(2); }
        else if (!strcmp(key, "shelf")) { for (int i = 0; i < 5; i++) if (fscanf(f, "%f", &SHELF[i]) != 1) exit(2); }
        else if (!strcmp(key, "pad")) {
            if (fscanf(f, "%d %f %f %f %f %f", &NPAD, &PAD_SP, &PAD_Z, &PAD_Y0, &PAD_Y1, &PAD_R) != 6) exit(2);
        } else if (!strcmp(key, "legs")) { for (int i = 0; i < 8; i++) if (fscanf(f, "%f", &LEGS[i]) != 1) exit(2); }
        else if (!strcmp(key, "floor")) { if (fscanf(f, "%f", &FLY) != 1) exit(2); }
        else if (!strcmp(key, "fog")) { if (fscanf(f, "%f %f", &FOGS, &FOGD) != 2) exit(2); }
        else if (!strcmp(key, "bg")) { if (fscanf(f, "%f %f %f %f %f", &GLOWX, &GLOWY, &GLOWR, &VIG, &EXPO) != 5) exit(2); }
        else if (!strcmp(key, "palette")) { for (int i = 0; i < 21; i++) if (fscanf(f, "%f", &PAL0[i]) != 1) exit(2); }
        else if (!strcmp(key, "samples")) { if (fscanf(f, "%d %d", &NS, &NA) != 2) exit(2); }
        else { fprintf(stderr, "unknown key %s\n", key); exit(2); }
    }
    fclose(f);
    SW = 2 * W; SH = 2 * H;
    FOC2 = (SH * 0.5f) / TANH;
    LB1 = vnorm(vcross(LD, v3(0, 0, 1)));
    LB2 = vcross(LD, LB1);
    /* static boxes */
    NBX = 0;
    float y0 = RAIL[2], y1 = RAIL[3];
    BX[NBX++] = (Box){v3(RAIL[0], y0, RAIL[4]), v3(RAIL[1], y1, RAIL[5]), M_WOOD, 0.34f, 2};
    BX[NBX++] = (Box){v3(-RAIL[1], y0, RAIL[4]), v3(-RAIL[0], y1, RAIL[5]), M_WOOD, 0.34f, 2};
    IAPRON = NBX;
    BX[NBX++] = (Box){v3(-APRON[4], APRON[0], APRON[2]), v3(APRON[4], APRON[1], APRON[3]), M_WOOD, 0.30f, 0};
    BX[NBX++] = (Box){v3(-SHELF[4], SHELF[0], SHELF[2]), v3(SHELF[4], SHELF[1], SHELF[3]), M_WOOD, 0.20f, 0};
    BX[NBX++] = (Box){v3(-LHW, y0 - 0.3f, ZFAR), v3(LHW, y0, ZFRONT + 0.01f), M_PIT, 0.0f, 0};
    ILEG0 = NBX;
    LEGMN = v3(-LEGS[1], LEGS[2], LEGS[6] - (LEGS[7] - 1) * LEGS[5] - LEGS[4]);
    LEGMX = v3(LEGS[1], LEGS[3], LEGS[6] + LEGS[4]);
    for (int i = 0; i < (int)LEGS[7] && NBX < 94; i++) {
        float zc = LEGS[6] - i * LEGS[5];
        BX[NBX++] = (Box){v3(LEGS[0], LEGS[2], zc - LEGS[4]), v3(LEGS[1], LEGS[3], zc + LEGS[4]), M_DARK, 0.12f, 1};
        BX[NBX++] = (Box){v3(-LEGS[1], LEGS[2], zc - LEGS[4]), v3(-LEGS[0], LEGS[3], zc + LEGS[4]), M_DARK, 0.12f, 1};
    }
    SLAB = (Box){v3(-LHW, -HT, ZFAR), v3(LHW, 0.0f, ZFRONT + 0.01f), M_PIT, 0, 0};
    PITY = RAIL[2] - 0.35f;
}

static inline int in_pit(V p) { return p.y < 0 && p.y > PITY && fabsf(p.x) < LHW + 0.02f && p.z < ZFRONT + 0.02f; }
static inline float pad_x(int k) { return (k - (NPAD - 1) * 0.5f) * PAD_SP; }

static inline V camdir(float px, float py) {   /* px, py in supersampled pixel units */
    float nx = px / SW * 2 - 1, ny = 1 - py / SH * 2;
    return vnorm(vadd(CF, vadd(vmul(CR, (nx + SHX) * TANH * ((float)W / H)), vmul(CU, (ny + SHY) * TANH))));
}

static inline V facen(int f) {
    static const float N[6][3] = {{-1, 0, 0}, {1, 0, 0}, {0, -1, 0}, {0, 1, 0}, {0, 0, -1}, {0, 0, 1}};
    return v3(N[f][0], N[f][1], N[f][2]);
}
static inline float comp(V a, int i) { return i == 0 ? a.x : (i == 1 ? a.y : a.z); }
static inline void setc(V *a, int i, float v) { if (i == 0) a->x = v; else if (i == 1) a->y = v; else a->z = v; }

static inline int box_hit(V mn, V mx, V o, V inv, float tmin, float tmax, float *th, int *face) {
    float t0 = (mn.x - o.x) * inv.x, t1 = (mx.x - o.x) * inv.x;
    int fx = 0, fy = 2, fz = 4;
    if (t0 > t1) { float t = t0; t0 = t1; t1 = t; fx = 1; }
    float u0 = (mn.y - o.y) * inv.y, u1 = (mx.y - o.y) * inv.y;
    if (u0 > u1) { float t = u0; u0 = u1; u1 = t; fy = 3; }
    float w0 = (mn.z - o.z) * inv.z, w1 = (mx.z - o.z) * inv.z;
    if (w0 > w1) { float t = w0; w0 = w1; w1 = t; fz = 5; }
    float tn = t0; int f = fx;
    if (u0 > tn) { tn = u0; f = fy; }
    if (w0 > tn) { tn = w0; f = fz; }
    float tf = minf(t1, minf(u1, w1));
    if (tn > tf || tn < tmin || tn > tmax) return 0;
    *th = tn; *face = f;
    return 1;
}

static inline V invdir(V d) {
    return v3(1.0f / (fabsf(d.x) > 1e-9f ? d.x : 1e-9f), 1.0f / (fabsf(d.y) > 1e-9f ? d.y : 1e-9f),
              1.0f / (fabsf(d.z) > 1e-9f ? d.z : 1e-9f));
}

static inline float tilt(float u) { u = clampf(1 - u, 0, 1); return u * u * 1.15f; }

static V bevel_n(V mn, V mx, V p, int f, float bev) {
    V n = facen(f);
    if (bev <= 0) return n;
    int ax = f / 2;
    for (int a = 0; a < 3; a++) {
        if (a == ax) continue;
        float lo = comp(p, a) - comp(mn, a), hi = comp(mx, a) - comp(p, a);
        if (lo < bev) setc(&n, a, comp(n, a) - tilt(lo / bev));
        if (hi < bev) setc(&n, a, comp(n, a) + tilt(hi / bev));
    }
    return vnorm(n);
}

/* ------------------------------------------------------------------ noise */
static inline float hash2(int x, int y) {
    uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return ((h ^ (h >> 16)) & 0xffffff) / 16777216.0f;
}
static inline float vnoise(float x, float y) {
    int xi = (int)floorf(x), yi = (int)floorf(y);
    float fx = x - xi, fy = y - yi;
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
    float a = hash2(xi, yi), b = hash2(xi + 1, yi), c = hash2(xi, yi + 1), d = hash2(xi + 1, yi + 1);
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
}

static V wood_alb(V p, int grain) {
    float u, v, w;
    if (grain == 2) { u = p.z; v = p.x * 1.3f + p.y * 1.7f; w = p.y; }
    else if (grain == 1) { u = p.y; v = p.x + p.z; w = p.z; }
    else { u = p.x; v = p.y * 1.5f + p.z * 1.2f; w = p.z; }
    float n1 = vnoise(u * 0.22f, v * 2.0f);
    float n2 = vnoise(u * 1.6f + 7.1f, w * 3.0f + v * 0.5f);
    float s = sinf((v * 2.6f + n1 * 4.5f + u * 0.05f) * 3.1f);
    float k = 0.80f + 0.16f * s + 0.14f * (n2 - 0.5f) + 0.10f * (n1 - 0.5f);
    return vmul(WOODC, k);
}

/* ------------------------------------------------------------------ static geometry */
typedef struct { float t; int mat; V n; V alb; int pad; } Hit;

static inline int cyl_hit(float cx, float cz, float r, float y0, float y1, V o, V d, float tmin, float tmax,
                          float *th, V *nn) {
    float best = tmax; int got = 0; V bn = v3(0, 1, 0);
    if (d.y < 0) {
        float t = (y1 - o.y) / d.y;
        if (t > tmin && t < best) {
            float px = o.x + d.x * t - cx, pz = o.z + d.z * t - cz;
            float rr = px * px + pz * pz;
            if (rr <= r * r) {
                best = t; got = 1;
                float q = sqrtf(rr) / r;
                V n = v3(0, 1, 0);
                if (q > 0.86f) { float k = (q - 0.86f) / 0.14f; n = vnorm(v3(px / r * k * 1.1f, 1, pz / r * k * 1.1f)); }
                bn = n;
            }
        }
    }
    float ox = o.x - cx, oz = o.z - cz;
    float a = d.x * d.x + d.z * d.z;
    if (a > 1e-9f) {
        float b = 2 * (ox * d.x + oz * d.z), c = ox * ox + oz * oz - r * r;
        float disc = b * b - 4 * a * c;
        if (disc > 0) {
            float t = (-b - sqrtf(disc)) / (2 * a);
            if (t > tmin && t < best) {
                float y = o.y + d.y * t;
                if (y >= y0 && y <= y1) { best = t; got = 1; bn = vnorm(v3(ox + d.x * t, 0, oz + d.z * t)); }
            }
        }
    }
    if (got) { *th = best; *nn = bn; }
    return got;
}

static int static_trace(V o, V d, float tmax, int slab, Hit *h) {
    V inv = invdir(d);
    float best = tmax; int bi = -1, bf = 0;
    for (int i = 0; i < ILEG0; i++) {
        float t; int f;
        if (box_hit(BX[i].mn, BX[i].mx, o, inv, 1e-4f, best, &t, &f)) { best = t; bi = i; bf = f; }
    }
    {
        float t; int f;
        if (box_hit(LEGMN, LEGMX, o, inv, -INF, best, &t, &f) || (o.x > LEGMN.x && o.x < LEGMX.x && o.y > LEGMN.y && o.y < LEGMX.y && o.z > LEGMN.z && o.z < LEGMX.z))
            for (int i = ILEG0; i < NBX; i++)
                if (box_hit(BX[i].mn, BX[i].mx, o, inv, 1e-4f, best, &t, &f)) { best = t; bi = i; bf = f; }
    }
    int slabhit = 0;
    if (slab) {
        float t; int f;
        if (box_hit(SLAB.mn, SLAB.mx, o, inv, 1e-4f, best, &t, &f)) { best = t; bi = -1; bf = f; slabhit = 1; }
    }
    int pk = -1; V pn = v3(0, 1, 0);
    for (int k = 0; k < NPAD; k++) {
        float t; V n;
        if (cyl_hit(pad_x(k), PAD_Z, PAD_R, PAD_Y0, PAD_Y1, o, d, 1e-4f, best, &t, &n)) { best = t; pk = k; pn = n; bi = -1; slabhit = 0; }
    }
    int fl = 0;
    if (d.y < 0) {
        float t = (FLY - o.y) / d.y;
        if (t > 1e-4f && t < best) { best = t; fl = 1; bi = -1; pk = -1; slabhit = 0; }
    }
    if (best >= tmax) return 0;
    if (!h) return 1;
    h->t = best; h->pad = -1;
    V p = vmad(o, d, best);
    if (fl) { h->mat = M_FLOOR; h->n = v3(0, 1, 0); h->alb = v3(0, 0, 0); return 1; }
    if (pk >= 0) {
        h->mat = M_PAD; h->n = pn; h->pad = pk; h->alb = v3(0.030f, 0.032f, 0.038f); return 1;
    }
    if (slabhit) { h->mat = M_PIT; h->n = facen(bf); h->alb = TILEC; return 1; }
    Box *b = &BX[bi];
    h->mat = b->mat;
    h->n = bevel_n(b->mn, b->mx, p, bf, b->bev);
    if (b->mat == M_WOOD) h->alb = wood_alb(p, b->grain);
    else h->alb = v3(0.04f, 0.04f, 0.045f);
    if (bi == IAPRON && bf == 5) {
        for (int k = 0; k < NPAD; k++) {
            float dx = p.x - pad_x(k), dy = p.y - CHUTE[0];
            float rr = sqrtf(dx * dx + dy * dy);
            if (rr < CHUTE[1]) { h->mat = M_CHUTE; h->n = v3(0, 0, 1); h->pad = k; break; }
            if (rr < CHUTE[1] + CHUTE[2]) {
                h->mat = M_BRASS; h->pad = k;
                float q = (rr - CHUTE[1]) / CHUTE[2];
                float tl = (0.5f - q) * 1.6f;
                h->n = vnorm(v3(-dx / rr * tl, -dy / rr * tl, 1));
                h->alb = v3(0.58f, 0.36f, 0.10f);
                break;
            }
        }
    }
    return 1;
}

static inline int static_any(V o, V d, float tmax, int slab) { return static_trace(o, d, tmax, slab, NULL); }

/* ------------------------------------------------------------------ palette and sky */
typedef struct { V bgt, bgb, bgg, skz, skh, flo, drk; } Pal;
static Pal pal_from(const float *p) {
    Pal q;
    q.bgt = v3(p[0], p[1], p[2]); q.bgb = v3(p[3], p[4], p[5]); q.bgg = v3(p[6], p[7], p[8]);
    q.skz = v3(p[9], p[10], p[11]); q.skh = v3(p[12], p[13], p[14]); q.flo = v3(p[15], p[16], p[17]);
    q.drk = v3(p[18], p[19], p[20]);
    return q;
}
static inline V sky_rad(const Pal *P, float dy) {
    float h = sqrtf(clampf(dy, 0, 1));
    return vlerp(P->skh, P->skz, h);
}
static inline V sky_irr(const Pal *P, V n) {   /* hemisphere irradiance from the sky, dimmer for downward normals */
    V up = vmul(vlerp(P->skh, P->skz, 0.55f), PI);
    float k = 0.5f + 0.5f * n.y;
    return vmul(up, 0.25f + 0.75f * k);
}
static inline V background(const Pal *P, float sx, float sy) {
    float t = clampf(sy, 0, 1);
    t = t * t * (3 - 2 * t);
    V b = vlerp(P->bgt, P->bgb, t);
    float dx = sx - GLOWX, dy = (sy - GLOWY) * ((float)H / W);
    float g = expf(-(dx * dx + dy * dy) / (GLOWR * GLOWR));
    return vmad(b, P->bgg, g);
}
static inline V matalb(const Pal *P, int mat, V alb) {
    if (mat == M_FLOOR) return P->flo;
    if (mat == M_DARK) return vmul(P->drk, 0.8f);
    return alb;
}

/* sample helpers */
static inline V light_sample(int i, int n, float rot) {
    int k = (int)sqrtf((float)n); if (k < 1) k = 1;
    float u = ((i % k) + 0.5f) / k, v = ((i / k) + 0.5f) / k;
    float ct = 1 - u * (1 - cosf(LANG));
    float st = sqrtf(maxf(0, 1 - ct * ct));
    float ph = 2 * PI * v + rot;
    return vnorm(vadd(vmul(LD, ct), vadd(vmul(LB1, st * cosf(ph)), vmul(LB2, st * sinf(ph)))));
}
static inline V cos_sample(V n, int i, int cnt, float rot) {
    int k = (int)sqrtf((float)cnt); if (k < 1) k = 1;
    float u = ((i % k) + 0.5f) / k, v = ((i / k) + 0.5f) / k;
    float r = sqrtf(u), ph = 2 * PI * v + rot;
    V a = fabsf(n.y) < 0.9f ? v3(0, 1, 0) : v3(1, 0, 0);
    V t1 = vnorm(vcross(a, n)), t2 = vcross(n, t1);
    return vnorm(vadd(vmul(n, sqrtf(maxf(0, 1 - u))), vadd(vmul(t1, r * cosf(ph)), vmul(t2, r * sinf(ph)))));
}

/* ------------------------------------------------------------------ static pass */
#define NL 21
enum { L_T = 0, L_MAT, L_AR, L_AG, L_AB, L_DIR, L_AO, L_NX, L_NY, L_NZ, L_SPEC, L_RY, L_PADK, L_SPILL,
       L_TP, L_PDIR, L_PAO, L_PRV, L_PRR, L_PRG, L_PRB };

static V simple_shade(const Pal *P, Hit *h, V p) {
    V alb = matalb(P, h->mat, h->alb);
    if (h->mat == M_CHUTE) return v3(0.003f, 0.003f, 0.003f);
    float ndl = maxf(vdot(h->n, LD), 0);
    float vis = ndl > 0 ? (static_any(vmad(p, h->n, 2e-3f), LD, INF, 1) ? 0.f : 1.f) : 0.f;
    V E = sky_irr(P, h->n);
    V c = vmul(vmulv(alb, vadd(vmul(LCOL, ndl * vis), vmul(E, 0.7f))), 1.0f / PI);
    if (in_pit(p)) c = vmul(c, expf(p.y / PITK));
    return c;
}

static void run_static(const char *out) {
    size_t N = (size_t)SW * SH;
    float *L = (float *)malloc(sizeof(float) * N * NL);
    if (!L) { fprintf(stderr, "out of memory\n"); exit(3); }
    Pal P = pal_from(PAL0);
    int done = 0;
#pragma omp parallel for schedule(dynamic, 2)
    for (int py = 0; py < SH; py++) {
        for (int px = 0; px < SW; px++) {
            size_t i = (size_t)py * SW + px;
            float *l = L;
            for (int k = 0; k < NL; k++) l[k * N + i] = 0;
            float rot = hash2(px, py) * 6.2831853f;
            V d = camdir(px + 0.5f, py + 0.5f);
            Hit h;
            int got = static_trace(CP, d, INF, 0, &h);
            float tst = got ? h.t : INF;
            l[L_T * N + i] = tst;
            l[L_TP * N + i] = -1;
            l[L_PADK * N + i] = -1;
            if (got) {
                V p = vmad(CP, d, h.t);
                V n = h.n;
                l[L_MAT * N + i] = (float)h.mat;
                l[L_AR * N + i] = h.alb.x; l[L_AG * N + i] = h.alb.y; l[L_AB * N + i] = h.alb.z;
                l[L_NX * N + i] = n.x; l[L_NY * N + i] = n.y; l[L_NZ * N + i] = n.z;
                if (h.mat == M_PAD || h.mat == M_CHUTE || h.mat == M_BRASS) l[L_PADK * N + i] = (float)h.pad;
                if (h.mat != M_CHUTE) {
                    V po = vmad(p, n, 2e-3f);
                    float ndl = vdot(n, LD), vis = 0;
                    if (ndl > 0) {
                        for (int s = 0; s < NS; s++) {
                            V ls = light_sample(s, NS, rot);
                            if (!static_any(po, ls, INF, 1)) vis += 1;
                        }
                        vis /= NS;
                    }
                    l[L_DIR * N + i] = maxf(ndl, 0) * vis;
                    float ao = 0;
                    for (int s = 0; s < NA; s++) {
                        V dd = cos_sample(n, s, NA, rot);
                        Hit hh;
                        if (!static_trace(po, dd, 9.0f, 1, &hh)) ao += 1;
                        else ao += clampf(hh.t / 9.0f, 0, 1) * 0.6f;
                    }
                    l[L_AO * N + i] = ao / NA;
                    float f0 = h.mat == M_FLOOR ? 0.02f : (h.mat == M_BRASS ? 0.55f : (h.mat == M_PAD ? 0.05f : 0.04f));
                    V v = vmul(d, -1);
                    float ndv = maxf(vdot(n, v), 0);
                    float fr = f0 + (1 - f0) * powf(1 - ndv, 5);
                    if (h.mat == M_FLOOR) fr *= 0.5f;
                    V r = reflectv(d, n);
                    float rv = static_any(po, r, 40.0f, 1) ? 0.15f : 1.0f;
                    l[L_SPEC * N + i] = fr * rv;
                    l[L_RY * N + i] = r.y;
                    /* light from the nearest pad, for its glow */
                    float bw = 0; int bk = -1;
                    for (int k = 0; k < NPAD; k++) {
                        V q = v3(pad_x(k), PAD_Y1 + 0.05f, PAD_Z);
                        V dv = vsub(q, p);
                        float dist = vlen(dv);
                        if (dist > 4.5f) continue;
                        float w = (h.mat == M_PAD && h.pad == k) ? 0 : maxf(vdot(n, vmul(dv, 1 / maxf(dist, 1e-3f))), 0) / (1 + (dist / 1.1f) * (dist / 1.1f));
                        if (w > bw) { bw = w; bk = k; }
                    }
                    if (h.mat != M_PAD && h.mat != M_BRASS) { l[L_SPILL * N + i] = bw; if (bk >= 0) l[L_PADK * N + i] = (float)bk; }
                }
            }
            /* the tile plane (y = 0) where it shows in front of the static set */
            if (d.y < 0) {
                float tp = -CP.y / d.y;
                V p = vmad(CP, d, tp);
                if (tp < tst && fabsf(p.x) < LHW && p.z < ZFRONT && p.z > ZFAR) {
                    l[L_TP * N + i] = tp;
                    V po = vmad(p, v3(0, 1, 0), 2e-3f);
                    float vis = 0;
                    for (int s = 0; s < NS; s++) if (!static_any(po, light_sample(s, NS, rot), INF, 0)) vis += 1;
                    l[L_PDIR * N + i] = LD.y * vis / NS;
                    float ao = 0;
                    for (int s = 0; s < NA; s++) {
                        Hit hh;
                        V dd = cos_sample(v3(0, 1, 0), s, NA, rot);
                        if (!static_trace(po, dd, 7.0f, 0, &hh)) ao += 1;
                        else ao += clampf(hh.t / 7.0f, 0, 1) * 0.6f;
                    }
                    l[L_PAO * N + i] = ao / NA;
                    V r = reflectv(d, v3(0, 1, 0));
                    Hit hr;
                    if (static_trace(po, r, INF, 0, &hr)) {
                        V c = simple_shade(&P, &hr, vmad(po, r, hr.t));
                        l[L_PRV * N + i] = 0;
                        l[L_PRR * N + i] = c.x; l[L_PRG * N + i] = c.y; l[L_PRB * N + i] = c.z;
                    } else l[L_PRV * N + i] = 1;
                }
            }
        }
#pragma omp atomic
        done++;
        if (done % 256 == 0) { fprintf(stderr, "\rstatic %d/%d", done, SH); fflush(stderr); }
    }
    fprintf(stderr, "\n");
    FILE *f = fopen(out, "wb");
    int hdr[4] = {0x424c4b42, SW, SH, NL};
    fwrite(hdr, sizeof(int), 4, f);
    fwrite(L, sizeof(float), N * NL, f);
    fclose(f);
    free(L);
}

/* ------------------------------------------------------------------ frames */
#define REC 4096
#define NR 160
#define MAXS 40
#define MAXB 40
#define MAXSH 200
enum { F_S = 0, F_T = 1, F_PAL = 2, F_K0 = 23, F_PADS = 24, F_NS = 56, F_NSH = 57, F_NB = 58, F_MASK = 64,
       F_SPH = 224, F_BLOB = 704, F_SHARD = 864 };

typedef struct { V c; float r; V alb; int kind; float emit; V cube[6]; float bx0, by0, bx1, by1; float shreach; } Sph;
typedef struct { V c, h; float R[9]; float tint; float bx0, by0, bx1, by1; } Shard;
typedef struct { float x, z, rad, str; } Blob;

typedef struct {
    float s; Pal P; int k0; uint8_t mask[NR];
    float padg[16]; V padc[16];
    int ns, nsh, nb;
    Sph S[MAXS]; Shard D[MAXSH]; Blob B[MAXB];
} Frame;

static float *SL;      /* static layers (mmap) */
static size_t SN;

static inline int tile_present(const Frame *F, int k, int c);
static inline int hole_at(const Frame *F, int k, int c) { return c >= 0 && c < NCOL && !tile_present(F, k, c); }
static inline int tile_present(const Frame *F, int k, int c) {
    if (c < 0 || c >= NCOL) return 0;
    int kk = k - F->k0;
    if (kk < 0 || kk >= NR) return 1;
    return !((F->mask[kk] >> c) & 1);
}

/* first tile hit inside the slab (-HT < y < 0) along a ray segment; walks the tile cells */
static int grout_at(const Frame *F, int k, int c, float lx, float lz) {
    float g2 = GAP * 0.5f;
    int dx = lx <= g2 ? -1 : (lx >= T - g2 ? 1 : 0);
    int dz = lz <= g2 ? -1 : (lz >= T - g2 ? 1 : 0);
    if (dx) { int cc = c + dx; if (cc >= 0 && cc < NCOL && !tile_present(F, k, cc)) return 0; }
    if (dz && !tile_present(F, k + dz, c)) return 0;
    if (dx && dz) { int cc = c + dx; if (cc >= 0 && cc < NCOL && !tile_present(F, k + dz, cc)) return 0; }
    return 1;
}

static int slab_hit(const Frame *F, V o, V d, float tmin, float tmax, float *th, V *nn) {
    float ta, tb;
    if (fabsf(d.y) < 1e-7f) {
        if (o.y > 0 || o.y < -HT) return 0;
        ta = tmin; tb = tmax;
    } else {
        float t0 = -o.y / d.y, t1 = (-HT - o.y) / d.y;
        ta = minf(t0, t1); tb = maxf(t0, t1);
    }
    ta = maxf(ta, tmin); tb = minf(tb, tmax);
    if (ta >= tb) return 0;
    V pa = vmad(o, d, ta);
    float x0 = pa.x + LHW, z0 = pa.z - F->s;
    int c = (int)floorf(x0 / T), k = (int)floorf(z0 / T);
    int sc = d.x > 0 ? 1 : -1, sk = d.z > 0 ? 1 : -1;
    float tdc = fabsf(d.x) > 1e-9f ? T / fabsf(d.x) : INF, tdk = fabsf(d.z) > 1e-9f ? T / fabsf(d.z) : INF;
    float tnc = d.x > 1e-9f ? ta + ((c + 1) * T - x0) / d.x : (d.x < -1e-9f ? ta + (c * T - x0) / d.x : INF);
    float tnk = d.z > 1e-9f ? ta + ((k + 1) * T - z0) / d.z : (d.z < -1e-9f ? ta + (k * T - z0) / d.z : INF);
    V inv = invdir(d);
    float g2 = GAP * 0.5f, tcur = ta;
    for (int it = 0; it < 48; it++) {
        if (c < 0 || c >= NCOL) return 0;
        float zc0 = k * T + F->s;
        if (zc0 > ZFRONT + T || zc0 < ZFAR) return 0;
        if (tile_present(F, k, c)) {
            V mn = v3(c * T - LHW + g2, -HT, zc0 + g2), mx = v3((c + 1) * T - LHW - g2, 0, zc0 + T - g2);
            float t; int f;
            float tend = minf(minf(tnc, tnk), tb) + 1e-4f;
            if (box_hit(mn, mx, o, inv, tcur - 1e-4f > tmin ? tcur - 1e-4f : tmin, tend, &t, &f)) {
                *th = t; if (nn) *nn = facen(f); return 1;
            }
        }
        float tn = minf(tnc, tnk);
        if (tn >= tb) return 0;
        tcur = tn;
        if (tnc < tnk) { c += sc; tnc += tdc; } else { k += sk; tnk += tdk; }
    }
    return 0;
}

static inline float overlap_frac(float r1, float r2, float d) {
    if (d >= r1 + r2) return 0;
    if (d <= fabsf(r1 - r2)) { float m = minf(r1, r2); return m * m / (r1 * r1); }
    float c1 = clampf((d * d + r1 * r1 - r2 * r2) / (2 * d * r1), -1, 1);
    float c2 = clampf((d * d + r2 * r2 - r1 * r1) / (2 * d * r2), -1, 1);
    float k = (-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2);
    return (r1 * r1 * acosf(c1) + r2 * r2 * acosf(c2) - 0.5f * sqrtf(maxf(k, 0))) / (PI * r1 * r1);
}

static float sph_shadow(const Frame *F, V p, int self) {
    float vis = 1;
    for (int j = 0; j < F->ns; j++) {
        if (j == self) continue;
        const Sph *s = &F->S[j];
        V dv = vsub(s->c, p);
        float dist = vlen(dv);
        if (dist > s->shreach || dist < 1e-3f) continue;
        float cg = vdot(dv, LD) / dist;
        if (cg < 0.6f) continue;
        float asn = asinf(minf(s->r / dist, 1));
        float gam = acosf(clampf(cg, -1, 1));
        float fr = overlap_frac(LANG, asn, gam) * clampf((s->shreach - dist) / 3.0f, 0, 1);
        vis *= 1 - fr;
    }
    return vis;
}
static float sph_ao(const Frame *F, V p, V n, int self) {
    float a = 1;
    for (int j = 0; j < F->ns; j++) {
        if (j == self) continue;
        const Sph *s = &F->S[j];
        V dv = vsub(s->c, p);
        float dist = vlen(dv);
        float reach = 3.0f * s->r;
        if (dist > reach + s->r) continue;
        dist = maxf(dist, 1e-3f);
        float rr = s->r / maxf(dist, s->r);
        float occ = clampf(vdot(n, dv) / dist, 0, 1) * rr * rr * clampf((reach - dist) / 0.9f, 0, 1);
        a *= 1 - 0.85f * occ;
    }
    return a;
}
static float blob_shadow(const Frame *F, V p) {
    float v = 1;
    for (int j = 0; j < F->nb; j++) {
        float dx = p.x - F->B[j].x, dz = p.z - F->B[j].z;
        float q = (dx * dx + dz * dz) / (F->B[j].rad * F->B[j].rad);
        if (q < 6) v *= 1 - F->B[j].str * expf(-q * 1.6f);
    }
    return v;
}

static inline float sphere_t(V o, V d, V c, float r, float tmin) {
    V oc = vsub(o, c);
    float b = vdot(oc, d), cc = vdot(oc, oc) - r * r;
    float disc = b * b - cc;
    if (disc <= 0) return INF;
    float sq = sqrtf(disc);
    float t = -b - sq;
    if (t > tmin) return t;
    t = -b + sq;
    return t > tmin && cc > 0 ? t : INF;
}

static int shard_hit(const Shard *s, V o, V d, float tmin, float tmax, float *th, V *nn) {
    V oc = vsub(o, s->c);
    const float *R = s->R;   /* columns are the shard's axes in world space */
    V ol = v3(R[0] * oc.x + R[3] * oc.y + R[6] * oc.z, R[1] * oc.x + R[4] * oc.y + R[7] * oc.z, R[2] * oc.x + R[5] * oc.y + R[8] * oc.z);
    V dl = v3(R[0] * d.x + R[3] * d.y + R[6] * d.z, R[1] * d.x + R[4] * d.y + R[7] * d.z, R[2] * d.x + R[5] * d.y + R[8] * d.z);
    float t; int f;
    if (!box_hit(vmul(s->h, -1), s->h, ol, invdir(dl), tmin, tmax, &t, &f)) return 0;
    V n = facen(f);
    *nn = v3(R[0] * n.x + R[1] * n.y + R[2] * n.z, R[3] * n.x + R[4] * n.y + R[5] * n.z, R[6] * n.x + R[7] * n.y + R[8] * n.z);
    *th = t;
    if (f == 3) *nn = vnorm(*nn);
    return f == 3 ? 2 : 1;
}

/* the colour of whatever a reflected ray from a marble meets: tiles, set, other marbles or the sky */
static V env_ray(const Frame *F, V o, V d, int self) {
    float best = INF; int sj = -1;
    for (int j = 0; j < F->ns; j++) {
        if (j == self) continue;
        float t = sphere_t(o, d, F->S[j].c, F->S[j].r, 1e-3f);
        if (t < best) { best = t; sj = j; }
    }
    Hit h;
    int st = static_trace(o, d, best, 0, &h);
    float tmax = st ? h.t : best;
    float tfrom = 1e-3f;
    if (d.y < 0 && o.y > 0) {
        float tp = -o.y / d.y;
        if (tp < tmax) {
            V p = vmad(o, d, tp);
            if (fabsf(p.x) < LHW && p.z < ZFRONT) {
                float u = (p.z - F->s) / T;
                int k = (int)floorf(u), c = (int)floorf((p.x + LHW) / T);
                if (tile_present(F, k, c)) {
                    float sv = sph_shadow(F, p, -1);
                    return vmul(vmulv(TILEC, vadd(vmul(LCOL, LD.y * sv), vmul(sky_irr(&F->P, v3(0, 1, 0)), 0.8f))), 1.0f / PI);
                }
                tfrom = tp;
            }
        }
    }
    if (o.y <= 0.0f || tfrom > 1e-3f) {
        float tsl; V nsl;
        if (slab_hit(F, o, d, tfrom, tmax, &tsl, &nsl)) {
            V p = vmad(o, d, tsl);
            float k = expf(p.y / 0.25f);
            return vmul(vmulv(TILEC, vadd(vmul(LCOL, maxf(vdot(nsl, LD), 0) * 0.5f), vmul(sky_irr(&F->P, nsl), 0.3f))), 0.62f * k / PI);
        }
        if (tfrom > 1e-3f && !st && sj < 0) return v3(0.002f, 0.002f, 0.002f);
    }
    if (st) return simple_shade(&F->P, &h, vmad(o, d, h.t));
    if (sj >= 0) {
        const Sph *s = &F->S[sj];
        V p = vmad(o, d, best), n = vnorm(vsub(p, s->c));
        V c = vmul(vmulv(s->alb, vadd(vmul(LCOL, maxf(vdot(n, LD), 0)), vmul(sky_irr(&F->P, n), 0.6f))), 1.0f / PI);
        if (in_pit(p)) c = vmul(c, expf(p.y / PITK));
        return c;
    }
    return d.y >= 0 ? sky_rad(&F->P, d.y) : vmul(sky_irr(&F->P, v3(0, -1, 0)), 1.0f / PI);
}

static V pad_spill(const Frame *F, V p, V n, V alb) {
    V acc = v3(0, 0, 0);
    if (p.y > -1.0f || p.z < 0.5f) return acc;
    for (int k = 0; k < NPAD; k++) {
        if (F->padg[k] < 0.01f) continue;
        V q = v3(pad_x(k), PAD_Y1 + 0.05f, PAD_Z);
        V dv = vsub(q, p);
        float dist = vlen(dv);
        if (dist > 5) continue;
        float w = maxf(vdot(n, vmul(dv, 1 / maxf(dist, 1e-3f))), 0) / (1 + (dist / 1.2f) * (dist / 1.2f));
        acc = vadd(acc, vmul(vmulv(alb, F->padc[k]), F->padg[k] * 1.6f * w));
    }
    return acc;
}

static V shade_sphere(const Frame *F, int j, V d, float t, V *emis) {
    const Sph *s = &F->S[j];
    V p = vmad(CP, d, t);
    V n = vnorm(vsub(p, s->c));
    V v = vmul(d, -1);
    float ndl = maxf(vdot(n, LD), 0);
    float S = 0;
    if (ndl > 0) {
        V po = vmad(p, n, 2e-3f);
        S = static_any(po, LD, INF, 0) ? 0.f : 1.f;
        if (S > 0 && p.y < 0.3f) { float tt; if (slab_hit(F, po, LD, 1e-4f, INF, &tt, NULL)) S = 0; }
        if (S > 0) S *= sph_shadow(F, p, j);
    }
    float A = sph_ao(F, p, n, j);
    V nn = vmulv(n, n);
    V E = vadd(vadd(vmul(n.x > 0 ? s->cube[0] : s->cube[1], nn.x), vmul(n.y > 0 ? s->cube[2] : s->cube[3], nn.y)),
               vmul(n.z > 0 ? s->cube[4] : s->cube[5], nn.z));
    V col = vmul(vmulv(s->alb, vadd(vmul(LCOL, ndl * S), vmul(E, A))), 1.0f / PI);
    float F0 = s->kind == 1 ? 0.06f : 0.05f;
    V hv = vnorm(vadd(LD, v));
    float ndh = maxf(vdot(n, hv), 0), ndv = maxf(vdot(n, v), 0);
    float fr = F0 + (1 - F0) * powf(1 - ndv, 5);
    float sp = (0.85f * 428.0f / (8 * PI) * powf(ndh, 420) + 0.22f * 44.0f / (8 * PI) * powf(ndh, 36)) * F0 * S * ndl;
    if (s->kind == 1) sp *= 1.6f;
    col = vadd(col, vmul(LCOL, sp));
    V r = reflectv(d, n);
    V env = env_ray(F, vmad(p, n, 2e-3f), r, j);
    col = vadd(col, vmul(env, fr * (0.35f + 0.65f * A)));
    col = vadd(col, pad_spill(F, p, n, s->alb));
    if (s->emit > 0) { V e = vmul(s->alb, s->emit); col = vadd(col, e); *emis = vadd(*emis, e); }
    if (in_pit(p)) col = vmul(col, expf(p.y / PITK));
    return col;
}

static void sphere_cube(const Frame *F, Sph *s, int self) {
    static V dirs[96];
    static int init = 0;
    if (!init) {
        for (int i = 0; i < 96; i++) {
            float ii = i + 0.5f, phi = acosf(1 - 2 * ii / 96), th = PI * (1 + sqrtf(5)) * ii;
            dirs[i] = v3(cosf(th) * sinf(phi), cosf(phi), sinf(th) * sinf(phi));
        }
        init = 1;
    }
    V rad[96];
    for (int i = 0; i < 96; i++) {
        V d = dirs[i];
        V o = vmad(s->c, d, s->r * 1.02f);
        rad[i] = env_ray(F, o, d, self);
    }
    static const float AX[6][3] = {{1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}};
    for (int a = 0; a < 6; a++) {
        V acc = v3(0, 0, 0);
        for (int i = 0; i < 96; i++) {
            float w = dirs[i].x * AX[a][0] + dirs[i].y * AX[a][1] + dirs[i].z * AX[a][2];
            if (w > 0) acc = vmad(acc, rad[i], w);
        }
        s->cube[a] = vmul(acc, 4 * PI / 96);
    }
}

static void project_box(V c, float rad, float *bx0, float *by0, float *bx1, float *by1) {
    V dv = vsub(c, CP);
    float zc = vdot(dv, CF);
    if (zc < 0.5f) { *bx0 = 1; *bx1 = 0; *by0 = 1; *by1 = 0; return; }
    float th = TANH, asp = (float)W / H;
    float nx = vdot(dv, CR) / (zc * th * asp) - SHX, ny = vdot(dv, CU) / (zc * th) - SHY;
    float px = (nx + 1) * 0.5f * SW, py = (1 - ny) * 0.5f * SH;
    float rp = rad * FOC2 / zc * 1.35f + 3;
    *bx0 = px - rp; *bx1 = px + rp; *by0 = py - rp; *by1 = py + rp;
}

static void load_frame(const float *r, Frame *F) {
    F->s = r[F_S];
    F->P = pal_from(r + F_PAL);
    F->k0 = (int)lrintf(r[F_K0]);
    for (int i = 0; i < NR; i++) F->mask[i] = (uint8_t)lrintf(r[F_MASK + i]);
    for (int k = 0; k < 8; k++) {
        F->padg[k] = r[F_PADS + 4 * k];
        F->padc[k] = v3(r[F_PADS + 4 * k + 1], r[F_PADS + 4 * k + 2], r[F_PADS + 4 * k + 3]);
    }
    F->ns = (int)r[F_NS]; F->nsh = (int)r[F_NSH]; F->nb = (int)r[F_NB];
    if (F->ns > MAXS) F->ns = MAXS;
    if (F->nsh > MAXSH) F->nsh = MAXSH;
    if (F->nb > MAXB) F->nb = MAXB;
    for (int j = 0; j < F->ns; j++) {
        const float *q = r + F_SPH + 12 * j;
        Sph *s = &F->S[j];
        s->c = v3(q[0], q[1], q[2]); s->r = q[3]; s->alb = v3(q[4], q[5], q[6]); s->kind = (int)q[7]; s->emit = q[8];
        s->shreach = 12.0f * s->r;
        project_box(s->c, s->r, &s->bx0, &s->by0, &s->bx1, &s->by1);
    }
    for (int j = 0; j < F->nb; j++) {
        const float *q = r + F_BLOB + 4 * j;
        F->B[j].x = q[0]; F->B[j].z = q[1]; F->B[j].rad = q[2]; F->B[j].str = q[3];
    }
    for (int j = 0; j < F->nsh; j++) {
        const float *q = r + F_SHARD + 16 * j;
        Shard *s = &F->D[j];
        s->c = v3(q[0], q[1], q[2]); s->h = v3(q[3], q[4], q[5]);
        for (int k = 0; k < 9; k++) s->R[k] = q[6 + k];
        s->tint = q[15];
        project_box(s->c, vlen(s->h), &s->bx0, &s->by0, &s->bx1, &s->by1);
    }
    for (int j = 0; j < F->ns; j++) sphere_cube(F, &F->S[j], j);
}

static inline float aces(float x) {
    x = maxf(x, 0) * EXPO;
    float y = (x * (2.51f * x + 0.03f)) / (x * (2.43f * x + 0.59f) + 0.14f);
    y = clampf(y, 0, 1);
    return y <= 0.0031308f ? 12.92f * y : 1.055f * powf(y, 1 / 2.4f) - 0.055f;
}

#define LAY(k) (SL[(size_t)(k) * SN + i])

static V shade_sub(const Frame *F, int px, int py, V *emis) {
    size_t i = (size_t)py * SW + px;
    V d = camdir(px + 0.5f, py + 0.5f);
    float sx = (px + 0.5f) / SW, sy = (py + 0.5f) / SH;
    float ts = LAY(L_T);
    int mat = (int)LAY(L_MAT);
    float best = ts;
    int kind = 0, sj = -1;   /* 0 static, 1 tile top, 2 wall, 3 sphere, 4 shard */
    V wn = v3(0, 1, 0);
    float tp = LAY(L_TP);
    int tk = 0, tc = 0;
    float lx = 0, lz = 0;
    if (tp > 0) {
        V p = vmad(CP, d, tp);
        float u = (p.z - F->s) / T;
        float kf = floorf(u);
        tk = (int)kf; lz = (u - kf) * T;
        float xc = p.x + LHW;
        tc = (int)floorf(xc / T); lx = xc - tc * T;
        float g2 = GAP * 0.5f;
        int here = tile_present(F, tk, tc);
        if (here && lx > g2 && lx < T - g2 && lz > g2 && lz < T - g2) { best = tp; kind = 1; }
        else if (here && grout_at(F, tk, tc, lx, lz)) {
            best = tp; kind = 5;
        } else {
            float tw; V nw;
            if (slab_hit(F, CP, d, tp - 1e-3f, ts, &tw, &nw)) { best = tw; kind = 2; wn = nw; }
        }
    }
    for (int j = 0; j < F->ns; j++) {
        const Sph *s = &F->S[j];
        if (px < s->bx0 || px > s->bx1 || py < s->by0 || py > s->by1) continue;
        float t = sphere_t(CP, d, s->c, s->r, 0.1f);
        if (t < best || (kind == 0 && mat == M_CHUTE && t < ts + 4.0f && t < INF)) { best = t; kind = 3; sj = j; }
    }
    int shg = 0;
    for (int j = 0; j < F->nsh; j++) {
        const Shard *s = &F->D[j];
        if (px < s->bx0 || px > s->bx1 || py < s->by0 || py > s->by1) continue;
        float t; V n;
        int g = shard_hit(s, CP, d, 0.1f, best, &t, &n);
        if (g) { best = t; kind = 4; sj = j; wn = n; shg = g; }
    }
    V col;
    V bgc = background(&F->P, sx, sy);
    if (kind == 3) {
        col = shade_sphere(F, sj, d, best, emis);
    } else if (kind == 4) {
        V p = vmad(CP, d, best);
        const Shard *s = &F->D[sj];
        V alb = vmul(TILEC, shg == 2 ? 1.0f : 0.78f * s->tint);
        float ndl = maxf(vdot(wn, LD), 0);
        col = vmul(vmulv(alb, vadd(vmul(LCOL, ndl * 0.9f), vmul(sky_irr(&F->P, wn), 0.75f))), 1.0f / PI);
        if (p.y < 0) col = vmul(col, expf(p.y / PITK));
    } else if (kind == 1) {
        V p = vmad(CP, d, tp);
        float g2 = GAP * 0.5f, bev = 0.17f;
        float ex0 = lx - g2, ex1 = (T - g2) - lx, ez0 = lz - g2, ez1 = (T - g2) - lz;
        V n = v3(0, 1, 0);
        if (ex0 < bev) n.x -= tilt(ex0 / bev);
        if (ex1 < bev) n.x += tilt(ex1 / bev);
        if (ez0 < bev) n.z -= tilt(ez0 / bev);
        if (ez1 < bev) n.z += tilt(ez1 / bev);
        n = vnorm(n);
        float var = 0.955f + 0.07f * hash2(tk * 7 + 3, tc * 13 + 1);
        float fz = p.z - F->s;
        float speck = 0.975f + 0.05f * vnoise(p.x * 3.1f, fz * 3.1f) + 0.02f * vnoise(p.x * 11.0f, fz * 11.0f);
        V alb = vmul(TILEC, var * speck);
        float sh = sph_shadow(F, p, -1) * blob_shadow(F, p);
        float direct = LAY(L_PDIR) * (maxf(vdot(n, LD), 0) / LD.y) * sh;
        float dmin = minf(minf(ex0, ex1), minf(ez0, ez1));
        float eao = 1 - 0.20f * expf(-dmin / 0.07f);
        /* a little darker along the rim of a hole */
        int hn = hole_at(F, tk, tc - 1) * (ex0 < 0.5f) + hole_at(F, tk, tc + 1) * (ex1 < 0.5f) +
                 hole_at(F, tk - 1, tc) * (ez0 < 0.5f) + hole_at(F, tk + 1, tc) * (ez1 < 0.5f);
        if (hn) eao *= 1 - 0.18f * expf(-dmin / 0.12f);
        float amb = LAY(L_PAO) * eao * sph_ao(F, p, n, -1) * (0.55f + 0.45f * sh);
        col = vmul(vmulv(alb, vadd(vmul(LCOL, direct), vmul(sky_irr(&F->P, n), amb))), 1.0f / PI);
        V v = vmul(d, -1);
        float ndv = maxf(vdot(n, v), 0);
        float fr = 0.04f + 0.96f * powf(1 - ndv, 5);
        V r = reflectv(d, n);
        V refl = vadd(vmul(sky_rad(&F->P, r.y), LAY(L_PRV)), vmul(v3(LAY(L_PRR), LAY(L_PRG), LAY(L_PRB)), 1 - LAY(L_PRV)));
        float bt = INF; int bj = -1;
        V po = vmad(p, v3(0, 1, 0), 1e-3f);
        for (int j = 0; j < F->ns; j++) {
            float t = sphere_t(po, r, F->S[j].c, F->S[j].r, 1e-3f);
            if (t < bt) { bt = t; bj = j; }
        }
        if (bj >= 0 && bt < 40) {
            const Sph *s = &F->S[bj];
            V q = vmad(po, r, bt), qn = vnorm(vsub(q, s->c));
            float qd = maxf(vdot(qn, LD), 0);
            refl = vmul(vmulv(s->alb, vadd(vmul(LCOL, qd), vmul(sky_irr(&F->P, qn), 0.7f))), 1.0f / PI);
            if (s->emit > 0) refl = vadd(refl, vmul(s->alb, s->emit));
        }
        col = vadd(col, vmul(refl, fr * 0.85f * (0.4f + 0.6f * amb)));
        V hv = vnorm(vadd(LD, v));
        float ndh = maxf(vdot(n, hv), 0);
        col = vadd(col, vmul(LCOL, 0.04f * (110.0f / (8 * PI)) * powf(ndh, 100) * direct));
        col = vadd(col, pad_spill(F, p, n, alb));
    } else if (kind == 5) {
        /* grout between two tiles */
        V p = vmad(CP, d, tp);
        float sh = sph_shadow(F, p, -1) * blob_shadow(F, p);
        V alb = v3(0.10f, 0.095f, 0.085f);
        col = vmul(vmulv(alb, vadd(vmul(LCOL, LAY(L_PDIR) * sh * 0.6f), vmul(sky_irr(&F->P, v3(0, 1, 0)), LAY(L_PAO) * 0.45f))), 1.0f / PI);
    } else if (kind == 2) {
        V p = vmad(CP, d, best);
        float ndl = maxf(vdot(wn, LD), 0);
        float vis = 0;
        if (ndl > 0) { float tt; vis = slab_hit(F, vmad(p, wn, 1e-3f), LD, 1e-4f, INF, &tt, NULL) ? 0.f : 1.f; }
        V alb = vmul(TILEC, 0.62f);
        col = vmul(vmulv(alb, vadd(vmul(LCOL, ndl * vis * 0.7f), vmul(sky_irr(&F->P, wn), 0.3f))), 1.0f / PI);
        col = vmul(col, expf(p.y / 0.25f));
    } else {
        if (mat == M_BG && ts >= INF * 0.5f) col = bgc;
        else if (mat == M_CHUTE) col = v3(0.0025f, 0.0025f, 0.003f);
        else {
            V p = vmad(CP, d, ts);
            V n = v3(LAY(L_NX), LAY(L_NY), LAY(L_NZ));
            V alb = matalb(&F->P, mat, v3(LAY(L_AR), LAY(L_AG), LAY(L_AB)));
            float sh = 1;
            if (p.y > -6.0f && p.z > -40.0f) sh = sph_shadow(F, p, -1);
            float direct = LAY(L_DIR) * sh;
            float ao = LAY(L_AO);
            if (p.y > -6.0f && p.z > -30.0f) ao *= sph_ao(F, p, n, -1);
            col = vmul(vmulv(alb, vadd(vmul(LCOL, direct), vmul(sky_irr(&F->P, n), ao))), 1.0f / PI);
            col = vadd(col, vmul(sky_rad(&F->P, LAY(L_RY)), LAY(L_SPEC)));
            if (mat == M_WOOD || mat == M_BRASS || mat == M_PAD) {
                V v = vmul(d, -1);
                V hv = vnorm(vadd(LD, v));
                float ndh = maxf(vdot(n, hv), 0);
                float ex = mat == M_BRASS ? 60.0f : 45.0f, k = mat == M_BRASS ? 0.5f : 0.045f;
                col = vadd(col, vmul(mat == M_BRASS ? vmulv(LCOL, alb) : LCOL, k * ((ex + 8) / (8 * PI)) * powf(ndh, ex) * direct));
            }
            int pk = (int)LAY(L_PADK);
            if (pk >= 0 && pk < NPAD && F->padg[pk] > 0.005f) {
                float g = F->padg[pk];
                if (mat == M_PAD) {
                    V p2 = vsub(p, v3(pad_x(pk), 0, PAD_Z));
                    float q = sqrtf(p2.x * p2.x + p2.z * p2.z) / PAD_R;
                    float ring = n.y > 0.5f ? (0.55f + 0.45f * q * q) : 0.8f;
                    V e = vmul(F->padc[pk], (1.6f * g + 0.04f) * ring);
                    col = vadd(col, e);
                    *emis = vadd(*emis, e);
                } else if (mat == M_BRASS) {
                    V e = vmul(F->padc[pk], 0.35f * g);
                    col = vadd(col, e);
                } else col = vadd(col, vmul(vmulv(alb, F->padc[pk]), g * 1.4f * LAY(L_SPILL)));
            }
            if (in_pit(p)) col = vmul(col, expf(p.y / PITK));
        }
    }
    if (best < INF * 0.5f && best > FOGS) {
        float f = clampf((best - FOGS) / FOGD, 0, 1);
        col = vlerp(col, bgc, f);
    }
    return col;
}

static void blur_h(float *a, float *tmp, int w, int h, int r) {
    for (int y = 0; y < h; y++)
        for (int c = 0; c < 3; c++) {
            float acc = 0; int n = 0;
            for (int x = -r; x <= r; x++) if (x >= 0 && x < w) { acc += a[(y * w + x) * 3 + c]; n++; }
            for (int x = 0; x < w; x++) {
                tmp[(y * w + x) * 3 + c] = acc / (2 * r + 1);
                int xo = x - r, xi = x + r + 1;
                if (xo >= 0) acc -= a[(y * w + xo) * 3 + c];
                if (xi < w) acc += a[(y * w + xi) * 3 + c];
            }
        }
}
static void blur(float *a, int w, int h, int r, int passes) {
    float *tmp = (float *)malloc(sizeof(float) * w * h * 3);
    float *tr = (float *)malloc(sizeof(float) * w * h * 3);
    for (int p = 0; p < passes; p++) {
        blur_h(a, tmp, w, h, r);
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) for (int c = 0; c < 3; c++) tr[(x * h + y) * 3 + c] = tmp[(y * w + x) * 3 + c];
        blur_h(tr, tmp, h, w, r);
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) for (int c = 0; c < 3; c++) a[(y * w + x) * 3 + c] = tmp[(x * h + y) * 3 + c];
    }
    free(tmp); free(tr);
}

static void run_frames(const char *sbin, const char *fbin, int f0, int f1) {
    int fd = open(sbin, O_RDONLY);
    if (fd < 0) { fprintf(stderr, "no static %s\n", sbin); exit(4); }
    struct stat st; fstat(fd, &st);
    void *m = mmap(NULL, st.st_size, PROT_READ, MAP_SHARED, fd, 0);
    if (m == MAP_FAILED) { fprintf(stderr, "mmap failed\n"); exit(4); }
    int *hdr = (int *)m;
    if (hdr[0] != 0x424c4b42 || hdr[1] != SW || hdr[2] != SH || hdr[3] != NL) { fprintf(stderr, "static mismatch\n"); exit(4); }
    SL = (float *)((char *)m + 16);
    SN = (size_t)SW * SH;
    FILE *ff = fopen(fbin, "rb");
    if (!ff) { fprintf(stderr, "no frames %s\n", fbin); exit(4); }
    float *rec = (float *)malloc(sizeof(float) * REC);
    Frame *F = (Frame *)malloc(sizeof(Frame));
    float *lin = (float *)malloc(sizeof(float) * W * H * 3);
    float *em = (float *)malloc(sizeof(float) * W * H * 3);
    int qw = W / 4, qh = H / 4;
    float *q1 = (float *)malloc(sizeof(float) * qw * qh * 3), *q2 = (float *)malloc(sizeof(float) * qw * qh * 3);
    uint8_t *out = (uint8_t *)malloc(W * H * 3);
    for (int f = f0; f < f1; f++) {
        fseek(ff, (long)f * REC * sizeof(float), SEEK_SET);
        if (fread(rec, sizeof(float), REC, ff) != REC) { fprintf(stderr, "short frames file at %d\n", f); exit(5); }
        load_frame(rec, F);
#pragma omp parallel for schedule(dynamic, 4)
        for (int oy = 0; oy < H; oy++) {
            for (int ox = 0; ox < W; ox++) {
                V acc = v3(0, 0, 0), e = v3(0, 0, 0);
                for (int sy = 0; sy < 2; sy++)
                    for (int sx = 0; sx < 2; sx++) acc = vadd(acc, shade_sub(F, 2 * ox + sx, 2 * oy + sy, &e));
                size_t o = ((size_t)oy * W + ox) * 3;
                lin[o] = acc.x * 0.25f; lin[o + 1] = acc.y * 0.25f; lin[o + 2] = acc.z * 0.25f;
                em[o] = e.x * 0.25f; em[o + 1] = e.y * 0.25f; em[o + 2] = e.z * 0.25f;
            }
        }
        /* bloom from the glowing parts, at quarter size */
        float emax = 0;
        for (size_t k = 0; k < (size_t)W * H * 3; k++) if (em[k] > emax) emax = em[k];
        if (emax > 0.01f) {
            for (int y = 0; y < qh; y++)
                for (int x = 0; x < qw; x++)
                    for (int c = 0; c < 3; c++) {
                        float a = 0;
                        for (int yy = 0; yy < 4; yy++) for (int xx = 0; xx < 4; xx++) a += em[(((size_t)(4 * y + yy)) * W + 4 * x + xx) * 3 + c];
                        q1[(y * qw + x) * 3 + c] = q2[(y * qw + x) * 3 + c] = a / 16;
                    }
            blur(q1, qw, qh, 4, 3);
            blur(q2, qw, qh, 1, 2);
#pragma omp parallel for
            for (int y = 0; y < H; y++)
                for (int x = 0; x < W; x++) {
                    float fx = (x + 0.5f) / 4 - 0.5f, fy = (y + 0.5f) / 4 - 0.5f;
                    int x0 = (int)floorf(fx), y0 = (int)floorf(fy);
                    float ax = fx - x0, ay = fy - y0;
                    int xa = x0 < 0 ? 0 : (x0 >= qw ? qw - 1 : x0), xb = x0 + 1 >= qw ? qw - 1 : (x0 + 1 < 0 ? 0 : x0 + 1);
                    int ya = y0 < 0 ? 0 : (y0 >= qh ? qh - 1 : y0), yb = y0 + 1 >= qh ? qh - 1 : (y0 + 1 < 0 ? 0 : y0 + 1);
                    for (int c = 0; c < 3; c++) {
                        float w1 = (q1[(ya * qw + xa) * 3 + c] * (1 - ax) + q1[(ya * qw + xb) * 3 + c] * ax) * (1 - ay) +
                                   (q1[(yb * qw + xa) * 3 + c] * (1 - ax) + q1[(yb * qw + xb) * 3 + c] * ax) * ay;
                        float w2 = (q2[(ya * qw + xa) * 3 + c] * (1 - ax) + q2[(ya * qw + xb) * 3 + c] * ax) * (1 - ay) +
                                   (q2[(yb * qw + xa) * 3 + c] * (1 - ax) + q2[(yb * qw + xb) * 3 + c] * ax) * ay;
                        lin[((size_t)y * W + x) * 3 + c] += 0.95f * (0.75f * w1 + 0.35f * w2);
                    }
                }
        }
#pragma omp parallel for
        for (int y = 0; y < H; y++)
            for (int x = 0; x < W; x++) {
                float sx = (x + 0.5f) / W, sy = (y + 0.5f) / H;
                float dx = sx - 0.5f, dy = (sy - 0.5f) * ((float)H / W) * 0.62f;
                float vg = 1 - VIG * (dx * dx + dy * dy) * 2.2f;
                float dith = (hash2(x * 3 + f * 17, y * 5 + f * 31) - 0.5f) / 255.0f;
                for (int c = 0; c < 3; c++) {
                    float v = aces(lin[((size_t)y * W + x) * 3 + c] * vg) + dith;
                    v = clampf(v, 0, 1);
                    out[((size_t)y * W + x) * 3 + c] = (uint8_t)(v * 255 + 0.5f);
                }
            }
        fwrite(out, 1, (size_t)W * H * 3, stdout);
        fflush(stdout);
    }
    fclose(ff);
}

int main(int argc, char **argv) {
    if (argc < 4) { fprintf(stderr, "usage: render static scene.txt static.bin | render frames scene.txt static.bin frames.bin f0 f1\n"); return 1; }
    read_scene(argv[2]);
    if (!strcmp(argv[1], "static")) run_static(argv[3]);
    else if (!strcmp(argv[1], "frames") && argc >= 7) run_frames(argv[3], argv[4], atoi(argv[5]), atoi(argv[6]));
    else { fprintf(stderr, "bad mode\n"); return 1; }
    return 0;
}
