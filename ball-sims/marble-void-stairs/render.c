// Moving-camera ray tracer for the marble void shaft.
//   render bake  scene.txt look.txt bake.bin
//   render video scene.txt look.txt bake.bin pos.bin colors.bin cam.bin W H f0 f1   > raw rgb24 frames on stdout
// The static set's light (soft key shadows, ambient occlusion) is baked once into lightmaps; marbles get analytic
// soft shadows and occlusion from each other every frame, so frames are noise-free.
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>

#define MAXB 512
#define MAXC 1024
#define MAXD 8
#define MAXCL 64
#define PI 3.14159265f

typedef struct { float x, y, z; } v3;
static inline v3 V(float x, float y, float z) { v3 r = {x, y, z}; return r; }
static inline v3 add(v3 a, v3 b) { return V(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline v3 sub(v3 a, v3 b) { return V(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline v3 mul(v3 a, float s) { return V(a.x * s, a.y * s, a.z * s); }
static inline v3 vmul(v3 a, v3 b) { return V(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline v3 cross(v3 a, v3 b) { return V(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline float len(v3 a) { return sqrtf(dot(a, a)); }
static inline v3 norm(v3 a) { float l = len(a); return l > 1e-20f ? mul(a, 1.f / l) : a; }
static inline float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float smooth(float a, float b, float x) { float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
static inline int bad(float x) { uint32_t u; memcpy(&u, &x, 4); return (u & 0x7f800000u) == 0x7f800000u; }
static inline float vc(v3 a, int k) { return k == 0 ? a.x : k == 1 ? a.y : a.z; }

typedef struct { v3 c, a[3]; float h[3]; int mat, grain; int lm[6], lw[6], lh[6]; } Box;
typedef struct { v3 a, b; float r; int mat; } Cap;
typedef struct { int wall; float u0, u1, zb, h, depth, t0, dur; } Door;
typedef struct { int wall; float u, z, s; } Cloud;

static Box BX[MAXB]; static int nbx;
static Cap CP[MAXC]; static int ncp;
static Door DR[MAXD]; static int ndr;
static Cloud CL[MAXCL]; static int ncl;
static float S, ZTOP, R;

// look
static v3 LDIR, WALLC, WOOD, PLASTER, METAL, CABLE, WHITE, CLOUDC, AMBT;
static float KEY, AMB, SKY, EXPO, LANG, MMIN, MMIN0, MMIN1, ZLO = -90.0f, TEX = 0.03f;
static float LPZ[32], LPL[32]; static int NLP;
static float depth_fade(float z); static float depth_fade0(float z);
static float LIGHTB = 1;

// lightmaps: 2 floats per texel (key visibility, ambient occlusion)
static float *LM; static long nlm;
static int WLW, WLH; static long WLOFF[4];

// ---------------------------------------------------------------- static BVH over boxes and capsules
typedef struct { v3 lo, hi; int left, right, start, count; } Node;
static Node *NODES; static int nnodes; static int *PRIMS; static int nprims;
typedef struct { v3 lo, hi, c; } PB;
static PB *pbox;

static void prim_bounds(int p, v3 *lo, v3 *hi) {
    if (p < nbx) {
        Box *b = &BX[p]; v3 e = V(0, 0, 0);
        for (int k = 0; k < 3; k++) { e.x += fabsf(b->a[k].x) * b->h[k]; e.y += fabsf(b->a[k].y) * b->h[k]; e.z += fabsf(b->a[k].z) * b->h[k]; }
        *lo = sub(b->c, e); *hi = add(b->c, e);
    } else {
        Cap *c = &CP[p - nbx]; float r = c->r;
        *lo = V(fminf(c->a.x, c->b.x) - r, fminf(c->a.y, c->b.y) - r, fminf(c->a.z, c->b.z) - r);
        *hi = V(fmaxf(c->a.x, c->b.x) + r, fmaxf(c->a.y, c->b.y) + r, fmaxf(c->a.z, c->b.z) + r);
    }
}

static int build_node(int start, int count) {
    int ni = nnodes++;
    Node *n = &NODES[ni];
    v3 lo = V(1e9, 1e9, 1e9), hi = V(-1e9, -1e9, -1e9), clo = lo, chi = hi;
    for (int i = start; i < start + count; i++) {
        PB *b = &pbox[PRIMS[i]];
        lo = V(fminf(lo.x, b->lo.x), fminf(lo.y, b->lo.y), fminf(lo.z, b->lo.z));
        hi = V(fmaxf(hi.x, b->hi.x), fmaxf(hi.y, b->hi.y), fmaxf(hi.z, b->hi.z));
        clo = V(fminf(clo.x, b->c.x), fminf(clo.y, b->c.y), fminf(clo.z, b->c.z));
        chi = V(fmaxf(chi.x, b->c.x), fmaxf(chi.y, b->c.y), fmaxf(chi.z, b->c.z));
    }
    n->lo = lo; n->hi = hi; n->start = start; n->count = count; n->left = n->right = -1;
    if (count <= 2) return ni;
    v3 ext = sub(chi, clo);
    int ax = ext.x > ext.y ? (ext.x > ext.z ? 0 : 2) : (ext.y > ext.z ? 1 : 2);
    float mid = (vc(clo, ax) + vc(chi, ax)) * 0.5f;
    int i = start, j = start + count - 1;
    while (i <= j) { if (vc(pbox[PRIMS[i]].c, ax) < mid) i++; else { int t = PRIMS[i]; PRIMS[i] = PRIMS[j]; PRIMS[j] = t; j--; } }
    int nl = i - start;
    if (nl == 0 || nl == count) nl = count / 2;
    int l = build_node(start, nl);
    int r = build_node(start + nl, count - nl);
    NODES[ni].left = l; NODES[ni].right = r; NODES[ni].count = 0;
    return ni;
}

static inline int ray_aabb(v3 o, v3 inv, v3 lo, v3 hi, float tmax) {
    float t1 = (lo.x - o.x) * inv.x, t2 = (hi.x - o.x) * inv.x;
    float tn = fminf(t1, t2), tf = fmaxf(t1, t2);
    t1 = (lo.y - o.y) * inv.y; t2 = (hi.y - o.y) * inv.y; tn = fmaxf(tn, fminf(t1, t2)); tf = fminf(tf, fmaxf(t1, t2));
    t1 = (lo.z - o.z) * inv.z; t2 = (hi.z - o.z) * inv.z; tn = fmaxf(tn, fminf(t1, t2)); tf = fminf(tf, fmaxf(t1, t2));
    return tf >= fmaxf(tn, 0) && tn < tmax;
}

// OBB: returns t (or -1), face index axis*2+(sign<0)
static inline float ray_box(const Box *b, v3 o, v3 d, int *face) {
    v3 oc = sub(o, b->c);
    float tn = -1e30f, tf = 1e30f; int fa = 0, fs = 0;
    for (int k = 0; k < 3; k++) {
        float ol = dot(oc, b->a[k]), dl = dot(d, b->a[k]), h = b->h[k];
        if (fabsf(dl) < 1e-12f) { if (ol < -h || ol > h) return -1; continue; }
        float t1 = (-h - ol) / dl, t2 = (h - ol) / dl;
        int s1 = -1;
        if (t1 > t2) { float t = t1; t1 = t2; t2 = t; s1 = 1; }
        if (t1 > tn) { tn = t1; fa = k; fs = s1; }
        if (t2 < tf) tf = t2;
        if (tn > tf) return -1;
    }
    if (tn < 1e-5f) return -1;
    *face = fa * 2 + (fs < 0 ? 1 : 0);
    return tn;
}

static inline float ray_cap(const Cap *c, v3 ro, v3 rd) {
    v3 ba = sub(c->b, c->a), oa = sub(ro, c->a);
    float baba = dot(ba, ba), bard = dot(ba, rd), baoa = dot(ba, oa), rdoa = dot(rd, oa), oaoa = dot(oa, oa);
    float a = baba - bard * bard, b = baba * rdoa - baoa * bard, cc = baba * oaoa - baoa * baoa - c->r * c->r * baba;
    float h = b * b - a * cc;
    if (h >= 0 && a > 1e-12f) {
        float t = (-b - sqrtf(h)) / a, y = baoa + t * bard;
        if (y > 0 && y < baba) return t > 1e-5f ? t : -1;
        v3 oc = (y <= 0) ? oa : sub(ro, c->b);
        b = dot(rd, oc); cc = dot(oc, oc) - c->r * c->r; h = b * b - cc;
        if (h > 0) { t = -b - sqrtf(h); return t > 1e-5f ? t : -1; }
    } else if (a <= 1e-12f) {
        // parallel to the axis: test the end spheres
        float best = -1;
        for (int e = 0; e < 2; e++) {
            v3 oc = sub(ro, e ? c->b : c->a); float bb = dot(rd, oc), c2 = dot(oc, oc) - c->r * c->r, hh = bb * bb - c2;
            if (hh > 0) { float t = -bb - sqrtf(hh); if (t > 1e-5f && (best < 0 || t < best)) best = t; }
        }
        return best;
    }
    return -1;
}

typedef struct { float t; int kind, idx, face; } Hit;   // kind: 0 none, 1 sky, 2 wall, 3 box, 4 cap, 5 marble

static int in_hole_w(int w, float u, float z) {
    for (int i = 0; i < ndr; i++) if (DR[i].wall == w && u > DR[i].u0 && u < DR[i].u1 && z > DR[i].zb && z < DR[i].zb + DR[i].h) return 1;
    return 0;
}

// walls and the top opening
static void hit_walls(v3 o, v3 d, Hit *h) {
    float tw = 1e30f; int bw = -1;
    for (int w = 0; w < 4; w++) {
        float t, u, z;
        if (w == 0) { if (d.x <= 0) continue; t = (S - o.x) / d.x; }
        else if (w == 1) { if (d.x >= 0) continue; t = (-S - o.x) / d.x; }
        else if (w == 2) { if (d.y <= 0) continue; t = (S - o.y) / d.y; }
        else { if (d.y >= 0) continue; t = (-S - o.y) / d.y; }
        if (t <= 1e-5f || t >= tw) continue;
        v3 p = add(o, mul(d, t));
        u = w < 2 ? p.y : p.x; z = p.z;
        if (fabsf(u) > S + 0.01f) continue;
        if (in_hole_w(w, u, z)) continue;
        tw = t; bw = w;
    }
    if (d.z > 0) {
        float tt = (ZTOP - o.z) / d.z;
        if (tt > 0 && tt < tw) { if (tt < h->t) { h->t = tt; h->kind = 1; } return; }
    }
    if (bw >= 0 && tw < h->t) { h->t = tw; h->kind = 2; h->idx = bw; }
}

static void hit_static(v3 o, v3 d, Hit *h) {
    v3 inv = V(1.f / d.x, 1.f / d.y, 1.f / d.z);
    int stack[64], sp = 0; stack[sp++] = 0;
    while (sp) {
        Node *n = &NODES[stack[--sp]];
        if (!ray_aabb(o, inv, n->lo, n->hi, h->t)) continue;
        if (n->left < 0) {
            for (int i = n->start; i < n->start + n->count; i++) {
                int p = PRIMS[i];
                if (p < nbx) { int f; float t = ray_box(&BX[p], o, d, &f); if (t > 0 && t < h->t) { h->t = t; h->kind = 3; h->idx = p; h->face = f; } }
                else { float t = ray_cap(&CP[p - nbx], o, d); if (t > 0 && t < h->t) { h->t = t; h->kind = 4; h->idx = p - nbx; } }
            }
        } else { stack[sp++] = n->left; stack[sp++] = n->right; }
    }
}

static int occluded(v3 o, v3 d, float tmax, int walls) {
    Hit h = {tmax, 0, 0, 0};
    if (walls) { hit_walls(o, d, &h); if (h.kind == 2) return 1; h.kind = 0; }
    hit_static(o, d, &h);
    return h.kind != 0;
}

static float occl_frac(v3 o, v3 d, float tmax, int walls) {  // 1 at the surface, 0 at tmax
    Hit h = {tmax, 0, 0, 0};
    if (walls) hit_walls(o, d, &h);
    if (h.kind == 1) h.kind = 0, h.t = tmax;
    hit_static(o, d, &h);
    if (h.kind == 0) return 0;
    float f = h.t / tmax; return 1 - f * f;
}

// ---------------------------------------------------------------- loading
static void load_scene(const char *path) {
    FILE *f = fopen(path, "r"); if (!f) { perror(path); exit(1); }
    char tag[32];
    while (fscanf(f, "%31s", tag) == 1) {
        if (!strcmp(tag, "S")) { if (fscanf(f, "%f %f %f", &S, &ZTOP, &R) != 3) exit(2); }
        else if (!strcmp(tag, "box")) {
            Box *b = &BX[nbx++]; int coll;
            if (fscanf(f, "%d %d %d %f %f %f", &b->mat, &b->grain, &coll, &b->c.x, &b->c.y, &b->c.z) != 6) exit(2);
            for (int k = 0; k < 3; k++) if (fscanf(f, "%f %f %f", &b->a[k].x, &b->a[k].y, &b->a[k].z) != 3) exit(2);
            if (fscanf(f, "%f %f %f", &b->h[0], &b->h[1], &b->h[2]) != 3) exit(2);
        } else if (!strcmp(tag, "cap")) {
            Cap *c = &CP[ncp++];
            if (fscanf(f, "%d %f %f %f %f %f %f %f", &c->mat, &c->a.x, &c->a.y, &c->a.z, &c->b.x, &c->b.y, &c->b.z, &c->r) != 8) exit(2);
        } else if (!strcmp(tag, "door")) {
            Door *d = &DR[ndr++]; float burst, rate, speed, kill; int pal;
            if (fscanf(f, "%d %f %f %f %f %f %f %f %f %f %f %d %f", &d->wall, &d->u0, &d->u1, &d->zb, &d->h, &d->depth, &d->t0, &d->dur, &burst, &rate, &speed, &pal, &kill) != 13) exit(2);
        } else if (!strcmp(tag, "cloud")) {
            Cloud *c = &CL[ncl++];
            if (fscanf(f, "%d %f %f %f", &c->wall, &c->u, &c->z, &c->s) != 4) exit(2);
        } else { int ch; while ((ch = fgetc(f)) != '\n' && ch != EOF) {} }
    }
    fclose(f);
}

static void load_look(const char *path) {
    FILE *f = fopen(path, "r"); if (!f) { perror(path); exit(1); }
    char k[64]; float a, b, c;
    while (fscanf(f, "%63s %f %f %f", k, &a, &b, &c) == 4) {
        v3 vv = V(a, b, c);
        if (!strcmp(k, "light")) LDIR = norm(vv); else if (!strcmp(k, "wall")) WALLC = vv; else if (!strcmp(k, "wood")) WOOD = vv;
        else if (!strcmp(k, "plaster")) PLASTER = vv; else if (!strcmp(k, "metal")) METAL = vv; else if (!strcmp(k, "cable")) CABLE = vv;
        else if (!strcmp(k, "white")) WHITE = vv; else if (!strcmp(k, "cloud")) CLOUDC = vv; else if (!strcmp(k, "ambtint")) AMBT = vv;
        else if (!strcmp(k, "key")) KEY = a; else if (!strcmp(k, "amb")) AMB = a; else if (!strcmp(k, "sky")) SKY = a;
        else if (!strcmp(k, "exposure")) EXPO = a; else if (!strcmp(k, "langle")) LANG = a * PI / 180.f;
        else if (!strcmp(k, "lp")) { LPZ[NLP] = a; LPL[NLP] = b; NLP++; } else if (!strcmp(k, "mmin")) { MMIN = a; MMIN0 = b; MMIN1 = c; }
    }
    fclose(f);
}

static void build_bvh(void) {
    nprims = nbx + ncp;
    PRIMS = malloc(sizeof(int) * nprims); pbox = malloc(sizeof(PB) * nprims); NODES = malloc(sizeof(Node) * 2 * nprims + 4);
    for (int i = 0; i < nprims; i++) { PRIMS[i] = i; prim_bounds(i, &pbox[i].lo, &pbox[i].hi); pbox[i].c = mul(add(pbox[i].lo, pbox[i].hi), 0.5f); }
    nnodes = 0; build_node(0, nprims);
}

// lightmap layout
static void layout_lm(void) {
    long off = 0;
    for (int b = 0; b < nbx; b++) for (int f = 0; f < 6; f++) {
        int ax = f / 2, i = (ax + 1) % 3, j = (ax + 2) % 3;
        int w = (int)ceilf(2 * BX[b].h[i] / TEX), hh = (int)ceilf(2 * BX[b].h[j] / TEX);
        w = w < 2 ? 2 : w > 160 ? 160 : w; hh = hh < 2 ? 2 : hh > 160 ? 160 : hh;
        BX[b].lm[f] = off; BX[b].lw[f] = w; BX[b].lh[f] = hh; off += (long)w * hh;
    }
    WLW = (int)ceilf(2 * S / TEX); WLH = (int)ceilf((ZTOP - ZLO) / TEX);
    for (int w = 0; w < 4; w++) { WLOFF[w] = off; off += (long)WLW * WLH; }
    nlm = off;
}

static v3 wall_normal(int w) { return w == 0 ? V(-1, 0, 0) : w == 1 ? V(1, 0, 0) : w == 2 ? V(0, -1, 0) : V(0, 1, 0); }
static v3 wall_pt(int w, float u, float z) { return w == 0 ? V(S, u, z) : w == 1 ? V(-S, u, z) : w == 2 ? V(u, S, z) : V(u, -S, z); }

static void basis(v3 n, v3 *t, v3 *b) {
    v3 a = fabsf(n.z) < 0.9f ? V(0, 0, 1) : V(1, 0, 0);
    *t = norm(cross(a, n)); *b = cross(n, *t);
}

static float hash1(uint32_t x) { x ^= x >> 16; x *= 0x7feb352d; x ^= x >> 15; x *= 0x846ca68b; x ^= x >> 16; return (x & 0xffffff) / 16777216.f; }

static void bake_texel(v3 p, v3 n, int seed, float *out) {
    v3 t, b; basis(n, &t, &b);
    v3 lt, lb; basis(LDIR, &lt, &lb);
    int NK = 16, vis = 0;
    for (int k = 0; k < NK; k++) {
        float r1 = ((k % 4) + hash1(seed * 31 + k)) / 4.f, r2 = ((k / 4) + hash1(seed * 17 + k + 99)) / 4.f;
        float ca = 1 - r1 * (1 - cosf(LANG * 0.5f)), sa = sqrtf(fmaxf(0, 1 - ca * ca)), ph = 2 * PI * r2;
        v3 d = norm(add(mul(LDIR, ca), add(mul(lt, sa * cosf(ph)), mul(lb, sa * sinf(ph)))));
        if (dot(d, n) <= 0) continue;
        if (!occluded(add(p, mul(n, 0.002f)), d, 40.f, 0)) vis++;
    }
    int NA = 32; float occ = 0;
    for (int k = 0; k < NA; k++) {
        float r1 = ((k % 4) + hash1(seed * 7 + k * 3)) / 4.f, r2 = ((k / 4) + hash1(seed * 13 + k * 5 + 7)) / 8.f;
        float st = sqrtf(r1), ct = sqrtf(1 - r1), ph = 2 * PI * r2;
        v3 d = add(mul(n, ct), add(mul(t, st * cosf(ph)), mul(b, st * sinf(ph))));
        occ += occl_frac(add(p, mul(n, 0.002f)), d, 0.9f, 1);
    }
    out[0] = (float)vis / NK;
    out[1] = 1 - occ / NA;
}

static void bake(void) {
    LM = malloc(sizeof(float) * 2 * nlm);
    long done = 0;
    for (int b = 0; b < nbx; b++) for (int f = 0; f < 6; f++) {
        Box *bx = &BX[b]; int ax = f / 2, i = (ax + 1) % 3, j = (ax + 2) % 3; float sg = (f & 1) ? -1.f : 1.f;
        v3 n = mul(bx->a[ax], sg);
        int w = bx->lw[f], hh = bx->lh[f];
        #pragma omp parallel for schedule(dynamic, 4)
        for (int y = 0; y < hh; y++) for (int x = 0; x < w; x++) {
            float qi = ((x + 0.5f) / w * 2 - 1) * bx->h[i], qj = ((y + 0.5f) / hh * 2 - 1) * bx->h[j];
            v3 p = add(bx->c, add(mul(bx->a[ax], sg * bx->h[ax]), add(mul(bx->a[i], qi), mul(bx->a[j], qj))));
            bake_texel(p, n, (int)(bx->lm[f] + y * w + x), &LM[2 * (bx->lm[f] + (long)y * w + x)]);
        }
        done += (long)w * hh;
    }
    fprintf(stderr, "baked boxes: %ld texels\n", done);
    for (int wl = 0; wl < 4; wl++) {
        v3 n = wall_normal(wl);
        #pragma omp parallel for schedule(dynamic, 2)
        for (int y = 0; y < WLH; y++) for (int x = 0; x < WLW; x++) {
            float u = -S + (x + 0.5f) * TEX, z = ZLO + (y + 0.5f) * TEX;
            float *o = &LM[2 * (WLOFF[wl] + (long)y * WLW + x)];
            if (in_hole_w(wl, u, z) || (depth_fade0(z - 0.6f) <= 0 && depth_fade0(z + 0.6f) <= 0)) { o[0] = 1; o[1] = 1; continue; }
            bake_texel(add(wall_pt(wl, u, z), mul(n, 0.001f)), n, (int)(WLOFF[wl] + (long)y * WLW + x), o);
        }
        fprintf(stderr, "baked wall %d\n", wl);
    }
}

static inline void lm_sample(long off, int w, int h, float u, float v, float *out) {
    float x = u * w - 0.5f, y = v * h - 0.5f;
    x = clampf(x, 0, w - 1.001f); y = clampf(y, 0, h - 1.001f);
    int x0 = (int)x, y0 = (int)y; float fx = x - x0, fy = y - y0;
    const float *a = &LM[2 * (off + (long)y0 * w + x0)], *b = a + 2, *c = a + 2 * w, *d = c + 2;
    for (int k = 0; k < 2; k++) out[k] = (a[k] * (1 - fx) + b[k] * fx) * (1 - fy) + (c[k] * (1 - fx) + d[k] * fx) * fy;
}

// ---------------------------------------------------------------- marbles (per frame)
static int NM; static v3 *MP; static v3 *MC; static float *MKV; static float (*MAMB)[6]; static float *MDOOR;
static int MBN; typedef struct { v3 lo, hi; int left, right, start, count; } MNode; static MNode *MN; static int *MI; static int mnn;

static int mbuild(int start, int count) {
    int ni = mnn++; MNode *n = &MN[ni];
    v3 lo = V(1e9, 1e9, 1e9), hi = V(-1e9, -1e9, -1e9);
    for (int i = start; i < start + count; i++) { v3 p = MP[MI[i]]; lo = V(fminf(lo.x, p.x), fminf(lo.y, p.y), fminf(lo.z, p.z)); hi = V(fmaxf(hi.x, p.x), fmaxf(hi.y, p.y), fmaxf(hi.z, p.z)); }
    n->lo = sub(lo, V(R, R, R)); n->hi = add(hi, V(R, R, R)); n->start = start; n->count = count; n->left = -1;
    if (count <= 4) return ni;
    v3 e = sub(hi, lo); int ax = e.x > e.y ? (e.x > e.z ? 0 : 2) : (e.y > e.z ? 1 : 2);
    // median split by nth-element (simple partial sort)
    int k = count / 2;
    int lo_i = start, hi_i = start + count - 1, target = start + k;
    while (lo_i < hi_i) {
        float piv = vc(MP[MI[(lo_i + hi_i) / 2]], ax); int i = lo_i, j = hi_i;
        while (i <= j) { while (vc(MP[MI[i]], ax) < piv) i++; while (vc(MP[MI[j]], ax) > piv) j--; if (i <= j) { int t = MI[i]; MI[i] = MI[j]; MI[j] = t; i++; j--; } }
        if (target <= j) hi_i = j; else if (target >= i) lo_i = i; else break;
    }
    int l = mbuild(start, k), r = mbuild(start + k, count - k);
    MN[ni].left = l; MN[ni].right = r;
    return ni;
}

static inline float ray_sphere(v3 o, v3 d, v3 c) {
    v3 oc = sub(o, c); float b = dot(oc, d), cc = dot(oc, oc) - R * R, h = b * b - cc;
    if (h < 0) return -1; float t = -b - sqrtf(h); return t > 1e-4f ? t : -1;
}

static void hit_marbles(v3 o, v3 d, Hit *h, int skip) {
    if (!NM) return;
    v3 inv = V(1.f / d.x, 1.f / d.y, 1.f / d.z);
    int stack[64], sp = 0; stack[sp++] = 0;
    while (sp) {
        MNode *n = &MN[stack[--sp]];
        if (!ray_aabb(o, inv, n->lo, n->hi, h->t)) continue;
        if (n->left < 0) {
            for (int i = n->start; i < n->start + n->count; i++) {
                int m = MI[i]; if (m == skip) continue;
                float t = ray_sphere(o, d, MP[m]); if (t > 0 && t < h->t) { h->t = t; h->kind = 5; h->idx = m; }
            }
        } else { stack[sp++] = n->left; stack[sp++] = n->right; }
    }
}

// 3D grid for marble AO and a light-space grid for marble shadows
static float AG0[3], AGC = 0.36f; static int AGD[3]; static int *AGS, *AGL;
static float LG0[2], LGC = 0.1f; static int LGD[2]; static int *LGS, *LGL; static v3 LE1, LE2;
static float SHMAX = 3.0f;

static void build_grids(void) {
    free(AGS); free(AGL); free(LGS); free(LGL); AGS = AGL = LGS = LGL = NULL;
    if (!NM) return;
    v3 lo = V(1e9, 1e9, 1e9), hi = V(-1e9, -1e9, -1e9);
    for (int i = 0; i < NM; i++) { v3 p = MP[i]; lo = V(fminf(lo.x, p.x), fminf(lo.y, p.y), fminf(lo.z, p.z)); hi = V(fmaxf(hi.x, p.x), fmaxf(hi.y, p.y), fmaxf(hi.z, p.z)); }
    AG0[0] = lo.x - 1; AG0[1] = lo.y - 1; AG0[2] = lo.z - 1;
    AGD[0] = (int)((hi.x - lo.x + 2) / AGC) + 1; AGD[1] = (int)((hi.y - lo.y + 2) / AGC) + 1; AGD[2] = (int)((hi.z - lo.z + 2) / AGC) + 1;
    long nc = (long)AGD[0] * AGD[1] * AGD[2];
    AGS = calloc(nc + 1, sizeof(int)); AGL = malloc(sizeof(int) * NM);
    int *cell = malloc(sizeof(int) * NM);
    for (int i = 0; i < NM; i++) {
        int x = (int)((MP[i].x - AG0[0]) / AGC), y = (int)((MP[i].y - AG0[1]) / AGC), z = (int)((MP[i].z - AG0[2]) / AGC);
        cell[i] = (z * AGD[1] + y) * AGD[0] + x; AGS[cell[i] + 1]++;
    }
    for (long c = 0; c < nc; c++) AGS[c + 1] += AGS[c];
    int *fill = calloc(nc, sizeof(int));
    for (int i = 0; i < NM; i++) AGL[AGS[cell[i]] + fill[cell[i]]++] = i;
    free(fill); free(cell);
    // light space
    basis(LDIR, &LE1, &LE2);
    float ulo = 1e9, uhi = -1e9, vlo = 1e9, vhi = -1e9;
    for (int i = 0; i < NM; i++) { float u = dot(MP[i], LE1), v = dot(MP[i], LE2); ulo = fminf(ulo, u); uhi = fmaxf(uhi, u); vlo = fminf(vlo, v); vhi = fmaxf(vhi, v); }
    float rad = R + SHMAX * tanf(LANG * 0.5f) + 0.01f;
    LG0[0] = ulo - rad - LGC; LG0[1] = vlo - rad - LGC;
    LGD[0] = (int)((uhi - ulo + 2 * rad) / LGC) + 3; LGD[1] = (int)((vhi - vlo + 2 * rad) / LGC) + 3;
    long nl = (long)LGD[0] * LGD[1];
    LGS = calloc(nl + 1, sizeof(int));
    int span = (int)ceilf(rad / LGC);
    for (int pass = 0; pass < 2; pass++) {
        int *cnt = pass ? calloc(nl, sizeof(int)) : NULL;
        if (pass) { for (long c = 0; c < nl; c++) LGS[c + 1] += LGS[c]; LGL = malloc(sizeof(int) * (LGS[nl] + 1)); }
        for (int i = 0; i < NM; i++) {
            float u = dot(MP[i], LE1), v = dot(MP[i], LE2);
            int cx = (int)((u - LG0[0]) / LGC), cy = (int)((v - LG0[1]) / LGC);
            for (int y = cy - span; y <= cy + span; y++) for (int x = cx - span; x <= cx + span; x++) {
                if (x < 0 || y < 0 || x >= LGD[0] || y >= LGD[1]) continue;
                long c = (long)y * LGD[0] + x;
                if (!pass) LGS[c + 1]++; else LGL[LGS[c] + cnt[c]++] = i;
            }
        }
        free(cnt);
    }
}

static float marble_shadow(v3 p, int self) {
    if (!NM) return 1;
    float u = dot(p, LE1), v = dot(p, LE2);
    int cx = (int)((u - LG0[0]) / LGC), cy = (int)((v - LG0[1]) / LGC);
    if (cx < 0 || cy < 0 || cx >= LGD[0] || cy >= LGD[1]) return 1;
    long c = (long)cy * LGD[0] + cx; float vis = 1, tl = tanf(LANG * 0.5f);
    for (int q = LGS[c]; q < LGS[c + 1]; q++) {
        int m = LGL[q]; if (m == self) continue;
        v3 d = sub(MP[m], p); float al = dot(d, LDIR);
        if (al <= 0 || al > SHMAX) continue;
        float pr = sqrtf(fmaxf(0, dot(d, d) - al * al));
        float w = al * tl + 0.006f;
        if (pr > R + w) continue;
        vis *= smooth(R - w, R + w, pr);
        if (vis < 0.01f) return 0;
    }
    return vis;
}

static float marble_ao(v3 p, v3 n, int self) {
    if (!NM) return 1;
    int x0 = (int)((p.x - AG0[0]) / AGC), y0 = (int)((p.y - AG0[1]) / AGC), z0 = (int)((p.z - AG0[2]) / AGC);
    float occ = 0;
    for (int z = z0 - 1; z <= z0 + 1; z++) { if (z < 0 || z >= AGD[2]) continue;
    for (int y = y0 - 1; y <= y0 + 1; y++) { if (y < 0 || y >= AGD[1]) continue;
    for (int x = x0 - 1; x <= x0 + 1; x++) { if (x < 0 || x >= AGD[0]) continue;
        long c = ((long)z * AGD[1] + y) * AGD[0] + x;
        for (int q = AGS[c]; q < AGS[c + 1]; q++) {
            int m = AGL[q]; if (m == self) continue;
            v3 d = sub(MP[m], p); float l2 = dot(d, d);
            if (l2 > 16 * R * R || l2 < 1e-8f) continue;
            float l = sqrtf(l2), cs = dot(n, d) / l;
            if (cs <= 0) continue;
            occ += cs * R * R / l2;
        }
    }}}
    return 1 - clampf(occ * 0.95f, 0, 0.92f);
}

// ---------------------------------------------------------------- shading
static float DOORGLOW[MAXD];
static v3 CAMP;

static float noise1(float x) { int i = (int)floorf(x); float f = x - i; f = f * f * (3 - 2 * f); return hash1(i * 1013) * (1 - f) + hash1((i + 1) * 1013) * f; }

static v3 wood_tex(Box *b, v3 p, int face) {
    v3 q = sub(p, b->c);
    int ga = b->grain;                       // grain runs along a[ga]
    int ax = face / 2, i = (ax + 1) % 3, j = (ax + 2) % 3;
    int across = ga == i ? j : ga == j ? i : i;
    float al = dot(q, b->a[ga]), ac = dot(q, b->a[across]);
    float pw = 0.14f, pk = floorf(ac / pw), fr = ac / pw - pk;
    float tint = 0.86f + 0.22f * hash1((uint32_t)(pk + 1000) * 7919u + (uint32_t)(b - BX) * 131u);
    float g = 0.5f + 0.5f * sinf(ac * 210.f + 4.f * noise1(al * 2.3f + pk * 7.f) + 2.f * noise1(al * 9.f + pk));
    float streak = 0.88f + 0.16f * g;
    float seam = (ax == 2 && ga == 0) ? smooth(0.0f, 0.045f, fminf(fr, 1 - fr)) * 0.45f + 0.55f : 1.f;
    return mul(WOOD, tint * streak * seam);
}

static float cloud_sdf(Cloud *c, float u, float z) {
    float x = (u - c->u) / c->s, y = (z - c->z) / c->s;
    static const float P[5][3] = {{-0.52f, 0.02f, 0.34f}, {-0.16f, 0.24f, 0.44f}, {0.27f, 0.17f, 0.40f}, {0.58f, 0.0f, 0.29f}, {0.0f, -0.02f, 0.30f}};
    float d = 1e9;
    for (int i = 0; i < 5; i++) { float dx = x - P[i][0], dy = y - P[i][1]; d = fminf(d, sqrtf(dx * dx + dy * dy) - P[i][2]); }
    float ex = clampf(x, -0.62f, 0.62f), dx = x - ex, dy = y + 0.06f; d = fminf(d, sqrtf(dx * dx + dy * dy) - 0.2f);
    d = fmaxf(d, -0.24f - y);
    return d * c->s;
}

static float depth_fade0(float z) {
    if (z >= LPZ[0]) return LPL[0];
    for (int i = 0; i + 1 < NLP; i++) if (z >= LPZ[i + 1]) { float u = (LPZ[i] - z) / (LPZ[i] - LPZ[i + 1]); u = u * u * (3 - 2 * u); return LPL[i] + (LPL[i + 1] - LPL[i]) * u; }
    return LPL[NLP - 1];
}
static float depth_fade(float z) { return depth_fade0(z) * (z < -30.f ? LIGHTB : 1.f); }
static float marble_light(float z) { return fmaxf(depth_fade(z), MMIN * smooth(MMIN0, MMIN1, z)); }
static float top_boost(float z) { return 1.f + 1.2f * expf((z - ZTOP) / 2.2f); }

static v3 sky_color(v3 d) { (void)d; return V(SKY, SKY * 0.99f, SKY * 0.97f); }

static v3 shade_hit(v3 o, v3 d, Hit *h, int primary, int depth);

static v3 env_reflect(v3 p, v3 r, int self) {
    Hit h = {1e30f, 0, 0, 0};
    hit_walls(p, r, &h);
    hit_static(p, r, &h);
    (void)self;
    if (h.kind == 0) return V(0, 0, 0);
    return shade_hit(p, r, &h, 0, 1);
}

static v3 shade_static_surface(v3 p, v3 n, v3 d, v3 alb, float kv, float ao, int primary, float spec, float shin, int self, int depth) {
    float msh = 1, mao = 1;
    if (primary) { msh = marble_shadow(add(p, mul(n, 0.004f)), self); mao = marble_ao(p, n, self); }
    float ndl = fmaxf(0, dot(n, LDIR));
    float amb = AMB * ao * mao * (0.78f + 0.22f * n.z);
    v3 c = mul(alb, KEY * ndl * kv * msh);
    c = add(c, vmul(alb, mul(AMBT, amb)));
    if (spec > 0) {
        v3 hv = norm(sub(LDIR, d));
        float s = powf(fmaxf(0, dot(n, hv)), shin) * spec * KEY * kv * msh * (shin + 8) / (8 * PI);
        c = add(c, V(s, s, s));
        if (depth == 0) {
            v3 r = sub(d, mul(n, 2 * dot(d, n)));
            float fr = 0.04f + 0.96f * powf(1 - fmaxf(0, -dot(d, n)), 5);
            c = add(c, mul(env_reflect(add(p, mul(n, 0.003f)), r, -1), fr * 0.5f * spec));
        }
    }
    float f = depth_fade(p.z) * top_boost(p.z);
    return mul(c, f);
}

static v3 shade_hit(v3 o, v3 d, Hit *h, int primary, int depth) {
    if (h->kind == 1) return sky_color(d);
    if (h->kind == 0) return V(0, 0, 0);
    v3 p = add(o, mul(d, h->t));
    if (h->kind == 2) {
        int w = h->idx; v3 n = wall_normal(w);
        float u = w < 2 ? p.y : p.x, z = p.z;
        float lm[2] = {1, 1};
        if (z > ZLO && z < ZTOP) lm_sample(WLOFF[w], WLW, WLH, (u + S) / (2 * S), (z - ZLO) / (ZTOP - ZLO), lm);
        v3 alb = WALLC;
        for (int i = 0; i < ncl; i++) {
            Cloud *c = &CL[i]; if (c->wall != w || fabsf(u - c->u) > c->s * 1.2f || fabsf(z - c->z) > c->s * 0.9f) continue;
            float sd = cloud_sdf(c, u, z);
            float sh = cloud_sdf(c, u + 0.012f, z + 0.03f);
            float pw = 0.0016f * fmaxf(1.f, h->t);
            float inside = 1 - smooth(-pw, pw, sd);
            float shadow = (1 - smooth(-0.03f, 0.02f, sh)) * 0.22f * (1 - inside);
            alb = mul(alb, 1 - shadow);
            float shade = 0.9f + 0.1f * clampf((z - c->z) / c->s + 0.3f, 0, 1);
            alb = add(mul(alb, 1 - inside), mul(CLOUDC, inside * shade));
        }
        return shade_static_surface(p, n, d, alb, lm[0], lm[1], primary, 0, 1, -1, depth);
    }
    if (h->kind == 3) {
        Box *b = &BX[h->idx]; int f = h->face, ax = f / 2; float sg = (f & 1) ? -1.f : 1.f;
        v3 n = mul(b->a[ax], sg);
        int i = (ax + 1) % 3, j = (ax + 2) % 3; v3 q = sub(p, b->c);
        float uu = clampf((dot(q, b->a[i]) / b->h[i] + 1) * 0.5f, 0, 1), vv = clampf((dot(q, b->a[j]) / b->h[j] + 1) * 0.5f, 0, 1);
        float lm[2]; lm_sample(b->lm[f], b->lw[f], b->lh[f], uu, vv, lm);
        v3 alb; float spec = 0, shin = 1; v3 emit = V(0, 0, 0);
        switch (b->mat) {
            case 0: alb = WALLC; break;
            case 1: alb = wood_tex(b, p, f); spec = 0.18f; shin = 40; break;
            case 2: alb = PLASTER; break;
            case 4: alb = WHITE; break;
            case 5: {
                alb = WHITE;
                float g = 0;
                for (int k = 0; k < ndr; k++) {
                    Door *dr = &DR[k]; v3 wn = wall_normal(dr->wall);
                    v3 wc = wall_pt(dr->wall, (dr->u0 + dr->u1) * 0.5f, dr->zb + dr->h * 0.5f);
                    v3 dd = sub(p, wc);
                    if (fabsf(dot(dd, wn)) < 1.2f && len(sub(dd, mul(wn, dot(dd, wn)))) < 1.4f) {
                        float deep = clampf(-dot(dd, wn) / dr->depth, 0, 1);
                        g = fmaxf(g, DOORGLOW[k] * (0.35f + 0.65f * deep));
                    }
                }
                emit = V(g, g * 0.98f, g * 0.94f);
            } break;
            default: alb = WHITE;
        }
        v3 c = shade_static_surface(p, n, d, alb, lm[0], lm[1], primary, spec, shin, -1, depth);
        return add(c, mul(emit, depth_fade(p.z)));
    }
    if (h->kind == 4) {
        Cap *c = &CP[h->idx]; v3 ba = sub(c->b, c->a);
        float s = clampf(dot(sub(p, c->a), ba) / dot(ba, ba), 0, 1);
        v3 n = norm(sub(p, add(c->a, mul(ba, s))));
        v3 alb = c->mat == 6 ? CABLE : METAL;
        return shade_static_surface(p, n, d, alb, 0.85f, 0.85f, primary, c->mat == 6 ? 0.6f : 0.9f, c->mat == 6 ? 60 : 90, -1, 1);
    }
    // marble
    int m = h->idx; v3 c = MP[m]; v3 n = norm(sub(p, c));
    v3 alb = MC[m];
    float msh = marble_shadow(add(p, mul(n, 0.003f)), m);
    float mao = marble_ao(p, n, m);
    float kv = MKV[m] * msh;
    float ndl = fmaxf(0, dot(n, LDIR));
    float w[6] = {fmaxf(0, n.x), fmaxf(0, -n.x), fmaxf(0, n.y), fmaxf(0, -n.y), fmaxf(0, n.z), fmaxf(0, -n.z)}, ws = 0, aa = 0;
    for (int k = 0; k < 6; k++) { w[k] *= w[k]; ws += w[k]; aa += w[k] * MAMB[m][k]; }
    aa /= ws;
    float amb = AMB * aa * mao * (0.8f + 0.2f * n.z);
    float lf = marble_light(c.z) * top_boost(c.z);
    v3 col = add(mul(alb, KEY * ndl * kv), vmul(alb, mul(AMBT, amb)));
    col = add(col, mul(alb, MDOOR[m]));
    col = mul(col, lf);
    v3 hv = norm(sub(LDIR, d));
    float sp = powf(fmaxf(0, dot(n, hv)), 260.f) * 5.5f * KEY * kv + powf(fmaxf(0, dot(n, hv)), 26.f) * 0.12f * KEY * kv;
    col = add(col, V(sp * lf, sp * lf, sp * lf));
    if (depth == 0) {
        v3 r = sub(d, mul(n, 2 * dot(d, n)));
        float fr = 0.05f + 0.95f * powf(1 - fmaxf(0, -dot(d, n)), 5);
        v3 env = env_reflect(add(p, mul(n, 0.002f)), r, m);
        float occ = 0.35f + 0.65f * mao;
        col = add(mul(col, 1 - fr * 0.6f), mul(env, fr * occ));
    }
    return col;
}

// ---------------------------------------------------------------- camera / frames
typedef struct { float t; v3 p, f, u; float fov, fade, lightb; float glow[MAXD]; } Cam;
static int NF, NMAX; static float *POS; static v3 *COL; static float FPS = 30;

static void set_marbles(float t, v3 campos) {
    float ff = t * FPS; int f0 = (int)floorf(ff); float a = ff - f0;
    if (f0 < 0) { f0 = 0; a = 0; } if (f0 >= NF - 1) { f0 = NF - 2; a = 1; }
    NM = 0;
    for (int i = 0; i < NMAX; i++) {
        float *p0 = &POS[((long)f0 * NMAX + i) * 3], *p1 = &POS[((long)(f0 + 1) * NMAX + i) * 3];
        int ok0 = !bad(p0[0]), ok1 = !bad(p1[0]);
        if (!ok0 && !ok1) continue;
        v3 p;
        if (ok0 && ok1) p = V(p0[0] + (p1[0] - p0[0]) * a, p0[1] + (p1[1] - p0[1]) * a, p0[2] + (p1[2] - p0[2]) * a);
        else if (ok0) { if (a > 0.5f) continue; p = V(p0[0], p0[1], p0[2]); }
        else { if (a < 0.5f) continue; p = V(p1[0], p1[1], p1[2]); }
        if (len(sub(p, campos)) < 0.34f || fabsf(p.x) > 6 || fabsf(p.y) > 6 || fabsf(p.z) > 400) continue;
        MP[NM] = p; MC[NM] = COL[i]; NM++;
    }
    for (int i = 0; i < NM; i++) MI[i] = i;
    mnn = 0; if (NM) mbuild(0, NM);
    build_grids();
    // per-marble light from the static set
    v3 lt, lb; basis(LDIR, &lt, &lb);
    #pragma omp parallel for schedule(dynamic, 16)
    for (int i = 0; i < NM; i++) {
        v3 c = MP[i];
        int vis = 0;
        for (int k = 0; k < 12; k++) {
            float r1 = ((k % 3) + 0.5f) / 3.f, r2 = ((k / 3) + 0.5f) / 4.f;
            float ca = 1 - r1 * (1 - cosf(LANG * 0.5f)), sa = sqrtf(fmaxf(0, 1 - ca * ca)), ph = 2 * PI * r2;
            v3 d = norm(add(mul(LDIR, ca), add(mul(lt, sa * cosf(ph)), mul(lb, sa * sinf(ph)))));
            if (!occluded(add(c, mul(d, R * 0.7f)), d, 40.f, 0)) vis++;
        }
        MKV[i] = vis / 12.f;
        static const v3 dirs[6] = {{1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}};
        for (int k = 0; k < 6; k++) {
            v3 n = dirs[k], t, b; basis(n, &t, &b); float occ = 0;
            for (int s = 0; s < 6; s++) {
                float ph = 2 * PI * (s + 0.5f) / 6, st = 0.55f;
                v3 d = norm(add(mul(n, 0.83f), add(mul(t, st * cosf(ph)), mul(b, st * sinf(ph)))));
                occ += occl_frac(add(c, mul(d, R * 0.9f)), d, 0.9f, 1);
            }
            MAMB[i][k] = 1 - occ / 6;
        }
        float dl = 0;
        for (int k = 0; k < ndr; k++) {
            if (DOORGLOW[k] <= 0) continue;
            Door *dr = &DR[k]; v3 wc = wall_pt(dr->wall, (dr->u0 + dr->u1) * 0.5f, dr->zb + 0.6f);
            float dd = len(sub(c, wc)); if (dd < 1.6f) dl += DOORGLOW[k] * 0.55f * (1 - dd / 1.6f) * (1 - dd / 1.6f);
        }
        MDOOR[i] = dl;
    }
}

static v3 trace(v3 o, v3 d, int *id) {
    Hit h = {1e30f, 0, -1, 0};
    hit_walls(o, d, &h);
    hit_static(o, d, &h);
    hit_marbles(o, d, &h, -1);
    *id = h.kind * 100000 + (h.kind == 3 ? h.idx * 8 + h.face : h.idx);
    return shade_hit(o, d, &h, 1, 0);
}

static float aces(float x) { return clampf((x * (2.51f * x + 0.03f)) / (x * (2.43f * x + 0.59f) + 0.14f), 0, 1); }
static float lin2srgb(float x) { return x <= 0.0031308f ? 12.92f * x : 1.055f * powf(x, 1 / 2.4f) - 0.055f; }

static void render_cam(Cam *cm, int W, int H, float *acc, int extra) {
    CAMP = cm->p; LIGHTB = cm->lightb;
    for (int k = 0; k < ndr; k++) DOORGLOW[k] = cm->glow[k];
    set_marbles(cm->t, cm->p);
    v3 f = norm(cm->f), u = norm(cm->u), r = norm(cross(f, u)); u = cross(r, f);
    float th = tanf(cm->fov * PI / 360.f), tw = th * W / H;
    float *img = malloc(sizeof(float) * 3 * W * H); int *ids = malloc(sizeof(int) * W * H);
    #pragma omp parallel for schedule(dynamic, 2)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float sx = ((x + 0.5f) / W * 2 - 1) * tw, sy = (1 - (y + 0.5f) / H * 2) * th;
        v3 d = norm(add(f, add(mul(r, sx), mul(u, sy))));
        int id; v3 c = trace(cm->p, d, &id);
        img[3 * (y * W + x)] = c.x; img[3 * (y * W + x) + 1] = c.y; img[3 * (y * W + x) + 2] = c.z; ids[y * W + x] = id;
    }
    // adaptive antialiasing on edges
    #pragma omp parallel for schedule(dynamic, 2)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        int id = ids[y * W + x], edge = 0;
        float *c0 = &img[3 * (y * W + x)];
        for (int dy = -1; dy <= 1 && !edge; dy++) for (int dx = -1; dx <= 1; dx++) {
            int xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= W || yy >= H) continue;
            if (ids[yy * W + xx] != id) { edge = 1; break; }
            float *c1 = &img[3 * (yy * W + xx)];
            if (fabsf(c1[0] - c0[0]) + fabsf(c1[1] - c0[1]) + fabsf(c1[2] - c0[2]) > 0.25f) { edge = 1; break; }
        }
        float o0 = c0[0], o1 = c0[1], o2 = c0[2];
        if (edge && extra > 0) {
            float s0 = o0, s1 = o1, s2 = o2;
            for (int k = 0; k < extra; k++) {
                float jx = ((k % 2) + 0.25f + 0.5f * hash1(k * 7 + x * 13 + y * 17)) * 0.5f, jy = ((k / 2 % 2) + 0.25f + 0.5f * hash1(k * 11 + x * 3 + y * 29)) * 0.5f;
                float sx = ((x + jx) / W * 2 - 1) * tw, sy = (1 - (y + jy) / H * 2) * th;
                v3 d = norm(add(f, add(mul(r, sx), mul(u, sy))));
                int id2; v3 c = trace(cm->p, d, &id2);
                s0 += c.x; s1 += c.y; s2 += c.z;
            }
            o0 = s0 / (extra + 1); o1 = s1 / (extra + 1); o2 = s2 / (extra + 1);
        }
        acc[3 * (y * W + x)] += o0; acc[3 * (y * W + x) + 1] += o1; acc[3 * (y * W + x) + 2] += o2;
    }
    free(img); free(ids);
}

static void finish(float *acc, int W, int H, float fade, unsigned char *out) {
    // bloom at quarter size
    int w4 = W / 4, h4 = H / 4;
    float *bl = calloc(3 * w4 * h4, sizeof(float)), *tmp = calloc(3 * w4 * h4, sizeof(float));
    for (int y = 0; y < h4; y++) for (int x = 0; x < w4; x++) for (int c = 0; c < 3; c++) {
        float s = 0; for (int yy = 0; yy < 4; yy++) for (int xx = 0; xx < 4; xx++) s += acc[3 * ((y * 4 + yy) * W + x * 4 + xx) + c];
        s = s / 16 * EXPO; bl[3 * (y * w4 + x) + c] = fmaxf(0, s - 1.1f);
    }
    for (int it = 0; it < 3; it++) {
        int rad = 6;
        for (int y = 0; y < h4; y++) for (int x = 0; x < w4; x++) for (int c = 0; c < 3; c++) {
            float s = 0; int n = 0; for (int k = -rad; k <= rad; k++) { int xx = x + k; if (xx < 0 || xx >= w4) continue; s += bl[3 * (y * w4 + xx) + c]; n++; }
            tmp[3 * (y * w4 + x) + c] = s / n;
        }
        for (int y = 0; y < h4; y++) for (int x = 0; x < w4; x++) for (int c = 0; c < 3; c++) {
            float s = 0; int n = 0; for (int k = -rad; k <= rad; k++) { int yy = y + k; if (yy < 0 || yy >= h4) continue; s += tmp[3 * (yy * w4 + x) + c]; n++; }
            bl[3 * (y * w4 + x) + c] = s / n;
        }
    }
    #pragma omp parallel for
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float fx = (x + 0.5f) / 4 - 0.5f, fy = (y + 0.5f) / 4 - 0.5f;
        int x0 = (int)clampf(floorf(fx), 0, w4 - 1), y0 = (int)clampf(floorf(fy), 0, h4 - 1), x1 = x0 + 1 < w4 ? x0 + 1 : x0, y1 = y0 + 1 < h4 ? y0 + 1 : y0;
        float ax = clampf(fx - x0, 0, 1), ay = clampf(fy - y0, 0, 1);
        float vx = (x + 0.5f) / W - 0.5f, vy = (y + 0.5f) / H - 0.5f;
        float vig = 1 - 0.35f * powf(vx * vx * 1.6f + vy * vy, 1.2f) * 2.2f;
        for (int c = 0; c < 3; c++) {
            float b = (bl[3 * (y0 * w4 + x0) + c] * (1 - ax) + bl[3 * (y0 * w4 + x1) + c] * ax) * (1 - ay) + (bl[3 * (y1 * w4 + x0) + c] * (1 - ax) + bl[3 * (y1 * w4 + x1) + c] * ax) * ay;
            float v = acc[3 * (y * W + x) + c] * EXPO + b * 0.35f;
            v = aces(v * vig) * fade;
            float s = lin2srgb(v) * 255.f + hash1(x * 7 + y * 131 + c * 911) - 0.5f;
            out[3 * (y * W + x) + c] = (unsigned char)clampf(s, 0, 255);
        }
    }
    free(bl); free(tmp);
}

static void *readall(const char *path, long *n) {
    FILE *f = fopen(path, "rb"); if (!f) { perror(path); exit(1); }
    fseek(f, 0, SEEK_END); *n = ftell(f); fseek(f, 0, SEEK_SET);
    void *b = malloc(*n); if (fread(b, 1, *n, f) != (size_t)*n) exit(3); fclose(f); return b;
}

int main(int argc, char **argv) {
    if (argc < 5) { fprintf(stderr, "usage: render bake|video ...\n"); return 1; }
    load_scene(argv[2]); load_look(argv[3]); build_bvh(); layout_lm();
    if (!strcmp(argv[1], "bake")) {
        bake();
        FILE *f = fopen(argv[4], "wb"); fwrite(&nlm, sizeof(long), 1, f); fwrite(LM, sizeof(float), 2 * nlm, f); fclose(f);
        fprintf(stderr, "lightmap texels: %ld\n", nlm);
        return 0;
    }
    { long n; void *b = readall(argv[4], &n); long m = *(long *)b; if (m != nlm) { fprintf(stderr, "bake mismatch\n"); return 4; } LM = (float *)((char *)b + sizeof(long)); }
    long n; int32_t *ph = readall(argv[5], &n); NF = ph[0]; NMAX = ph[1]; POS = (float *)(ph + 2);
    COL = readall(argv[6], &n);
    long cn; float *cam = readall(argv[7], &cn);
    int W = atoi(argv[8]), H = atoi(argv[9]), f0 = atoi(argv[10]), f1 = atoi(argv[11]);
    int extra = argc > 12 ? atoi(argv[12]) : 4;
    MP = malloc(sizeof(v3) * NMAX); MC = malloc(sizeof(v3) * NMAX); MKV = malloc(sizeof(float) * NMAX);
    MAMB = malloc(sizeof(float) * 6 * NMAX); MDOOR = malloc(sizeof(float) * NMAX); MI = malloc(sizeof(int) * NMAX);
    MN = malloc(sizeof(MNode) * 2 * NMAX + 8);
    // cam file: int32 nframes, int32 rec floats, then per frame: float K, then K records
    int ncamf = (int)cam[0], rec = (int)cam[1];
    long *foff = malloc(sizeof(long) * ncamf); long o = 2;
    for (int i = 0; i < ncamf; i++) { foff[i] = o; o += 1 + (long)cam[o] * rec; }
    float *acc = malloc(sizeof(float) * 3 * W * H); unsigned char *out = malloc(3 * W * H);
    for (int fr = f0; fr < f1 && fr < ncamf; fr++) {
        long q = foff[fr]; int K = (int)cam[q]; q++;
        memset(acc, 0, sizeof(float) * 3 * W * H);
        float fade = 1;
        for (int k = 0; k < K; k++) {
            float *c = &cam[q + (long)k * rec];
            Cam cm; cm.t = c[0]; cm.p = V(c[1], c[2], c[3]); cm.f = V(c[4], c[5], c[6]); cm.u = V(c[7], c[8], c[9]); cm.fov = c[10]; cm.fade = c[11];
            for (int d = 0; d < MAXD; d++) cm.glow[d] = c[12 + d];
            cm.lightb = c[20];
            render_cam(&cm, W, H, acc, K > 1 ? (extra + 1) / 2 : extra);
            fade = cm.fade;
        }
        for (long i = 0; i < 3L * W * H; i++) acc[i] /= K;
        finish(acc, W, H, fade, out);
        fwrite(out, 1, 3 * W * H, stdout); fflush(stdout);
        fprintf(stderr, "frame %d done (%d marbles)\n", fr, NM);
    }
    return 0;
}
