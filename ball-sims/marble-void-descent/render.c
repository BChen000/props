// Moving-camera ray tracer for the marble void levels.
//   render bake  scene.txt look.txt bake.bin
//   render video scene.txt look.txt bake.bin pos.bin colors.bin rot.bin cam.bin W H f0 f1 extra > raw rgb24 frames
// The static set's light is baked once into lightmaps. Marbles get analytic soft shadows and occlusion from each other,
// glowing marbles light what is around them, and moving set pieces are re-lit every frame, so frames are noise-free.
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
#include <immintrin.h>
#include "mover.h"

#define MAXB 1024
#define MAXC 2048
#define MAXD 32
#define MAXCL 160
#define PI 3.14159265f

typedef struct { float x, y, z; } v3;
static inline v3 V(float x, float y, float z) { v3 r = {x, y, z}; return r; }
static inline v3 add(v3 a, v3 b) { return V(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline v3 sub(v3 a, v3 b) { return V(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline v3 mul(v3 a, float s) { return V(a.x * s, a.y * s, a.z * s); }
static inline v3 vmul(v3 a, v3 b) { return V(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline v3 mix(v3 a, v3 b, float t) { return V(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t); }
static inline float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline v3 cross(v3 a, v3 b) { return V(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline float len(v3 a) { return sqrtf(dot(a, a)); }
static inline v3 norm(v3 a) { float l = len(a); return l > 1e-20f ? mul(a, 1.f / l) : a; }
static inline float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float smooth(float a, float b, float x) { float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
static inline int bad(float x) { uint32_t u; memcpy(&u, &x, 4); return (u & 0x7f800000u) == 0x7f800000u; }
static inline float vc(v3 a, int k) { return k == 0 ? a.x : k == 1 ? a.y : a.z; }
static inline float pow5(float x) { float y = x * x; return y * y * x; }

typedef struct { v3 c, a[3]; float h[3]; int mat, grain, mv; v3 col; int lm[6], lw[6], lh[6]; v3 c0, a0[3]; } Box;
typedef struct { v3 a, b; float r; int mat, mv; v3 col; v3 a0, b0; } Cap;
typedef struct { int wall; float u0, u1, zb, h, depth; } Door;
typedef struct { int type, wall; float u, z, s; v3 col; float e; } Decal;

static Box BX[MAXB]; static int nbx;
static Cap CP[MAXC]; static int ncp;
static Door DR[MAXD]; static int ndr;
static Decal CL[MAXCL]; static int ncl;
static Mover MV[64]; static int nmv;
static float SX, SY, ZTOP, R, ZB0, ZB1;

static v3 LDIR, WALLC, WALL2, AMBT, VOIDC, SKYC;
static float KEY, AMB, EXPO, LANG, MMIN, MMIN0, MMIN1, TEX = 0.03f, TOPB, WZ0, WZ1, GLOWK = 1, BLOOM = 0.35f, WSPEC = 0;
static int WPAT;
static float LPZ[32], LPL[32]; static int NLP;
static float LIGHTB = 1;
static int RUNTIME = 0;

static float *LM; static long nlm;
static int WLW[4], WLH; static long WLOFF[4];

// ---------------------------------------------------------------- BVH (shared by the set and the marbles)
typedef struct { v3 lo, hi; int left, start, count, pad; } Node;   // children are left and left+1
static Node *NODES; static int nnodes; static int *PRIMS; static int nprims;
typedef struct { v3 lo, hi, c; } PB;
static PB *pbox;
static int mprim[MAXB + MAXC], nmprim; static v3 mglo[64], mghi[64], mplo[MAXB + MAXC], mphi[MAXB + MAXC];

static inline v3 vmin(v3 a, v3 b) { return V(fminf(a.x, b.x), fminf(a.y, b.y), fminf(a.z, b.z)); }
static inline v3 vmax(v3 a, v3 b) { return V(fmaxf(a.x, b.x), fmaxf(a.y, b.y), fmaxf(a.z, b.z)); }
static inline float area(v3 lo, v3 hi) { v3 e = sub(hi, lo); return e.x * e.y + e.y * e.z + e.z * e.x; }

static void prim_bounds(int p, v3 *lo, v3 *hi) {
    if (p < nbx) {
        Box *b = &BX[p]; v3 e = V(0, 0, 0);
        for (int k = 0; k < 3; k++) { e.x += fabsf(b->a[k].x) * b->h[k]; e.y += fabsf(b->a[k].y) * b->h[k]; e.z += fabsf(b->a[k].z) * b->h[k]; }
        *lo = sub(b->c, e); *hi = add(b->c, e);
    } else { Cap *c = &CP[p - nbx]; v3 r = V(c->r, c->r, c->r); *lo = sub(vmin(c->a, c->b), r); *hi = add(vmax(c->a, c->b), r); }
}

static int SORTAX;
static int cmp_prim(const void *a, const void *b) { float x = vc(pbox[*(const int *)a].c, SORTAX), y = vc(pbox[*(const int *)b].c, SORTAX); return x < y ? -1 : x > y; }

static void build_node(int ni, int start, int count) {
    v3 lo = V(1e9, 1e9, 1e9), hi = V(-1e9, -1e9, -1e9);
    for (int i = start; i < start + count; i++) { lo = vmin(lo, pbox[PRIMS[i]].lo); hi = vmax(hi, pbox[PRIMS[i]].hi); }
    Node *n = &NODES[ni]; n->lo = lo; n->hi = hi; n->start = start; n->count = count; n->left = -1;
    if (count <= 1) return;
    float best = area(lo, hi) * count; int bax = -1, bk = 0; float *ra = malloc(sizeof(float) * count);
    for (int ax = 0; ax < 3; ax++) {
        SORTAX = ax; qsort(PRIMS + start, count, sizeof(int), cmp_prim);
        v3 l = V(1e9, 1e9, 1e9), h = V(-1e9, -1e9, -1e9);
        for (int i = count - 1; i > 0; i--) { l = vmin(l, pbox[PRIMS[start + i]].lo); h = vmax(h, pbox[PRIMS[start + i]].hi); ra[i] = area(l, h); }
        l = V(1e9, 1e9, 1e9); h = V(-1e9, -1e9, -1e9);
        for (int i = 1; i < count; i++) { l = vmin(l, pbox[PRIMS[start + i - 1]].lo); h = vmax(h, pbox[PRIMS[start + i - 1]].hi);
            float c = 0.6f * area(lo, hi) + area(l, h) * i + ra[i] * (count - i); if (c < best) { best = c; bax = ax; bk = i; } }
    }
    free(ra);
    if (bax < 0) { if (count <= 3) return; bax = 0; bk = count / 2; }
    SORTAX = bax; qsort(PRIMS + start, count, sizeof(int), cmp_prim);
    int l = nnodes; nnodes += 2; NODES[ni].left = l; NODES[ni].count = 0;
    build_node(l, start, bk); build_node(l + 1, start + bk, count - bk);
}

static inline float ray_aabb(v3 o, v3 inv, v3 lo, v3 hi, float tmax) {   // entry distance, or 1e30 for a miss
    float t1 = (lo.x - o.x) * inv.x, t2 = (hi.x - o.x) * inv.x;
    float tn = fminf(t1, t2), tf = fmaxf(t1, t2);
    t1 = (lo.y - o.y) * inv.y; t2 = (hi.y - o.y) * inv.y; tn = fmaxf(tn, fminf(t1, t2)); tf = fminf(tf, fmaxf(t1, t2));
    t1 = (lo.z - o.z) * inv.z; t2 = (hi.z - o.z) * inv.z; tn = fmaxf(tn, fminf(t1, t2)); tf = fminf(tf, fmaxf(t1, t2));
    tn = fmaxf(tn, 0);
    return tf >= tn && tn < tmax ? tn : 1e30f;
}

// 8-wide nodes, collapsed from the binary tree: one AVX2 test per node
typedef struct { float lo[3][8], hi[3][8]; int child[8]; int n; int pad[7]; } __attribute__((aligned(32))) WNode;   // child >= 0: node, < 0: leaf ~start*16+count
static WNode *WN; static int nwn;
static int collapse(const Node *T, int root, WNode *out, int *cnt) {
    int me = (*cnt)++, list[8], n = 1; list[0] = root;
    while (n < 8) {   // open the biggest inner node
        int b = -1; float ba = -1; for (int i = 0; i < n; i++) if (T[list[i]].left >= 0) { float a = area(T[list[i]].lo, T[list[i]].hi); if (a > ba) { ba = a; b = i; } }
        if (b < 0) break;
        int l = T[list[b]].left; list[b] = l; list[n++] = l + 1;
    }
    WNode w; memset(&w, 0, sizeof w); w.n = n; int ch[8];
    for (int i = 0; i < 8; i++) {
        v3 lo = i < n ? T[list[i]].lo : V(1e30f, 1e30f, 1e30f), hi = i < n ? T[list[i]].hi : V(1e30f, 1e30f, 1e30f);
        w.lo[0][i] = lo.x; w.lo[1][i] = lo.y; w.lo[2][i] = lo.z; w.hi[0][i] = hi.x; w.hi[1][i] = hi.y; w.hi[2][i] = hi.z;
    }
    for (int i = 0; i < n; i++) { const Node *q = &T[list[i]]; ch[i] = q->left < 0 ? -1 - (q->start * 16 + q->count) : collapse(T, list[i], out, cnt); }
    for (int i = 0; i < n; i++) w.child[i] = ch[i];
    out[me] = w; return me;
}
typedef struct { __m256 o[3], iv[3]; int neg[3]; } WRay;
static inline WRay wray(v3 o, v3 inv) {
    WRay r; r.o[0] = _mm256_set1_ps(o.x); r.o[1] = _mm256_set1_ps(o.y); r.o[2] = _mm256_set1_ps(o.z);
    r.iv[0] = _mm256_set1_ps(inv.x); r.iv[1] = _mm256_set1_ps(inv.y); r.iv[2] = _mm256_set1_ps(inv.z); r.neg[0] = inv.x < 0; r.neg[1] = inv.y < 0; r.neg[2] = inv.z < 0; return r;
}
static inline int wtest(const WNode *w, const WRay *r, float tmax, float *tn) {
    __m256 a = _mm256_setzero_ps(), b = _mm256_set1_ps(tmax);
    for (int k = 0; k < 3; k++) {
        const float *pn = r->neg[k] ? w->hi[k] : w->lo[k], *pf = r->neg[k] ? w->lo[k] : w->hi[k];
        a = _mm256_max_ps(_mm256_mul_ps(_mm256_sub_ps(_mm256_load_ps(pn), r->o[k]), r->iv[k]), a);
        b = _mm256_min_ps(_mm256_mul_ps(_mm256_sub_ps(_mm256_load_ps(pf), r->o[k]), r->iv[k]), b);
    }
    _mm256_store_ps(tn, a);
    return _mm256_movemask_ps(_mm256_cmp_ps(a, b, _CMP_LE_OQ)) & ((1 << w->n) - 1);
}

static inline float ray_box(const Box *b, v3 o, v3 d, int *face) {
    v3 oc = sub(o, b->c);
    float tn = -1e30f, tf = 1e30f; int fa = 0, fs = 0;
    for (int k = 0; k < 3; k++) {
        float ol = dot(oc, b->a[k]), dl = dot(d, b->a[k]), h = b->h[k];
        if (fabsf(dl) < 1e-12f) { if (ol < -h || ol > h) return -1; continue; }
        float iv = 1.f / dl, t1 = (-h - ol) * iv, t2 = (h - ol) * iv; int s1 = -1;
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

static void hit_walls(v3 o, v3 d, Hit *h) {
    float tw = 1e30f; int bw = -1;
    for (int w = 0; w < 4; w++) {
        float t;
        if (w == 0) { if (d.x <= 0) continue; t = (SX - o.x) / d.x; }
        else if (w == 1) { if (d.x >= 0) continue; t = (-SX - o.x) / d.x; }
        else if (w == 2) { if (d.y <= 0) continue; t = (SY - o.y) / d.y; }
        else { if (d.y >= 0) continue; t = (-SY - o.y) / d.y; }
        if (t <= 1e-5f || t >= tw) continue;
        v3 p = add(o, mul(d, t));
        float u = w < 2 ? p.y : p.x, z = p.z;
        if (fabsf(u) > (w < 2 ? SY : SX) + 0.01f) continue;
        if (in_hole_w(w, u, z)) continue;
        tw = t; bw = w;
    }
    if (d.z > 0) {
        float tt = (ZTOP - o.z) / d.z;
        if (tt > 0 && tt < tw) { if (tt < h->t) { h->t = tt; h->kind = 1; } return; }
    }
    if (bw >= 0 && tw < h->t) { h->t = tw; h->kind = 2; h->idx = bw; }
}

static inline void hit_prim(int p, v3 o, v3 d, Hit *h) {
    if (p < nbx) { int f; float t = ray_box(&BX[p], o, d, &f); if (t > 0 && t < h->t) { h->t = t; h->kind = 3; h->idx = p; h->face = f; } }
    else { float t = ray_cap(&CP[p - nbx], o, d); if (t > 0 && t < h->t) { h->t = t; h->kind = 4; h->idx = p - nbx; } }
}

static WNode *MVW; static int *MVP;
static int walk(const WNode *T, const int *P, v3 o, v3 d, v3 inv, Hit *h, int any) {
    WRay wr = wray(o, inv); int stack[160], sp = 0; float st[160]; int ni = 0;
    for (;;) {
        const WNode *w = &T[ni]; float tn[8] __attribute__((aligned(32))); int m = wtest(w, &wr, h->t, tn), base = sp;
        while (m) {
            int i = __builtin_ctz(m); m &= m - 1; int c = w->child[i];
            if (c < 0) { if (tn[i] >= h->t) continue; int q = -1 - c, s0 = q >> 4, n = q & 15; for (int k = s0; k < s0 + n; k++) hit_prim(P[k], o, d, h); if (any && h->kind > 2) return 1; }
            else { int j = sp++; while (j > base && st[j - 1] < tn[i]) { st[j] = st[j - 1]; stack[j] = stack[j - 1]; j--; } st[j] = tn[i]; stack[j] = c; }
        }
        do { if (!sp) return 0; ni = stack[--sp]; } while (st[sp] >= h->t);
    }
}
static inline v3 safe_inv(v3 d) { return V(1.f / (fabsf(d.x) < 1e-9f ? 1e-9f : d.x), 1.f / (fabsf(d.y) < 1e-9f ? 1e-9f : d.y), 1.f / (fabsf(d.z) < 1e-9f ? 1e-9f : d.z)); }
static void hit_static(v3 o, v3 d, Hit *h, int any) {
    v3 inv = safe_inv(d);
    if (nprims && walk(WN, PRIMS, o, d, inv, h, any)) return;
    if (RUNTIME && nmprim) walk(MVW, MVP, o, d, inv, h, any);
}

static int occluded(v3 o, v3 d, float tmax) { Hit h = {tmax, 0, 0, 0}; hit_static(o, d, &h, 1); return h.kind != 0; }

static float occl_frac(v3 o, v3 d, float tmax) {
    Hit h = {tmax, 0, 0, 0};
    hit_walls(o, d, &h);
    if (h.kind == 1) h.kind = 0, h.t = tmax;
    hit_static(o, d, &h, 0);
    if (h.kind == 0) return 0;
    float f = h.t / tmax; return 1 - f * f;
}

// ---------------------------------------------------------------- loading
static void need(int got, int want) { if (got != want) { fprintf(stderr, "bad scene file\n"); exit(2); } }
static void load_scene(const char *path) {
    FILE *f = fopen(path, "r"); if (!f) { perror(path); exit(1); }
    char tag[32];
    while (fscanf(f, "%31s", tag) == 1) {
        if (!strcmp(tag, "S")) need(fscanf(f, "%f %f %f %f %f %f", &SX, &SY, &ZTOP, &R, &ZB0, &ZB1), 6);
        else if (!strcmp(tag, "box")) {
            Box *b = &BX[nbx++]; int coll;
            need(fscanf(f, "%d %d %d %d %f %f %f %f %f %f", &b->mat, &b->grain, &coll, &b->mv, &b->col.x, &b->col.y, &b->col.z, &b->c.x, &b->c.y, &b->c.z), 10);
            for (int k = 0; k < 3; k++) need(fscanf(f, "%f %f %f", &b->a[k].x, &b->a[k].y, &b->a[k].z), 3);
            need(fscanf(f, "%f %f %f", &b->h[0], &b->h[1], &b->h[2]), 3);
            b->c0 = b->c; memcpy(b->a0, b->a, sizeof b->a);
        } else if (!strcmp(tag, "cap")) {
            Cap *c = &CP[ncp++];
            need(fscanf(f, "%d %d %f %f %f %f %f %f %f %f %f %f", &c->mat, &c->mv, &c->col.x, &c->col.y, &c->col.z, &c->a.x, &c->a.y, &c->a.z, &c->b.x, &c->b.y, &c->b.z, &c->r), 12);
            c->a0 = c->a; c->b0 = c->b;
        } else if (!strcmp(tag, "door")) { Door *d = &DR[ndr++]; need(fscanf(f, "%d %f %f %f %f %f", &d->wall, &d->u0, &d->u1, &d->zb, &d->h, &d->depth), 6); }
        else if (!strcmp(tag, "decal")) { Decal *c = &CL[ncl++]; need(fscanf(f, "%d %d %f %f %f %f %f %f %f", &c->type, &c->wall, &c->u, &c->z, &c->s, &c->col.x, &c->col.y, &c->col.z, &c->e), 9); }
        else if (!strcmp(tag, "mover")) { Mover *m = &MV[nmv++]; need(fscanf(f, "%d %lf %lf %lf %lf %lf %lf %lf %lf %lf", &m->type, &m->piv[0], &m->piv[1], &m->piv[2], &m->ax[0], &m->ax[1], &m->ax[2], &m->p[0], &m->p[1], &m->p[2]), 10); }
        else { int ch; while ((ch = fgetc(f)) != '\n' && ch != EOF) {} }
    }
    fclose(f);
}

static void load_look(const char *path) {
    FILE *f = fopen(path, "r"); if (!f) { perror(path); exit(1); }
    char k[64]; float a, b, c; WZ0 = 0; WZ1 = -1;
    while (fscanf(f, "%63s %f %f %f", k, &a, &b, &c) == 4) {
        v3 vv = V(a, b, c);
        if (!strcmp(k, "light")) LDIR = norm(vv); else if (!strcmp(k, "wall")) WALLC = vv; else if (!strcmp(k, "wall2")) WALL2 = vv;
        else if (!strcmp(k, "wallz")) { WZ0 = a; WZ1 = b; } else if (!strcmp(k, "wallpat")) { WPAT = (int)a; WSPEC = b; } else if (!strcmp(k, "ambtint")) AMBT = vv;
        else if (!strcmp(k, "voidc")) VOIDC = vv; else if (!strcmp(k, "sky")) SKYC = vv; else if (!strcmp(k, "topb")) TOPB = a;
        else if (!strcmp(k, "key")) KEY = a; else if (!strcmp(k, "amb")) AMB = a; else if (!strcmp(k, "glowk")) GLOWK = a; else if (!strcmp(k, "bloom")) BLOOM = a;
        else if (!strcmp(k, "exposure")) EXPO = a; else if (!strcmp(k, "langle")) LANG = a * PI / 180.f;
        else if (!strcmp(k, "lp")) { LPZ[NLP] = a; LPL[NLP] = b; NLP++; } else if (!strcmp(k, "mmin")) { MMIN = a; MMIN0 = b; MMIN1 = c; }
    }
    fclose(f);
}

static void build_bvh(void) {
    int tot = nbx + ncp; PRIMS = malloc(sizeof(int) * (tot + 1)); pbox = malloc(sizeof(PB) * (tot + 1)); NODES = malloc(sizeof(Node) * (2 * tot + 4));
    nprims = nmprim = 0;
    for (int i = 0; i < tot; i++) {
        prim_bounds(i, &pbox[i].lo, &pbox[i].hi); pbox[i].c = mul(add(pbox[i].lo, pbox[i].hi), 0.5f);
        int mv = i < nbx ? BX[i].mv : CP[i - nbx].mv;
        if (mv >= 0) mprim[nmprim++] = i; else PRIMS[nprims++] = i;
    }
    if (nprims) { nnodes = 1; build_node(0, 0, nprims); WN = aligned_alloc(32, sizeof(WNode) * (nnodes + 1)); nwn = 0; collapse(NODES, 0, WN, &nwn); }
}

static void pose_moving(double t) {
    for (int m = 0; m < nmv; m++) { mglo[m] = V(1e9, 1e9, 1e9); mghi[m] = V(-1e9, -1e9, -1e9); }
    MPose q[64]; for (int m = 0; m < nmv; m++) mover_pose(&MV[m], t, &q[m]);
    for (int i = 0; i < nmprim; i++) {
        int p = mprim[i], mv = p < nbx ? BX[p].mv : CP[p - nbx].mv; Mover *m = &MV[mv];
        if (p < nbx) {
            Box *b = &BX[p]; double in[3] = {b->c0.x, b->c0.y, b->c0.z}, o[3]; mover_pt(m, &q[mv], in, o); b->c = V(o[0], o[1], o[2]);
            double s = sin(q[mv].ang), c = cos(q[mv].ang);
            for (int k = 0; k < 3; k++) { double a[3] = {b->a0[k].x, b->a0[k].y, b->a0[k].z}; rot_axis(m->ax, s, c, a, o); b->a[k] = V(o[0], o[1], o[2]); }
        } else {
            Cap *c = &CP[p - nbx]; double a[3] = {c->a0.x, c->a0.y, c->a0.z}, b[3] = {c->b0.x, c->b0.y, c->b0.z}, o[3];
            mover_pt(m, &q[mv], a, o); c->a = V(o[0], o[1], o[2]); mover_pt(m, &q[mv], b, o); c->b = V(o[0], o[1], o[2]);
        }
        prim_bounds(p, &mplo[i], &mphi[i]); pbox[p].lo = mplo[i]; pbox[p].hi = mphi[i]; pbox[p].c = mul(add(mplo[i], mphi[i]), 0.5f); mglo[mv] = vmin(mglo[mv], mplo[i]); mghi[mv] = vmax(mghi[mv], mphi[i]);
    }
    if (!nmprim) return;
    static Node *MND; if (!MVW) { MVW = aligned_alloc(32, sizeof(WNode) * (2 * nmprim + 4)); MVP = malloc(sizeof(int) * nmprim); MND = malloc(sizeof(Node) * (2 * nmprim + 4)); }
    int *keep = PRIMS; Node *kn = NODES; int kc = nnodes; PRIMS = MVP; NODES = MND; nnodes = 1;
    for (int i = 0; i < nmprim; i++) PRIMS[i] = mprim[i];
    build_node(0, 0, nmprim); int c = 0; collapse(NODES, 0, MVW, &c); PRIMS = keep; NODES = kn; nnodes = kc;
}

static void layout_lm(void) {
    long off = 0;
    for (int b = 0; b < nbx; b++) for (int f = 0; f < 6; f++) {
        int ax = f / 2, i = (ax + 1) % 3, j = (ax + 2) % 3; float tx = BX[b].mv >= 0 ? 0.14f : TEX; int cap = BX[b].mv >= 0 ? 9 : 200;
        int w = (int)ceilf(2 * BX[b].h[i] / tx - 1e-3f), hh = (int)ceilf(2 * BX[b].h[j] / tx - 1e-3f);
        w = w < 2 ? 2 : w > cap ? cap : w; hh = hh < 2 ? 2 : hh > cap ? cap : hh;
        BX[b].lm[f] = off; BX[b].lw[f] = w; BX[b].lh[f] = hh; off += (long)w * hh;
    }
    WLH = (int)ceilf((ZB1 - ZB0) / TEX - 1e-3f);
    for (int w = 0; w < 4; w++) { WLW[w] = (int)ceilf(2 * (w < 2 ? SY : SX) / TEX - 1e-3f); WLOFF[w] = off; off += (long)WLW[w] * WLH; }
    nlm = off;
}

static v3 wall_normal(int w) { return w == 0 ? V(-1, 0, 0) : w == 1 ? V(1, 0, 0) : w == 2 ? V(0, -1, 0) : V(0, 1, 0); }
static v3 wall_pt(int w, float u, float z) { return w == 0 ? V(SX, u, z) : w == 1 ? V(-SX, u, z) : w == 2 ? V(u, SY, z) : V(u, -SY, z); }
static void basis(v3 n, v3 *t, v3 *b) { v3 a = fabsf(n.z) < 0.9f ? V(0, 0, 1) : V(1, 0, 0); *t = norm(cross(a, n)); *b = cross(n, *t); }
static inline float hash1(uint32_t x) { x ^= x >> 16; x *= 0x7feb352d; x ^= x >> 15; x *= 0x846ca68b; x ^= x >> 16; return (x & 0xffffff) / 16777216.f; }

static void bake_texel(v3 p, v3 n, int seed, float *out, int NK4, int NA8) {
    v3 t, b; basis(n, &t, &b);
    v3 lt, lb; basis(LDIR, &lt, &lb);
    int NK = NK4 * NK4, vis = 0;
    if (dot(LDIR, n) > -0.1f) for (int k = 0; k < NK; k++) {
        float r1 = ((k % NK4) + hash1(seed * 31 + k)) / NK4, r2 = ((k / NK4) + hash1(seed * 17 + k + 99)) / NK4;
        float ca = 1 - r1 * (1 - cosf(LANG * 0.5f)), sa = sqrtf(fmaxf(0, 1 - ca * ca)), ph = 2 * PI * r2;
        v3 d = norm(add(mul(LDIR, ca), add(mul(lt, sa * cosf(ph)), mul(lb, sa * sinf(ph)))));
        if (dot(d, n) <= 0) continue;
        if (!occluded(add(p, mul(n, 0.002f)), d, 40.f)) vis++;
    }
    int NA = 4 * NA8; float occ = 0;
    for (int k = 0; k < NA; k++) {
        float r1 = ((k % 4) + hash1(seed * 7 + k * 3)) / 4.f, r2 = ((k / 4) + hash1(seed * 13 + k * 5 + 7)) / NA8;
        float st = sqrtf(r1), ct = sqrtf(1 - r1), ph = 2 * PI * r2;
        v3 d = add(mul(n, ct), add(mul(t, st * cosf(ph)), mul(b, st * sinf(ph))));
        occ += occl_frac(add(p, mul(n, 0.002f)), d, 0.9f);
    }
    out[0] = (float)vis / NK; out[1] = 1 - occ / NA;
}

static void bake_box(Box *bx, int nk, int na) {
    for (int f = 0; f < 6; f++) {
        int ax = f / 2, i = (ax + 1) % 3, j = (ax + 2) % 3; float sg = (f & 1) ? -1.f : 1.f;
        v3 n = mul(bx->a[ax], sg); int w = bx->lw[f], hh = bx->lh[f];
        #pragma omp parallel for schedule(dynamic, 4)
        for (int y = 0; y < hh; y++) for (int x = 0; x < w; x++) {
            float qi = ((x + 0.5f) / w * 2 - 1) * bx->h[i], qj = ((y + 0.5f) / hh * 2 - 1) * bx->h[j];
            v3 p = add(bx->c, add(mul(bx->a[ax], sg * bx->h[ax]), add(mul(bx->a[i], qi), mul(bx->a[j], qj))));
            bake_texel(p, n, (int)(bx->lm[f] + y * w + x), &LM[2 * (bx->lm[f] + (long)y * w + x)], nk, na);
        }
    }
}

static float depth_fade0(float z) {
    if (z >= LPZ[0]) return LPL[0];
    for (int i = 0; i + 1 < NLP; i++) if (z >= LPZ[i + 1]) { float u = (LPZ[i] - z) / (LPZ[i] - LPZ[i + 1]); u = u * u * (3 - 2 * u); return LPL[i] + (LPL[i + 1] - LPL[i]) * u; }
    return LPL[NLP - 1];
}

static void bake(void) {
    LM = malloc(sizeof(float) * 2 * nlm); for (long i = 0; i < 2 * nlm; i++) LM[i] = 1;
    for (int b = 0; b < nbx; b++) if (BX[b].mv < 0) bake_box(&BX[b], 6, 28);
    for (int wl = 0; wl < 4; wl++) {
        v3 n = wall_normal(wl); float U = wl < 2 ? SY : SX;
        #pragma omp parallel for schedule(dynamic, 2)
        for (int y = 0; y < WLH; y++) for (int x = 0; x < WLW[wl]; x++) {
            float u = -U + (x + 0.5f) * TEX, z = ZB0 + (y + 0.5f) * TEX;
            float *o = &LM[2 * (WLOFF[wl] + (long)y * WLW[wl] + x)];
            if (in_hole_w(wl, u, z) || (depth_fade0(z - 0.6f) <= 0 && depth_fade0(z + 0.6f) <= 0)) { o[0] = 1; o[1] = 1; continue; }
            bake_texel(add(wall_pt(wl, u, z), mul(n, 0.001f)), n, (int)(WLOFF[wl] + (long)y * WLW[wl] + x), o, 6, 28);
        }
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
static int NM; static v3 *MP, *MC; static float *MR, *ME; static int *MTY, *MID, *MLIT; static float *MKV; static float (*MAMB)[6]; static float *MDOOR;
static Node *MN; static int *MI; static int mnn;
static int BIGL[16], nbig, ANYGLOW; static float ROT[40];

static void mbuild(int ni, int start, int count) {
    v3 lo = V(1e9, 1e9, 1e9), hi = V(-1e9, -1e9, -1e9), clo = lo, chi = hi;
    for (int i = start; i < start + count; i++) { v3 p = MP[MI[i]]; float r = MR[MI[i]]; clo = vmin(clo, p); chi = vmax(chi, p); lo = vmin(lo, sub(p, V(r, r, r))); hi = vmax(hi, add(p, V(r, r, r))); }
    Node *n = &MN[ni]; n->lo = lo; n->hi = hi; n->start = start; n->count = count; n->left = -1;
    if (count <= 8) return;
    v3 e = sub(chi, clo); int ax = e.x > e.y ? (e.x > e.z ? 0 : 2) : (e.y > e.z ? 1 : 2);
    int k = count / 2, lo_i = start, hi_i = start + count - 1, target = start + k;
    while (lo_i < hi_i) {
        float piv = vc(MP[MI[(lo_i + hi_i) / 2]], ax); int i = lo_i, j = hi_i;
        while (i <= j) { while (vc(MP[MI[i]], ax) < piv) i++; while (vc(MP[MI[j]], ax) > piv) j--; if (i <= j) { int t = MI[i]; MI[i] = MI[j]; MI[j] = t; i++; j--; } }
        if (target <= j) hi_i = j; else if (target >= i) lo_i = i; else break;
    }
    int l = mnn; mnn += 2; MN[ni].left = l; MN[ni].count = 0;
    mbuild(l, start, k); mbuild(l + 1, start + k, count - k);
}

static WNode *MW; static int nmw; typedef struct { float x[8], y[8], z[8], r2[8]; int id[8]; } __attribute__((aligned(32))) Leaf8; static Leaf8 *ML;
static void hit_marbles(v3 o, v3 d, Hit *h) {
    if (!NM) return;
    v3 inv = V(1.f / (fabsf(d.x) < 1e-9f ? 1e-9f : d.x), 1.f / (fabsf(d.y) < 1e-9f ? 1e-9f : d.y), 1.f / (fabsf(d.z) < 1e-9f ? 1e-9f : d.z));
    WRay wr = wray(o, inv); int stack[160], sp = 0; float st[160]; int ni = 0;
    __m256 dx = _mm256_set1_ps(d.x), dy = _mm256_set1_ps(d.y), dz = _mm256_set1_ps(d.z);
    for (;;) {
        const WNode *w = &MW[ni]; float tn[8] __attribute__((aligned(32))); int m = wtest(w, &wr, h->t, tn), base = sp;
        while (m) {
            int i = __builtin_ctz(m); m &= m - 1; int c = w->child[i];
            if (c < 0) {
                if (tn[i] >= h->t) continue;
                const Leaf8 *L = &ML[(-1 - c) >> 4];   // leaves are stored by their start / 8 slot
                __m256 ox = _mm256_sub_ps(wr.o[0], _mm256_load_ps(L->x)), oy = _mm256_sub_ps(wr.o[1], _mm256_load_ps(L->y)), oz = _mm256_sub_ps(wr.o[2], _mm256_load_ps(L->z));
                __m256 b = _mm256_fmadd_ps(ox, dx, _mm256_fmadd_ps(oy, dy, _mm256_mul_ps(oz, dz)));
                __m256 px = _mm256_fnmadd_ps(b, dx, ox), py = _mm256_fnmadd_ps(b, dy, oy), pz = _mm256_fnmadd_ps(b, dz, oz);
                __m256 q = _mm256_sub_ps(_mm256_load_ps(L->r2), _mm256_fmadd_ps(px, px, _mm256_fmadd_ps(py, py, _mm256_mul_ps(pz, pz))));
                int mm = _mm256_movemask_ps(_mm256_cmp_ps(q, _mm256_setzero_ps(), _CMP_GE_OQ)); if (!mm) continue;
                float tt[8] __attribute__((aligned(32))); _mm256_store_ps(tt, _mm256_sub_ps(_mm256_sub_ps(_mm256_setzero_ps(), b), _mm256_sqrt_ps(_mm256_max_ps(q, _mm256_setzero_ps()))));
                while (mm) { int k = __builtin_ctz(mm); mm &= mm - 1; if (tt[k] > 1e-4f && tt[k] < h->t) { h->t = tt[k]; h->kind = 5; h->idx = L->id[k]; } }
            } else { int j = sp++; while (j > base && st[j - 1] < tn[i]) { st[j] = st[j - 1]; stack[j] = stack[j - 1]; j--; } st[j] = tn[i]; stack[j] = c; }
        }
        do { if (!sp) return; ni = stack[--sp]; } while (st[sp] >= h->t);
    }
}
static void wide_marbles(void) {
    static int cap; if (NM + 16 > cap) { cap = NM * 2 + 64; free(MW); free(ML); MW = aligned_alloc(32, sizeof(WNode) * (2 * cap + 8)); ML = aligned_alloc(32, sizeof(Leaf8) * (2 * cap + 8)); }
    int nl = 0;
    for (int i = 0; i < mnn; i++) if (MN[i].left < 0) {
        Leaf8 *L = &ML[nl]; for (int k = 0; k < 8; k++) { if (k < MN[i].count) { int m = MI[MN[i].start + k]; L->x[k] = MP[m].x; L->y[k] = MP[m].y; L->z[k] = MP[m].z; L->r2[k] = MR[m] * MR[m]; L->id[k] = m; } else { L->x[k] = L->y[k] = L->z[k] = 1e6f; L->r2[k] = 0; L->id[k] = 0; } }
        MN[i].start = nl++; MN[i].count = 8;
    }
    nmw = 0; collapse(MN, 0, MW, &nmw);
}

static float AG0[3], AGC = 0.36f; static int AGD[3]; static int *AGS, *AGL; static unsigned char *AGN; static float *AGV; static int AGVcap;   // x y z r2 er eg eb per marble, in cell order (7 rows)
static float LG0[2], LGC = 0.1f; static int LGD[2]; static int *LGS, *LGL; static v3 LE1, LE2;
static float SHMAX = 3.0f;
static float GF0[3], GFC = 0.3f; static int GFD[3]; static float *GF;

static void build_grids(void) {
    free(AGS); free(AGL); free(LGS); free(LGL); free(GF); AGS = AGL = LGS = LGL = NULL; GF = NULL;
    if (!NM) return;
    v3 lo = V(1e9, 1e9, 1e9), hi = V(-1e9, -1e9, -1e9);
    for (int i = 0; i < NM; i++) { lo = vmin(lo, MP[i]); hi = vmax(hi, MP[i]); }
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
    if (NM > AGVcap) { AGVcap = NM + 1024; free(AGV); AGV = malloc(sizeof(float) * 7 * AGVcap); }
    for (int k = 0; k < NM; k++) { int i = AGL[k]; float r2 = MR[i] * MR[i]; AGV[k] = MP[i].x; AGV[AGVcap + k] = MP[i].y; AGV[2 * AGVcap + k] = MP[i].z; AGV[3 * AGVcap + k] = r2 > 0.04f ? 0 : r2;
        AGV[4 * AGVcap + k] = ME[i] * MC[i].x; AGV[5 * AGVcap + k] = ME[i] * MC[i].y; AGV[6 * AGVcap + k] = ME[i] * MC[i].z; }
    free(fill);
    free(AGN); AGN = calloc(nc, 1);
    for (int pass = 0; pass < 2; pass++) for (int i = 0; i < NM; i++) if (pass ? ME[i] > 0 : AGL[AGS[cell[i]]] == i) {
        int z = cell[i] / (AGD[0] * AGD[1]), y = (cell[i] / AGD[0]) % AGD[1], x = cell[i] % AGD[0];
        for (int dz = -1; dz <= 1; dz++) for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) {
            int a = x + dx, b = y + dy, c = z + dz; if (a >= 0 && b >= 0 && c >= 0 && a < AGD[0] && b < AGD[1] && c < AGD[2]) AGN[((long)c * AGD[1] + b) * AGD[0] + a] = 1 + pass; }
    }
    free(cell);
    basis(LDIR, &LE1, &LE2);
    float ulo = 1e9, uhi = -1e9, vlo = 1e9, vhi = -1e9, rmax = 0;
    for (int i = 0; i < NM; i++) { float u = dot(MP[i], LE1), v = dot(MP[i], LE2); ulo = fminf(ulo, u); uhi = fmaxf(uhi, u); vlo = fminf(vlo, v); vhi = fmaxf(vhi, v); rmax = fmaxf(rmax, MR[i]); }
    float sp = SHMAX * tanf(LANG * 0.5f) + 0.01f, rad = rmax + sp;
    LG0[0] = ulo - rad - LGC; LG0[1] = vlo - rad - LGC;
    LGD[0] = (int)((uhi - ulo + 2 * rad) / LGC) + 3; LGD[1] = (int)((vhi - vlo + 2 * rad) / LGC) + 3;
    long nl = (long)LGD[0] * LGD[1];
    LGS = calloc(nl + 1, sizeof(int));
    for (int pass = 0; pass < 2; pass++) {
        int *cnt = pass ? calloc(nl, sizeof(int)) : NULL;
        if (pass) { for (long c = 0; c < nl; c++) LGS[c + 1] += LGS[c]; LGL = malloc(sizeof(int) * (LGS[nl] + 1)); }
        for (int i = 0; i < NM; i++) {
            float u = (dot(MP[i], LE1) - LG0[0]) / LGC, v = (dot(MP[i], LE2) - LG0[1]) / LGC, rr = (MR[i] + sp) / LGC;
            int x0 = (int)(u - rr), x1 = (int)(u + rr), y0 = (int)(v - rr), y1 = (int)(v + rr);
            for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
                if (x < 0 || y < 0 || x >= LGD[0] || y >= LGD[1]) continue;
                float ddx = fmaxf(0, fmaxf(x - u, u - x - 1)), ddy = fmaxf(0, fmaxf(y - v, v - y - 1)); if (ddx * ddx + ddy * ddy > rr * rr) continue;
                long c = (long)y * LGD[0] + x;
                if (!pass) LGS[c + 1]++; else LGL[LGS[c] + cnt[c]++] = i;
            }
        }
        free(cnt);
    }
    if (!ANYGLOW) return;
    // a coarse field of the light that glowing marbles give off
    lo = V(1e9, 1e9, 1e9); hi = V(-1e9, -1e9, -1e9);
    for (int i = 0; i < NM; i++) if (ME[i] > 0) { lo = vmin(lo, MP[i]); hi = vmax(hi, MP[i]); }
    float pad = 6 * GFC;
    GF0[0] = lo.x - pad; GF0[1] = lo.y - pad; GF0[2] = lo.z - pad;
    GFD[0] = (int)((hi.x - lo.x + 2 * pad) / GFC) + 2; GFD[1] = (int)((hi.y - lo.y + 2 * pad) / GFC) + 2; GFD[2] = (int)((hi.z - lo.z + 2 * pad) / GFC) + 2;
    long ng = (long)GFD[0] * GFD[1] * GFD[2]; GF = calloc(3 * ng, sizeof(float)); float *tmp = malloc(sizeof(float) * 3 * ng);
    for (int i = 0; i < NM; i++) if (ME[i] > 0) {
        float g[3] = {(MP[i].x - GF0[0]) / GFC - .5f, (MP[i].y - GF0[1]) / GFC - .5f, (MP[i].z - GF0[2]) / GFC - .5f}; int b[3]; float fr[3];
        for (int k = 0; k < 3; k++) { b[k] = (int)g[k]; fr[k] = g[k] - b[k]; }
        float e = ME[i] * MR[i] * MR[i] / (R * R);
        for (int q = 0; q < 8; q++) { float w = (q & 1 ? fr[0] : 1 - fr[0]) * (q & 2 ? fr[1] : 1 - fr[1]) * (q & 4 ? fr[2] : 1 - fr[2]) * e;
            float *o = &GF[3 * (((long)(b[2] + (q >> 2)) * GFD[1] + b[1] + ((q >> 1) & 1)) * GFD[0] + b[0] + (q & 1))]; o[0] += w * MC[i].x; o[1] += w * MC[i].y; o[2] += w * MC[i].z; }
    }
    long str[3] = {1, GFD[0], (long)GFD[0] * GFD[1]};
    for (int it = 0; it < 3; it++) for (int ax = 0; ax < 3; ax++) {
        #pragma omp parallel for
        for (int z = 0; z < GFD[2]; z++) for (int y = 0; y < GFD[1]; y++) for (int x = 0; x < GFD[0]; x++) {
            long c = ((long)z * GFD[1] + y) * GFD[0] + x; int pos = ax == 0 ? x : ax == 1 ? y : z; float *o = &tmp[3 * c]; o[0] = o[1] = o[2] = 0;
            int rr = it == 2 ? 2 : 1; float iw = 1.f / (2 * rr + 1);
            for (int k = -rr; k <= rr; k++) { if (pos + k < 0 || pos + k >= GFD[ax]) continue; float *s = &GF[3 * (c + k * str[ax])]; o[0] += s[0] * iw; o[1] += s[1] * iw; o[2] += s[2] * iw; }
        }
        float *sw = GF; GF = tmp; tmp = sw;
    }
    free(tmp);
}

static v3 glow_field(v3 p) {
    if (!GF) return V(0, 0, 0);
    float g[3] = {(p.x - GF0[0]) / GFC - .5f, (p.y - GF0[1]) / GFC - .5f, (p.z - GF0[2]) / GFC - .5f}; int b[3]; float f[3];
    for (int k = 0; k < 3; k++) { if (g[k] < 0 || g[k] >= GFD[k] - 1.01f) return V(0, 0, 0); b[k] = (int)g[k]; f[k] = g[k] - b[k]; }
    v3 o = V(0, 0, 0);
    for (int q = 0; q < 8; q++) { float w = (q & 1 ? f[0] : 1 - f[0]) * (q & 2 ? f[1] : 1 - f[1]) * (q & 4 ? f[2] : 1 - f[2]);
        float *s = &GF[3 * (((long)(b[2] + (q >> 2)) * GFD[1] + b[1] + ((q >> 1) & 1)) * GFD[0] + b[0] + (q & 1))]; o.x += w * s[0]; o.y += w * s[1]; o.z += w * s[2]; }
    return o;
}

static float marble_shadow(v3 p, int self) {
    if (!NM) return 1;
    float u = dot(p, LE1), v = dot(p, LE2);
    int cx = (int)floorf((u - LG0[0]) / LGC), cy = (int)floorf((v - LG0[1]) / LGC);
    if (cx < 0 || cy < 0 || cx >= LGD[0] || cy >= LGD[1]) return 1;
    long c = (long)cy * LGD[0] + cx; float vis = 1, tl = tanf(LANG * 0.5f);
    for (int q = LGS[c]; q < LGS[c + 1]; q++) {
        int m = LGL[q]; if (m == self) continue;
        v3 d = sub(MP[m], p); float al = dot(d, LDIR);
        if (al <= 0 || al > SHMAX + MR[m]) continue;
        float pr2 = fmaxf(0, dot(d, d) - al * al), w = al * tl + 0.006f, rw = MR[m] + w;
        if (pr2 > rw * rw) continue;
        float s = smooth(MR[m] - w, rw, sqrtf(pr2)); if (al > SHMAX - 1) s = 1 - (1 - s) * clampf(SHMAX + MR[m] - al, 0, 1);
        vis *= s;
        if (vis < 0.01f) return 0;
    }
    return vis;
}

// the marbles that can shade a marble's surface, listed once per marble and frame
#define NBMAX 120
typedef struct { int n, glow; float x[NBMAX], y[NBMAX], z[NBMAX], q[NBMAX], er[NBMAX], eg[NBMAX], eb[NBMAX]; } Nbr;
static Nbr **NBR;
static void neighbours(int m) {
    Nbr *L = NBR[m]; if (!L) L = NBR[m] = aligned_alloc(64, (sizeof(Nbr) + 63) / 64 * 64);
    v3 p = MP[m]; float r = MR[m]; int n = 0; L->glow = 0;
    int lo[3], hi[3]; float c[3] = {p.x, p.y, p.z}; for (int k = 0; k < 3; k++) { lo[k] = (int)floorf((c[k] - r - 0.36f - AG0[k]) / AGC); hi[k] = (int)floorf((c[k] + r + 0.36f - AG0[k]) / AGC); if (lo[k] < 0) lo[k] = 0; if (hi[k] >= AGD[k]) hi[k] = AGD[k] - 1; }
    for (int z = lo[2]; z <= hi[2]; z++) for (int y = lo[1]; y <= hi[1]; y++) {
        long b = ((long)z * AGD[1] + y) * AGD[0];
        for (int q = AGS[b + lo[0]]; q < AGS[b + hi[0] + 1]; q++) {
            int j = AGL[q]; if (j == m || MR[j] > 0.2f) continue; v3 d = sub(MP[j], p); float reach = r + (ME[j] > 0 ? fmaxf(0.36f, 4 * MR[j]) : 4 * MR[j]);
            if (dot(d, d) > reach * reach) continue; if (n == NBMAX) { z = hi[2]; y = hi[1]; break; }
            L->x[n] = MP[j].x; L->y[n] = MP[j].y; L->z[n] = MP[j].z; L->q[n] = MR[j] * MR[j]; L->er[n] = ME[j] * MC[j].x; L->eg[n] = ME[j] * MC[j].y; L->eb[n] = ME[j] * MC[j].z; n++; if (ME[j] > 0) L->glow = 1;
        }
    }
    L->n = n;
}

static float marble_ao(v3 p, v3 n, int self, v3 *glow) {
    *glow = V(0, 0, 0);
    if (!NM) return 1;
    int x0 = (int)floorf((p.x - AG0[0]) / AGC), y0 = (int)floorf((p.y - AG0[1]) / AGC), z0 = (int)floorf((p.z - AG0[2]) / AGC);
    float occ = 0;
    for (int b = 0; b < nbig; b++) { int m = BIGL[b]; if (m == self) continue; v3 d = sub(MP[m], p); float l2 = dot(d, d), r2 = MR[m] * MR[m]; if (l2 > 12 * r2) continue; float l = sqrtf(l2), cs = dot(n, d) / l; if (cs > 0) occ += cs * r2 / l2 * (1 - l2 / (12 * r2)); }
    if (self >= 0 && MR[self] < 0.2f) {
        const Nbr *L = NBR[self]; int c = L->n; float gx = 0, gy = 0, gz = 0;
        #pragma omp simd reduction(+:occ)
        for (int q = 0; q < c; q++) {
            float dx = L->x[q] - p.x, dy = L->y[q] - p.y, dz = L->z[q] - p.z, l2 = dx * dx + dy * dy + dz * dz + 1e-8f, cs = n.x * dx + n.y * dy + n.z * dz;
            float ok = (cs > 0) & (l2 < 16 * L->q[q]) ? 1.f : 0.f; occ += ok * cs * L->q[q] / (l2 * sqrtf(l2));
        }
        if (L->glow)
        #pragma omp simd reduction(+:gx,gy,gz)
        for (int q = 0; q < c; q++) {
            float dx = L->x[q] - p.x, dy = L->y[q] - p.y, dz = L->z[q] - p.z, l2 = dx * dx + dy * dy + dz * dz + 1e-8f, cs = n.x * dx + n.y * dy + n.z * dz;
            float ok = (cs > 0) & (l2 < 0.1296f) ? 1.f : 0.f, k = ok * cs * L->q[q] / (l2 * sqrtf(l2)) * (1 - l2 / 0.1296f); gx += k * L->er[q]; gy += k * L->eg[q]; gz += k * L->eb[q];
        }
        *glow = V(gx, gy, gz); return 1 - clampf(occ * 0.95f, 0, 0.92f);
    }
    if (x0 < 0 || y0 < 0 || z0 < 0 || x0 >= AGD[0] || y0 >= AGD[1] || z0 >= AGD[2] || !AGN[((long)z0 * AGD[1] + y0) * AGD[0] + x0]) return 1 - clampf(occ * 0.95f, 0, 0.92f);
    int near = AGN[((long)z0 * AGD[1] + y0) * AGD[0] + x0]; float gx = 0, gy = 0, gz = 0; const float *X = AGV, *Y = AGV + AGVcap, *Z = Y + AGVcap, *Q = Z + AGVcap, *E0 = Q + AGVcap, *E1 = E0 + AGVcap, *E2 = E1 + AGVcap;
    int xa = x0 > 0 ? x0 - 1 : 0, xb = x0 + 1 < AGD[0] ? x0 + 1 : AGD[0] - 1; float sx = 1e9f, sy = 0, sz = 0; if (self >= 0) { sx = MP[self].x; sy = MP[self].y; sz = MP[self].z; }
    for (int z = z0 - 1; z <= z0 + 1; z++) { if (z < 0 || z >= AGD[2]) continue;
    for (int y = y0 - 1; y <= y0 + 1; y++) { if (y < 0 || y >= AGD[1]) continue;
        long c = ((long)z * AGD[1] + y) * AGD[0]; int q0 = AGS[c + xa], q1 = AGS[c + xb + 1]; if (q0 == q1) continue;
        #pragma omp simd reduction(+:occ)
        for (int q = q0; q < q1; q++) {
            float dx = X[q] - p.x, dy = Y[q] - p.y, dz = Z[q] - p.z, l2 = dx * dx + dy * dy + dz * dz + 1e-8f, cs = n.x * dx + n.y * dy + n.z * dz;
            float ax = X[q] - sx, ay = Y[q] - sy, az = Z[q] - sz; float ok = (cs > 0) & (l2 < 16 * Q[q]) & (ax * ax + ay * ay + az * az > 1e-9f) ? 1.f : 0.f;
            occ += ok * cs * Q[q] / (l2 * sqrtf(l2));
        }
        if (near > 1)
        #pragma omp simd reduction(+:gx,gy,gz)
        for (int q = q0; q < q1; q++) {
            float dx = X[q] - p.x, dy = Y[q] - p.y, dz = Z[q] - p.z, l2 = dx * dx + dy * dy + dz * dz + 1e-8f, cs = n.x * dx + n.y * dy + n.z * dz;
            float ax = X[q] - sx, ay = Y[q] - sy, az = Z[q] - sz; float ok = (cs > 0) & (l2 < 0.1296f) & (ax * ax + ay * ay + az * az > 1e-9f) ? 1.f : 0.f;
            float k = ok * cs * Q[q] / (l2 * sqrtf(l2)) * (1 - l2 / 0.1296f); gx += k * E0[q]; gy += k * E1[q]; gz += k * E2[q];
        }
    }}
    *glow = V(gx, gy, gz);
    return 1 - clampf(occ * 0.95f, 0, 0.92f);
}

static float moving_shadow(v3 p) {
    if (!nmprim) return 1;
    v3 inv = V(1.f / LDIR.x, 1.f / LDIR.y, 1.f / LDIR.z), e = V(0.2f, 0.2f, 0.05f); int any = 0;
    for (int m = 0; m < nmv; m++) if (ray_aabb(p, inv, sub(mglo[m], e), add(mghi[m], e), 12.f) < 1e29f) any = 1;
    if (!any) return 1;
    v3 lt, lb; basis(LDIR, &lt, &lb); int vis = 0;
    for (int k = 0; k < 7; k++) {
        float a = k * 0.8976f, s = k == 6 ? 0 : sinf(LANG * 0.5f) * (k & 1 ? 0.95f : 0.55f);
        v3 d = norm(add(LDIR, add(mul(lt, s * cosf(a)), mul(lb, s * sinf(a))))); Hit h = {12.f, 0, 0, 0};
        walk(MVW, MVP, p, d, safe_inv(d), &h, 1); vis += h.kind == 0;
    }
    return vis / 7.f;
}

// ---------------------------------------------------------------- shading
static float DOORGLOW[MAXD];

static float noise1(float x) { int i = (int)floorf(x); float f = x - i; f = f * f * (3 - 2 * f); return hash1(i * 1013) * (1 - f) + hash1((i + 1) * 1013) * f; }

static v3 wood_tex(Box *b, v3 p, int face) {
    v3 q = sub(p, b->c); int ga = b->grain, ax = face / 2, i = (ax + 1) % 3, j = (ax + 2) % 3;
    int across = ga == i ? j : ga == j ? i : i;
    float al = dot(q, b->a[ga]), ac = dot(q, b->a[across]);
    float pw = 0.14f, pk = floorf(ac / pw), fr = ac / pw - pk;
    float tint = 0.86f + 0.22f * hash1((uint32_t)(pk + 1000) * 7919u + (uint32_t)(b - BX) * 131u);
    float g = 0.5f + 0.5f * sinf(ac * 210.f + 4.f * noise1(al * 2.3f + pk * 7.f) + 2.f * noise1(al * 9.f + pk));
    float seam = (ax == 2 && ga == 0) ? smooth(0.0f, 0.045f, fminf(fr, 1 - fr)) * 0.45f + 0.55f : 1.f;
    return mul(b->col, tint * (0.88f + 0.16f * g) * seam);
}

static float decal_sdf(Decal *c, float u, float z) {
    float x = (u - c->u) / c->s, y = (z - c->z) / c->s, d = 1e9;
    if (c->type == 0) {           // cloud
        static const float P[5][3] = {{-0.52f, 0.02f, 0.34f}, {-0.16f, 0.24f, 0.44f}, {0.27f, 0.17f, 0.40f}, {0.58f, 0.0f, 0.29f}, {0.0f, -0.02f, 0.30f}};
        for (int i = 0; i < 5; i++) { float dx = x - P[i][0], dy = y - P[i][1]; d = fminf(d, sqrtf(dx * dx + dy * dy) - P[i][2]); }
        float ex = clampf(x, -0.62f, 0.62f), dx = x - ex, dy = y + 0.06f; d = fminf(d, sqrtf(dx * dx + dy * dy) - 0.2f);
        d = fmaxf(d, -0.24f - y);
    } else if (c->type == 1) {    // rounded star
        float a = atan2f(x, y), l = sqrtf(x * x + y * y), k = 2 * PI / 5; a = fabsf(a - k * roundf(a / k));
        float px = l * sinf(a), py = l * cosf(a), ro = 0.52f, ri = 0.25f, ex = ri * sinf(k / 2), ey = ri * cosf(k / 2) - ro;
        float qx = px, qy = py - ro, t = clampf((qx * ex + qy * ey) / (ex * ex + ey * ey), 0, 1), dx = qx - ex * t, dy = qy - ey * t;
        d = sqrtf(dx * dx + dy * dy) * ((ex * qy - ey * qx) > 0 ? 1 : -1) - 0.06f;
    } else if (c->type == 2) {    // heart
        float px = fabsf(x) / 0.95f, py = y / 0.95f + 0.52f;
        if (py + px > 1) { float a = px - 0.25f, b = py - 0.75f; d = sqrtf(a * a + b * b) - 0.35355f; }
        else { float a = py - 1, m = 0.5f * fmaxf(px + py, 0), b1 = px * px + a * a, b2 = (px - m) * (px - m) + (py - m) * (py - m); d = sqrtf(fminf(b1, b2)) * (px - py > 0 ? 1 : -1); }
        d *= 0.95f;
    } else if (c->type == 3) d = sqrtf(x * x + y * y) - 0.5f;                  // dot
    else if (c->type == 4) { float a = sqrtf(x * x + y * y) - 0.5f, b = sqrtf((x - 0.22f) * (x - 0.22f) + (y - 0.12f) * (y - 0.12f)) - 0.42f; d = fmaxf(a, -b); }   // crescent moon
    else if (c->type == 5) { float a = fabsf(sqrtf(x * x + y * y) - 0.42f) - 0.07f; d = a; }   // ring
    return d * c->s;
}

static inline float depth_fade(float z) { return depth_fade0(z) * LIGHTB; }
static float marble_light(float z) { return fmaxf(depth_fade(z), MMIN * smooth(MMIN0, MMIN1, z)); }
static inline float top_boost(float z) { return TOPB > 0 ? 1.f + TOPB * expf((z - ZTOP) / 2.2f) : 1.f; }

static v3 shade_hit(v3 o, v3 d, Hit *h, int primary, int depth);
static v3 env_reflect(v3 p, v3 r) {
    Hit h = {1e30f, 0, 0, 0};
    hit_walls(p, r, &h); hit_static(p, r, &h, 0);
    if (h.kind == 0) return VOIDC;
    return shade_hit(p, r, &h, 0, 1);
}

static v3 shade_surface(v3 p, v3 n, v3 d, v3 alb, float kv, float ao, int primary, float spec, float shin, int depth, int moving, v3 emit) {
    float f = depth_fade(p.z) * top_boost(p.z), fv = clampf(1 - depth_fade(p.z), 0, 1);
    v3 gl = V(0, 0, 0); if (GF) gl = mul(glow_field(add(p, mul(n, 0.2f))), 2.2f * GLOWK * ao);
    if (f < 0.002f && gl.x + gl.y + gl.z < 0.002f) return add(VOIDC, emit);
    float msh = 1, mao = 1; v3 ng = V(0, 0, 0); float ndl = fmaxf(0, dot(n, LDIR));
    if (primary) { if (ndl * kv > 0 && f > 0.002f) msh = marble_shadow(add(p, mul(n, 0.004f)), -1); mao = marble_ao(p, n, -1, &ng); }
    if (RUNTIME && !moving && ndl * kv * msh > 0.01f && primary) msh *= moving_shadow(add(p, mul(n, 0.004f)));
    float amb = AMB * ao * mao * (0.78f + 0.22f * n.z);
    v3 c = mul(alb, KEY * ndl * kv * msh);
    c = add(c, vmul(alb, mul(AMBT, amb)));
    if (spec > 0) {
        v3 hv = norm(sub(LDIR, d));
        float s = powf(fmaxf(0, dot(n, hv)), shin) * spec * KEY * kv * msh * (shin + 8) / (8 * PI);
        c = add(c, V(s, s, s));
        if (depth == 0) {
            float fr = (0.04f + 0.96f * pow5(1 - fmaxf(0, -dot(d, n)))) * 0.5f * spec - 0.014f;
            if (fr > 0) { v3 r = sub(d, mul(n, 2 * dot(d, n))); c = add(c, mul(env_reflect(add(p, mul(n, 0.003f)), r), fr / fmaxf(f, 0.25f))); }
        }
    }
    c = mul(c, f);
    c = add(c, vmul(alb, add(mul(gl, mao), mul(ng, 0.9f * GLOWK))));
    return add(add(c, mul(VOIDC, fv)), emit);
}

static void marble_static_light(int i) {   // the set's light on a marble, worked out the first time a ray hits it
    if (__atomic_load_n(&MLIT[i], __ATOMIC_ACQUIRE)) return;
    v3 c = MP[i], lt, lb; basis(LDIR, &lt, &lb); float r0 = MR[i]; int vis = 0;
    for (int k = 0; k < 12; k++) {
        float r1 = ((k % 3) + 0.5f) / 3.f, r2 = ((k / 3) + 0.5f) / 4.f, ca = 1 - r1 * (1 - cosf(LANG * 0.5f)), sa = sqrtf(fmaxf(0, 1 - ca * ca)), ph = 2 * PI * r2;
        v3 d = norm(add(mul(LDIR, ca), add(mul(lt, sa * cosf(ph)), mul(lb, sa * sinf(ph)))));
        if (!occluded(add(c, mul(d, r0 * 0.7f)), d, 40.f)) vis++;
    }
    MKV[i] = vis / 12.f;
    static const v3 dirs[6] = {{1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}};
    for (int k = 0; k < 6; k++) {
        v3 n = dirs[k], t, b; basis(n, &t, &b); float occ = 0;
        for (int s = 0; s < 6; s++) { float ph = 2 * PI * (s + 0.5f) / 6, st = 0.55f; v3 d = norm(add(mul(n, 0.83f), add(mul(t, st * cosf(ph)), mul(b, st * sinf(ph))))); occ += occl_frac(add(c, mul(d, r0 * 0.9f)), d, 0.9f); }
        MAMB[i][k] = 1 - occ / 6;
    }
    float dl = 0;
    for (int k = 0; k < ndr; k++) {
        if (DOORGLOW[k] <= 0) continue;
        Door *dr = &DR[k]; v3 wc = wall_pt(dr->wall, (dr->u0 + dr->u1) * 0.5f, dr->zb + 0.6f);
        float dd = len(sub(c, wc)); if (dd < 1.6f) dl += DOORGLOW[k] * 0.55f * (1 - dd / 1.6f) * (1 - dd / 1.6f);
    }
    MDOOR[i] = dl;
    static int lock; while (__atomic_exchange_n(&lock, 1, __ATOMIC_ACQUIRE)) _mm_pause();
    if (!__atomic_load_n(&MLIT[i], __ATOMIC_ACQUIRE)) neighbours(i);
    __atomic_store_n(&MLIT[i], 1, __ATOMIC_RELEASE);
    __atomic_store_n(&lock, 0, __ATOMIC_RELEASE);
}

static v3 wall_albedo(int w, float u, float z, float t, v3 *emit) {
    float g = WZ1 < WZ0 ? clampf((WZ0 - z) / (WZ0 - WZ1), 0, 1) : 0; v3 alb = mix(WALLC, WALL2, g);
    if (WPAT == 1) {          // square tiles
        float s = 0.36f, a = u / s, b = z / s, fa = a - floorf(a), fb = b - floorf(b), e = fminf(fminf(fa, 1 - fa), fminf(fb, 1 - fb)) * s, pw = 0.0012f * t;
        float line = 1 - smooth(0.006f - pw, 0.010f + pw, e); line *= clampf(0.02f / (pw + 0.004f), 0, 1);
        float tn = 0.95f + 0.10f * hash1((uint32_t)((int)floorf(a) + 500) * 3571u + (uint32_t)((int)floorf(b) + 900) * 7411u + w * 17u);
        alb = mul(alb, tn * (1 - 0.42f * line));
    } else if (WPAT == 2) {   // wide soft stripes
        float s = 0.8f, a = u / s - floorf(u / s), pw = 0.004f * t / s; float k = smooth(0.5f - 0.01f - pw, 0.5f + 0.01f + pw, a) - smooth(1 - 0.02f - 2 * pw, 1, a);
        alb = mul(alb, 1 - 0.13f * k);
    } else if (WPAT == 3) {   // bricks of colour: big soft checks
        float s = 0.9f; int a = (int)floorf(u / s + 100), b = (int)floorf(z / s + 1000); alb = mul(alb, ((a + b) & 1) ? 1.0f : 0.87f);
    }
    for (int i = 0; i < ncl; i++) {
        Decal *c = &CL[i]; if (c->wall != w || fabsf(u - c->u) > c->s * 1.2f || fabsf(z - c->z) > c->s * 1.0f) continue;
        float sd = decal_sdf(c, u, z), pw = 0.0012f * fmaxf(1.f, t), inside = 1 - smooth(-pw, pw, sd);
        if (c->e <= 0) { float sh = decal_sdf(c, u + 0.012f, z + 0.03f); alb = mul(alb, 1 - (1 - smooth(-0.03f, 0.02f, sh)) * 0.2f * (1 - inside)); }
        float shade = 0.9f + 0.1f * clampf((z - c->z) / c->s + 0.3f, 0, 1);
        alb = add(mul(alb, 1 - inside), mul(c->col, inside * shade));
        if (c->e > 0) *emit = add(*emit, mul(c->col, c->e * (inside + 0.10f * expf(-fmaxf(sd, 0) / (0.16f * c->s)))));
    }
    return alb;
}

static v3 shade_marble(v3 p, v3 d, int m, int depth) {
    v3 c = MP[m], n = norm(sub(p, c)), alb = MC[m]; int ty = MTY[m];
    marble_static_light(m);
    if (ty == 2) {      // the giant: a swirl that turns as it rolls
        v3 q = n; int b = -1; for (int k = 0; k < 8; k++) if ((int)ROT[5 * k] == MID[m]) b = k;
        if (b >= 0) { v3 a = V(-ROT[5 * b + 1], -ROT[5 * b + 2], -ROT[5 * b + 3]); float w = ROT[5 * b + 4]; v3 t = mul(cross(a, n), 2); q = add(n, add(mul(t, w), cross(a, t))); }
        float lon = atan2f(q.y, q.x), s = sinf(3 * lon + 3.4f * q.z), s2 = sinf(6 * lon + 6.8f * q.z + 1.2f);
        v3 c1 = alb, c2 = V(1.0f, 0.93f, 0.88f), c3 = V(1.0f, 0.36f, 0.50f);
        alb = mix(c1, c2, smooth(-0.06f, 0.06f, s)); alb = mix(alb, c3, smooth(0.90f, 0.95f, s2) * (s > 0)); 
    }
    float msh = marble_shadow(add(p, mul(n, 0.003f)), m); v3 ng; float mao = marble_ao(p, n, m, &ng);
    float kv = MKV[m] * msh, ndl = fmaxf(0, dot(n, LDIR));
    float w[6] = {fmaxf(0, n.x), fmaxf(0, -n.x), fmaxf(0, n.y), fmaxf(0, -n.y), fmaxf(0, n.z), fmaxf(0, -n.z)}, ws = 0, aa = 0;
    for (int k = 0; k < 6; k++) { w[k] *= w[k]; ws += w[k]; aa += w[k] * MAMB[m][k]; }
    aa /= ws;
    float amb = AMB * aa * mao * (0.8f + 0.2f * n.z), lf = marble_light(c.z) * top_boost(c.z);
    v3 col = add(mul(alb, KEY * ndl * kv), vmul(alb, mul(AMBT, amb)));
    col = add(col, mul(alb, MDOOR[m]));
    col = mul(col, lf * (ty == 1 ? 0.65f : 1.f));
    v3 hv = norm(sub(LDIR, d)); float nh = fmaxf(0, dot(n, hv));
    float sp = (powf(nh, 260.f) * 5.5f + powf(nh, 26.f) * 0.12f) * KEY * kv * lf;
    v3 sc = ty == 1 ? V(1.f, 0.9f, 0.62f) : V(1, 1, 1); col = add(col, mul(sc, sp));
    v3 gl = V(0, 0, 0); if (GF) gl = mul(glow_field(add(p, mul(n, 0.15f))), 1.1f * GLOWK);
    col = add(col, vmul(alb, add(mul(gl, mao), mul(ng, 0.8f * GLOWK))));
    float ndv = fmaxf(0, -dot(d, n));
    if (ME[m] > 0) { float k = ME[m] * (0.45f + 0.75f * ndv * ndv); col = add(mul(col, 1), mul(alb, k)); if (ty == 0) { float h = ME[m] * 0.30f * ndv * ndv * ndv * ndv; col = add(col, V(h, h, h)); } }
    if (depth == 0) {
        v3 r = sub(d, mul(n, 2 * dot(d, n))); float f5 = pow5(1 - ndv), fr = ty == 1 ? 0.62f + 0.38f * f5 : 0.05f + 0.95f * f5;
        v3 env = env_reflect(add(p, mul(n, 0.002f)), r); float occ = 0.35f + 0.65f * mao;
        if (ty == 1) { env = vmul(env, mix(alb, V(1, 1, 1), f5)); col = add(mul(col, 0.8f), mul(env, fr * occ)); }
        else col = add(mul(col, 1 - fr * 0.6f), mul(env, fr * occ));
    }
    return col;
}

static v3 shade_hit(v3 o, v3 d, Hit *h, int primary, int depth) {
    if (h->kind == 1) return SKYC;
    if (h->kind == 0) return VOIDC;
    v3 p = add(o, mul(d, h->t)), zero = V(0, 0, 0);
    if (h->kind == 2) {
        int w = h->idx; v3 n = wall_normal(w); float u = w < 2 ? p.y : p.x, z = p.z, U = w < 2 ? SY : SX, lm[2] = {1, 1};
        if (depth_fade(z) < 0.002f && !GF) return VOIDC;
        if (z > ZB0 && z < ZB1) lm_sample(WLOFF[w], WLW[w], WLH, (u + U) / (2 * U), (z - ZB0) / (ZB1 - ZB0), lm);
        v3 emit = zero, alb = wall_albedo(w, u, z, h->t, &emit);
        return shade_surface(p, n, d, alb, lm[0], lm[1], primary, WSPEC, 60, depth, 0, mul(emit, depth_fade(z)));
    }
    if (h->kind == 3) {
        Box *b = &BX[h->idx]; int f = h->face, ax = f / 2; float sg = (f & 1) ? -1.f : 1.f;
        v3 n = mul(b->a[ax], sg); int i = (ax + 1) % 3, j = (ax + 2) % 3; v3 q = sub(p, b->c);
        float uu = clampf((dot(q, b->a[i]) / b->h[i] + 1) * 0.5f, 0, 1), vv = clampf((dot(q, b->a[j]) / b->h[j] + 1) * 0.5f, 0, 1);
        float lm[2]; lm_sample(b->lm[f], b->lw[f], b->lh[f], uu, vv, lm);
        v3 alb = b->col; float spec = 0, shin = 1; v3 emit = zero;
        if (b->mat == 1) { alb = wood_tex(b, p, f); spec = 0.18f; shin = 40; }
        else if (b->mat == 7 || b->mat == 9) { spec = 0.55f; shin = 110; }
        else if (b->mat == 8) emit = mul(b->col, 1.3f * depth_fade(p.z));
        else if (b->mat == 5) {
            float g = 0;
            for (int k = 0; k < ndr; k++) {
                Door *dr = &DR[k]; if (DOORGLOW[k] <= 0) continue; v3 wn = wall_normal(dr->wall), wc = wall_pt(dr->wall, (dr->u0 + dr->u1) * 0.5f, dr->zb + dr->h * 0.5f), dd = sub(p, wc);
                float rr = 0.6f * (dr->u1 - dr->u0) + 0.6f * dr->h;
                if (fabsf(dot(dd, wn)) < dr->depth + 0.4f && len(sub(dd, mul(wn, dot(dd, wn)))) < rr) g = fmaxf(g, DOORGLOW[k] * (0.35f + 0.65f * clampf(-dot(dd, wn) / dr->depth, 0, 1)));
            }
            g *= depth_fade(p.z); emit = V(g, g * 0.98f, g * 0.94f);
        }
        return shade_surface(p, n, d, alb, lm[0], lm[1], primary, spec, shin, depth, b->mv >= 0, emit);
    }
    if (h->kind == 4) {
        Cap *c = &CP[h->idx]; v3 ba = sub(c->b, c->a); float s = clampf(dot(sub(p, c->a), ba) / dot(ba, ba), 0, 1);
        v3 n = norm(sub(p, add(c->a, mul(ba, s))));
        if (c->mat == 7) { float kv = primary && c->r > 0.04f ? (occluded(add(p, mul(n, 0.01f)), LDIR, 20.f) ? 0.f : 1.f) : 0.85f; return shade_surface(p, n, d, c->col, kv, 0.85f, primary, 0.6f, 110, depth, 1, zero); }
        if (c->mat == 8) return shade_surface(p, n, d, c->col, 0.85f, 0.85f, primary, 0, 1, 1, 1, mul(c->col, 1.3f * depth_fade(p.z)));
        return shade_surface(p, n, d, c->col, 0.85f, 0.85f, primary, c->mat == 6 ? 0.6f : 0.9f, c->mat == 6 ? 60 : 90, 1, 1, zero);
    }
    return shade_marble(p, d, h->idx, depth);
}

// ---------------------------------------------------------------- camera / frames
typedef struct { float t, ts; v3 p, f, u; float fov, fade, light; float glow[MAXD]; } Cam;
#define REC (14 + MAXD)
static int NF, NMAX; static float *POS, *COL, *ROTS; static float FPS = 30;

static void set_marbles(float t, v3 campos) {
    float ff = t * FPS; int f0 = (int)floorf(ff + 1e-3f); float a = fmaxf(0, ff - f0);
    if (f0 < 0) { f0 = 0; a = 0; } if (f0 >= NF - 1) { f0 = NF - 2; a = 1; }
    memcpy(ROT, &ROTS[(long)f0 * 40], sizeof ROT);
    if (a > 0) { float *n = &ROTS[(long)(f0 + 1) * 40]; for (int b = 0; b < 8; b++) if (n[5 * b] >= 0 && ROT[5 * b] >= 0) { float dt = 0, l = 0; for (int k = 1; k < 5; k++) dt += ROT[5 * b + k] * n[5 * b + k]; for (int k = 1; k < 5; k++) { ROT[5 * b + k] = ROT[5 * b + k] * (1 - a) + (dt < 0 ? -1 : 1) * n[5 * b + k] * a; l += ROT[5 * b + k] * ROT[5 * b + k]; } l = 1 / sqrtf(l); for (int k = 1; k < 5; k++) ROT[5 * b + k] *= l; } }
    NM = 0; nbig = 0; ANYGLOW = 0;
    for (int i = 0; i < NMAX; i++) {
        float *p0 = &POS[((long)f0 * NMAX + i) * 3], *p1 = &POS[((long)(f0 + 1) * NMAX + i) * 3], *cc = &COL[6 * i];
        int ok0 = !bad(p0[0]), ok1 = !bad(p1[0]);
        if (!ok0 && !ok1) continue;
        v3 p;
        if (ok0 && ok1) p = V(p0[0] + (p1[0] - p0[0]) * a, p0[1] + (p1[1] - p0[1]) * a, p0[2] + (p1[2] - p0[2]) * a);
        else if (ok0) { if (a > 0.5f) continue; p = V(p0[0], p0[1], p0[2]); }
        else { if (a < 0.5f) continue; p = V(p1[0], p1[1], p1[2]); }
        if (len(sub(p, campos)) < cc[4] + 0.16f || fabsf(p.z) > 900) continue;
        MP[NM] = p; MC[NM] = V(cc[0], cc[1], cc[2]); ME[NM] = cc[3]; MR[NM] = cc[4]; MTY[NM] = (int)cc[5]; MID[NM] = i; MLIT[NM] = 0;
        if (cc[3] > 0) ANYGLOW = 1; if (cc[4] > 0.2f && nbig < 16) BIGL[nbig++] = NM;
        NM++;
    }
    for (int i = 0; i < NM; i++) MI[i] = i;
    if (NM) { mnn = 1; mbuild(0, 0, NM); wide_marbles(); }
    build_grids();
}

static inline int trace_hit(v3 o, v3 d, Hit *h) {
    h->t = 1e30f; h->kind = 0; h->idx = -1; h->face = 0;
    hit_walls(o, d, h); hit_marbles(o, d, h); hit_static(o, d, h, 0);
    return h->kind * 100000 + (h->kind == 3 ? h->idx * 8 + h->face : h->idx);
}
static v3 trace(v3 o, v3 d, int *id) { Hit h; *id = trace_hit(o, d, &h); return shade_hit(o, d, &h, 1, 0); }

static inline float aces(float x) { return clampf((x * (2.51f * x + 0.03f)) / (x * (2.43f * x + 0.59f) + 0.14f), 0, 1); }
static unsigned char SRGB[4097];

static void render_cam(Cam *cm, int W, int H, float *acc, int extra) {
    LIGHTB = cm->light;
    for (int k = 0; k < ndr; k++) DOORGLOW[k] = cm->glow[k];
    if (nmprim) { pose_moving(cm->ts); for (int b = 0; b < nbx; b++) if (BX[b].mv >= 0) bake_box(&BX[b], 3, 3); }
    set_marbles(cm->t, cm->p);
    v3 f = norm(cm->f), u = norm(cm->u), r = norm(cross(f, u)); u = cross(r, f);
    float th = tanf(cm->fov * PI / 360.f), tw = th * W / H;
    static float *img; static int *ids; if (!img) { img = malloc(sizeof(float) * 3 * W * H); ids = malloc(sizeof(int) * W * H); }
    #pragma omp parallel for schedule(dynamic, 2)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float sx = ((x + 0.5f) / W * 2 - 1) * tw, sy = (1 - (y + 0.5f) / H * 2) * th;
        int id; v3 c = trace(cm->p, norm(add(f, add(mul(r, sx), mul(u, sy)))), &id);
        img[3 * (y * W + x)] = c.x; img[3 * (y * W + x) + 1] = c.y; img[3 * (y * W + x) + 2] = c.z; ids[y * W + x] = id;
    }
    #pragma omp parallel for schedule(dynamic, 2)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        int id = ids[y * W + x], edge = 0, inner = 0; float *c0 = &img[3 * (y * W + x)];
        for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) {
            int xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= W || yy >= H) continue;
            float *c1 = &img[3 * (yy * W + xx)], df = fabsf(c1[0] - c0[0]) + fabsf(c1[1] - c0[1]) + fabsf(c1[2] - c0[2]);
            if (ids[yy * W + xx] != id) { if (df > 0.012f) edge = 1; } else if (df > 0.20f + 0.22f * (c0[0] + c0[1] + c0[2])) inner = edge = 1;   // a step in shading, judged against how bright it is
        }
        float s0 = c0[0], s1 = c0[1], s2 = c0[2];
        if (edge && extra > 0) {
            for (int k = 0; k < extra; k++) {
                float jx = ((k % 2) + 0.25f + 0.5f * hash1(k * 7 + x * 13 + y * 17)) * 0.5f, jy = ((k / 2 % 2) + 0.25f + 0.5f * hash1(k * 11 + x * 3 + y * 29)) * 0.5f;
                float sx = ((x + jx) / W * 2 - 1) * tw, sy = (1 - (y + jy) / H * 2) * th;
                v3 dd = norm(add(f, add(mul(r, sx), mul(u, sy)))), c; Hit hh; int id2 = trace_hit(cm->p, dd, &hh), found = 0;
                if (!inner) {
                    if (id2 == id) { c = V(c0[0], c0[1], c0[2]); found = 1; }
                    else { int dx = jx < 0.5f ? -1 : 1, dy = jy < 0.5f ? -1 : 1; static const int OX[8] = {1, 0, 1, 0, 1, -1, -1, -1}, OY[8] = {0, 1, 1, -1, -1, 0, 1, -1};
                        for (int q = 0; q < 8 && !found; q++) { int xx = x + dx * OX[q], yy = y + dy * OY[q]; if (xx < 0 || yy < 0 || xx >= W || yy >= H || ids[yy * W + xx] != id2) continue; float *cc = &img[3 * (yy * W + xx)]; c = V(cc[0], cc[1], cc[2]); found = 1; } }
                }
                if (!found) c = shade_hit(cm->p, dd, &hh, 1, 0);
                s0 += fminf(c.x, 6); s1 += fminf(c.y, 6); s2 += fminf(c.z, 6);
            }
            s0 /= extra + 1; s1 /= extra + 1; s2 /= extra + 1;
        }
        float *a = &acc[3 * (y * W + x)]; a[0] += s0; a[1] += s1; a[2] += s2;
    }
}

static void finish(float *acc, int W, int H, float fade, unsigned char *out) {
    int w4 = W / 4, h4 = H / 4;
    static float *bl, *tmp; if (!bl) { bl = malloc(3 * w4 * h4 * sizeof(float)); tmp = malloc(3 * w4 * h4 * sizeof(float)); }
    #pragma omp parallel for
    for (int y = 0; y < h4; y++) for (int x = 0; x < w4; x++) for (int c = 0; c < 3; c++) {
        float s = 0; for (int yy = 0; yy < 4; yy++) for (int xx = 0; xx < 4; xx++) s += acc[3 * ((y * 4 + yy) * W + x * 4 + xx) + c];
        bl[3 * (y * w4 + x) + c] = clampf(s / 16 * EXPO - 1.0f, 0, 8);
    }
    int rad = H / 160; if (rad < 1) rad = 1;
    for (int it = 0; it < 3; it++) {
        #pragma omp parallel for
        for (int y = 0; y < h4; y++) for (int c = 0; c < 3; c++) {
            float *s = &bl[3 * y * w4 + c], *o = &tmp[3 * y * w4 + c], sum = 0; for (int k = 0; k <= rad && k < w4; k++) sum += s[3 * k];
            for (int x = 0; x < w4; x++) { o[3 * x] = sum / (2 * rad + 1); if (x + rad + 1 < w4) sum += s[3 * (x + rad + 1)]; if (x - rad >= 0) sum -= s[3 * (x - rad)]; }
        }
        #pragma omp parallel for
        for (int x = 0; x < 3 * w4; x++) {
            float sum = 0; long st = 3 * w4; for (int k = 0; k <= rad && k < h4; k++) sum += tmp[x + k * st];
            for (int y = 0; y < h4; y++) { bl[x + y * st] = sum / (2 * rad + 1); if (y + rad + 1 < h4) sum += tmp[x + (y + rad + 1) * st]; if (y - rad >= 0) sum -= tmp[x + (y - rad) * st]; }
        }
    }
    float asp = (float)W / H;
    #pragma omp parallel for
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float fx = (x + 0.5f) / 4 - 0.5f, fy = (y + 0.5f) / 4 - 0.5f;
        int x0 = (int)clampf(floorf(fx), 0, w4 - 1), y0 = (int)clampf(floorf(fy), 0, h4 - 1), x1 = x0 + 1 < w4 ? x0 + 1 : x0, y1 = y0 + 1 < h4 ? y0 + 1 : y0;
        float ax = clampf(fx - x0, 0, 1), ay = clampf(fy - y0, 0, 1), vx = (x + 0.5f) / W - 0.5f, vy = (y + 0.5f) / H - 0.5f;
        float r2 = vx * vx * (asp > 1 ? 1.f : 1.6f) + vy * vy * (asp > 1 ? 0.8f : 1.f), vig = 1 - 0.77f * r2 * powf(r2, 0.2f);
        float o[3];
        for (int c = 0; c < 3; c++) {
            float b = (bl[3 * (y0 * w4 + x0) + c] * (1 - ax) + bl[3 * (y0 * w4 + x1) + c] * ax) * (1 - ay) + (bl[3 * (y1 * w4 + x0) + c] * (1 - ax) + bl[3 * (y1 * w4 + x1) + c] * ax) * ay;
            o[c] = aces((acc[3 * (y * W + x) + c] * EXPO + b * BLOOM) * vig);
        }
        float lum = 0.2126f * o[0] + 0.7152f * o[1] + 0.0722f * o[2];
        for (int c = 0; c < 3; c++) {
            float v = clampf(lum + (o[c] - lum) * 1.16f, 0, 1) * fade;
            float s = v <= 0.0031308f ? 12.92f * v : 1.055f * powf(v, 1 / 2.4f) - 0.055f; s = s * 255.f + hash1(x * 7 + y * 131 + c * 911) - 0.5f;
            out[3 * (y * W + x) + c] = (unsigned char)clampf(s + 0.5f, 0, 255);
        }
    }
}

static void *readall(const char *path, long *n) {
    FILE *f = fopen(path, "rb"); if (!f) { perror(path); exit(1); }
    fseek(f, 0, SEEK_END); *n = ftell(f); fseek(f, 0, SEEK_SET);
    void *b = malloc(*n + 16); if (fread(b, 1, *n, f) != (size_t)*n) exit(3); fclose(f); return b;
}

int main(int argc, char **argv) {
    if (argc < 5) { fprintf(stderr, "usage: render bake|video ...\n"); return 1; }
    load_scene(argv[2]); load_look(argv[3]); build_bvh(); layout_lm(); (void)SRGB;
    if (!strcmp(argv[1], "bake")) {
        bake(); FILE *f = fopen(argv[4], "wb"); fwrite(&nlm, sizeof(long), 1, f); fwrite(LM, sizeof(float), 2 * nlm, f); fclose(f);
        fprintf(stderr, "lightmap texels: %ld\n", nlm); return 0;
    }
    RUNTIME = 1; if (nmprim) pose_moving(0);
    { long n; void *b = readall(argv[4], &n); long m = *(long *)b; if (m != nlm) { fprintf(stderr, "bake mismatch\n"); return 4; } LM = (float *)((char *)b + sizeof(long)); }
    long n; FILE *pf = fopen(argv[5], "rb"); int32_t hd[2]; if (!pf || fread(hd, 4, 2, pf) != 2) return 3; NF = hd[0]; NMAX = hd[1];
    COL = readall(argv[6], &n); ROTS = readall(argv[7], &n);
    long cn; float *cam = readall(argv[8], &cn);
    int W = atoi(argv[9]), H = atoi(argv[10]), f0 = atoi(argv[11]), f1 = atoi(argv[12]), extra = argc > 13 ? atoi(argv[13]) : 4;
    // only the frames this run needs
    int a = f0 - 2 < 0 ? 0 : f0 - 2, b = f1 + 3 > NF ? NF : f1 + 3; if (a > b - 2) a = b - 2 < 0 ? 0 : b - 2;
    long fs = (long)NMAX * 12; float *win = malloc(fs * (b - a) + 16); fseek(pf, 8 + fs * a, SEEK_SET); if (fread(win, fs, b - a, pf) != (size_t)(b - a)) return 3; fclose(pf);
    POS = win - (long)a * NMAX * 3; NF = b;
    int M = NMAX + 1;
    MP = malloc(sizeof(v3) * M); MC = malloc(sizeof(v3) * M); MR = malloc(4 * M); ME = malloc(4 * M); MTY = malloc(4 * M); MID = malloc(4 * M); MLIT = malloc(4 * M);
    MKV = malloc(4 * M); MAMB = malloc(24 * M); MDOOR = malloc(4 * M); MI = malloc(4 * M); MN = malloc(sizeof(Node) * (2 * M + 8)); NBR = calloc(M, sizeof(Nbr *));
    int ncamf = (int)cam[0], rec = (int)cam[1]; if (rec != REC) { fprintf(stderr, "camera record mismatch\n"); return 5; }
    long *foff = malloc(sizeof(long) * ncamf), o = 2; for (int i = 0; i < ncamf; i++) { foff[i] = o; o += 1 + (long)cam[o] * rec; }
    float *acc = malloc(sizeof(float) * 3 * W * H); unsigned char *out = malloc(3 * W * H);
    for (int fr = f0; fr < f1 && fr < ncamf; fr++) {
        long q = foff[fr]; int Kf = (int)cam[q]; q++; float fade = 1; memset(acc, 0, sizeof(float) * 3 * W * H);
        for (int k = 0; k < Kf; k++) {
            float *c = &cam[q + (long)k * rec]; Cam cm;
            cm.t = c[0]; cm.ts = c[1]; cm.p = V(c[2], c[3], c[4]); cm.f = V(c[5], c[6], c[7]); cm.u = V(c[8], c[9], c[10]); cm.fov = c[11]; cm.fade = c[12]; cm.light = c[13];
            for (int d = 0; d < MAXD; d++) cm.glow[d] = c[14 + d];
            render_cam(&cm, W, H, acc, Kf > 1 ? (extra + 1) / 2 : extra); fade = cm.fade;
        }
        if (Kf > 1) for (long i = 0; i < 3L * W * H; i++) acc[i] /= Kf;
        finish(acc, W, H, fade, out); fwrite(out, 1, 3 * W * H, stdout); fflush(stdout);
    }
    return 0;
}
