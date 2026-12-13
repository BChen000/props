// Ray tracer for the glass-fill Short: glossy marbles (from sim.c's position files) in thin-walled glasses on a
// studio floor with a back wall. Glass is drawn as clear sheets (Fresnel reflections of the studio, no bending).
// Soft key shadows, short-range ambient occlusion, motion blur for moving marbles, adaptive anti-aliasing.
//
// usage: render SCENE CAMFILE F0 F1 [SCALE]   -> raw RGB24 frames F0..F1-1 on stdout
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { float x, y, z; } V3;
static inline V3 v3(float x, float y, float z) { V3 r = {x, y, z}; return r; }
static inline V3 add(V3 a, V3 b) { return v3(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V3 sub(V3 a, V3 b) { return v3(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline V3 mul(V3 a, float s) { return v3(a.x * s, a.y * s, a.z * s); }
static inline V3 vmul(V3 a, V3 b) { return v3(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline float dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V3 cross(V3 a, V3 b) { return v3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline V3 norm(V3 a) { float l = sqrtf(dot(a, a)); return l > 0 ? mul(a, 1.0f / l) : a; }

// ---------------------------------------------------------------- scene (read from SCENE)
static int W, H;
static float FPS, FOVY, SHUTTER, EXPO, WALLZ;
static float RI, RO, HG, BASE;
static V3 STUDIO, LCOL, AMB, LOFF;
static float LRAD;
static int NPAL;
static V3 PAL[32];
typedef struct {
    float cx, r; int n, nf, f0; float *pos;           // pos[nf][n][3]
    // per frame
    int active; float *P, *Vv; int *cells, *cstart; int nx, ny, nz; float gx0, gy0, gz0, cs; float ytop;
} Glass;
static int NG;
static Glass G[16];
static float MOVX0[16], MOVX1[16], MOVY0[16], MOVY1[16], FILLH[16];   // world x range of each glass's moving marbles this frame (empty: x0 > x1)

static uint32_t hash32(uint32_t x) { x ^= x >> 16; x *= 0x7feb352d; x ^= x >> 15; x *= 0x846ca68b; x ^= x >> 16; return x; }
typedef struct { uint32_t s; } Rng;
static inline float rnd(Rng *r) { r->s = r->s * 1664525u + 1013904223u; return (hash32(r->s) >> 8) * (1.0f / 16777216.0f); }

static V3 srgb_lin(float r, float g, float b) {
    float c[3] = {r / 255, g / 255, b / 255};
    for (int i = 0; i < 3; i++) c[i] = c[i] <= 0.04045f ? c[i] / 12.92f : powf((c[i] + 0.055f) / 1.055f, 2.4f);
    return v3(c[0], c[1], c[2]);
}

static void load_scene(const char *path) {
    FILE *f = fopen(path, "r");
    if (!f) { fprintf(stderr, "no scene %s\n", path); exit(1); }
    char key[64];
    while (fscanf(f, "%63s", key) == 1) {
        if (!strcmp(key, "size")) fscanf(f, "%d %d %f", &W, &H, &FPS);
        else if (!strcmp(key, "fovy")) { fscanf(f, "%f", &FOVY); FOVY *= (float)M_PI / 180; }
        else if (!strcmp(key, "shutter")) fscanf(f, "%f", &SHUTTER);
        else if (!strcmp(key, "exposure")) fscanf(f, "%f", &EXPO);
        else if (!strcmp(key, "wallz")) fscanf(f, "%f", &WALLZ);
        else if (!strcmp(key, "glassdim")) fscanf(f, "%f %f %f %f", &RI, &RO, &HG, &BASE);
        else if (!strcmp(key, "studio")) { float r, g, b; fscanf(f, "%f %f %f", &r, &g, &b); STUDIO = srgb_lin(r, g, b); }
        else if (!strcmp(key, "light")) fscanf(f, "%f %f %f %f %f %f %f %f", &LOFF.x, &LOFF.y, &LOFF.z, &LRAD, &LCOL.x, &LCOL.y, &LCOL.z, &AMB.x);
        else if (!strcmp(key, "color")) { float r, g, b; fscanf(f, "%f %f %f", &r, &g, &b); PAL[NPAL++] = srgb_lin(r, g, b); }
        else if (!strcmp(key, "glass")) {
            Glass *g = &G[NG++];
            char pp[512];
            fscanf(f, "%f %d %511s", &g->cx, &g->f0, pp);
            if (!strcmp(pp, "none")) { g->n = 0; g->nf = 1; g->r = 0.1f; g->pos = NULL; g->P = NULL; g->Vv = NULL; g->cells = NULL; g->cstart = NULL; continue; }
            FILE *fp = fopen(pp, "rb");
            if (!fp) { fprintf(stderr, "no %s\n", pp); exit(1); }
            int32_t hdr[2]; float r;
            fread(hdr, 4, 2, fp); fread(&r, 4, 1, fp);
            g->n = hdr[0]; g->nf = hdr[1]; g->r = r;
            g->pos = malloc((size_t)g->n * g->nf * 3 * 4);
            fread(g->pos, 4, (size_t)g->n * g->nf * 3, fp);
            fclose(fp);
            g->P = malloc(g->n * 3 * 4); g->Vv = malloc(g->n * 3 * 4);
            g->cells = NULL; g->cstart = NULL;
        }
    }
    AMB = mul(STUDIO, AMB.x);
    fclose(f);
}

// ---------------------------------------------------------------- per-frame marble grids
static void setup_frame(int f, float camx) {
    for (int gi = 0; gi < NG; gi++) {
        Glass *g = &G[gi];
        free(g->cells); free(g->cstart); g->cells = NULL; g->cstart = NULL;
        g->active = 0;
        MOVX0[gi] = 1e9f; MOVX1[gi] = -1e9f; FILLH[gi] = 0;
        if (g->n == 0 || fabsf(g->cx - camx) > 9.0f) continue;
        int sf = f - g->f0;
        if (sf < 0) continue;
        if (sf >= g->nf) sf = g->nf - 1;
        int s0 = sf > 0 ? sf - 1 : sf, s1 = sf < g->nf - 1 ? sf + 1 : sf;
        float span = (s1 - s0) / FPS;
        float *A = g->pos + (size_t)sf * g->n * 3, *B0 = g->pos + (size_t)s0 * g->n * 3, *B1 = g->pos + (size_t)s1 * g->n * 3;
        float ytop = BASE;
        int cnt = 0;
        for (int i = 0; i < g->n; i++) {
            g->P[3*i] = A[3*i] + g->cx; g->P[3*i+1] = A[3*i+1]; g->P[3*i+2] = A[3*i+2];
            int ok = A[3*i+1] > -100 && B0[3*i+1] > -100 && B1[3*i+1] > -100 && span > 0;
            for (int k = 0; k < 3; k++) g->Vv[3*i+k] = ok ? (B1[3*i+k] - B0[3*i+k]) / span : 0;
            if (A[3*i+1] > -100) { cnt++; if (A[3*i+1] > ytop) ytop = A[3*i+1]; }
        }
        if (!cnt) continue;
        g->active = 1;
        MOVX0[gi] = 1e9f; MOVX1[gi] = -1e9f; MOVY0[gi] = 1e9f; MOVY1[gi] = -1e9f;
        for (int i = 0; i < g->n; i++) {
            if (g->P[3*i+1] < -100) continue;
            float sp2 = g->Vv[3*i] * g->Vv[3*i] + g->Vv[3*i+1] * g->Vv[3*i+1] + g->Vv[3*i+2] * g->Vv[3*i+2];
            if (sp2 < 0.5f && g->P[3*i+1] < HG && g->P[3*i+1] + 0.6f * g->r > FILLH[gi]) FILLH[gi] = g->P[3*i+1] + 0.6f * g->r;
            if (sp2 * SHUTTER * SHUTTER > 0.09f * g->r * g->r) {
                if (g->P[3*i] - g->r < MOVX0[gi]) MOVX0[gi] = g->P[3*i] - g->r;
                if (g->P[3*i] + g->r > MOVX1[gi]) MOVX1[gi] = g->P[3*i] + g->r;
                float ys = fabsf(g->Vv[3*i+1]) * SHUTTER * 0.5f + g->r;
                if (g->P[3*i+1] - ys < MOVY0[gi]) MOVY0[gi] = g->P[3*i+1] - ys;
                if (g->P[3*i+1] + ys > MOVY1[gi]) MOVY1[gi] = g->P[3*i+1] + ys;
            }
        }
        float r = g->r, m = r + 1.5f;
        g->cs = fmaxf(2.2f * r, 0.035f);
        g->gx0 = g->cx - RI - m; g->gz0 = -RI - m; g->gy0 = BASE - r - 0.5f;
        g->ytop = ytop + m;
        g->nx = (int)ceil((2 * RI + 2 * m) / g->cs); g->nz = g->nx;
        g->ny = (int)ceil((g->ytop - g->gy0) / g->cs) + 1;
        long nc = (long)g->nx * g->ny * g->nz;
        int *cnts = calloc(nc + 1, sizeof(int));
        for (int pass = 0; pass < 2; pass++) {
            if (pass == 1) {
                g->cstart = malloc((nc + 1) * sizeof(int));
                int acc = 0;
                for (long c = 0; c < nc; c++) { g->cstart[c] = acc; acc += cnts[c]; cnts[c] = 0; }
                g->cstart[nc] = acc;
                g->cells = malloc((acc + 1) * sizeof(int));
            }
            for (int i = 0; i < g->n; i++) {
                if (g->P[3*i+1] < -100) continue;
                float ext[3];
                for (int k = 0; k < 3; k++) ext[k] = r + fabsf(g->Vv[3*i+k]) * SHUTTER * 0.5f;
                int lo[3], hi[3];
                float o[3] = {g->gx0, g->gy0, g->gz0};
                int nn[3] = {g->nx, g->ny, g->nz};
                for (int k = 0; k < 3; k++) {
                    lo[k] = (int)floorf((g->P[3*i+k] - ext[k] - o[k]) / g->cs);
                    hi[k] = (int)floorf((g->P[3*i+k] + ext[k] - o[k]) / g->cs);
                    if (lo[k] < 0) lo[k] = 0; if (hi[k] >= nn[k]) hi[k] = nn[k] - 1;
                }
                for (int y = lo[1]; y <= hi[1]; y++) for (int z = lo[2]; z <= hi[2]; z++) for (int x = lo[0]; x <= hi[0]; x++) {
                    long c = ((long)y * g->nz + z) * g->nx + x;
                    if (pass == 0) cnts[c]++;
                    else g->cells[g->cstart[c] + cnts[c]++] = i;
                }
            }
        }
        free(cnts);
    }
}

// nearest marble hit along o + t d (t in (tmin, tmax)) at shutter time tau; returns glass index or -1
static int trace_marbles(V3 o, V3 d, float tmin, float tmax, float tau, float *th, int *mi, int any) {
    int best = -1;
    float bt = tmax;
    for (int gi = 0; gi < NG; gi++) {
        Glass *g = &G[gi];
        if (!g->active) continue;
        float bmin[3] = {g->gx0, g->gy0, g->gz0};
        float bmax[3] = {g->gx0 + g->nx * g->cs, g->gy0 + g->ny * g->cs, g->gz0 + g->nz * g->cs};
        float oo[3] = {o.x, o.y, o.z}, dd[3] = {d.x, d.y, d.z};
        float t0 = tmin, t1 = bt;
        int miss = 0;
        for (int k = 0; k < 3; k++) {
            if (fabsf(dd[k]) < 1e-9f) { if (oo[k] < bmin[k] || oo[k] > bmax[k]) { miss = 1; break; } continue; }
            float a = (bmin[k] - oo[k]) / dd[k], b = (bmax[k] - oo[k]) / dd[k];
            if (a > b) { float tt = a; a = b; b = tt; }
            if (a > t0) t0 = a; if (b < t1) t1 = b;
            if (t0 > t1) { miss = 1; break; }
        }
        if (miss) continue;
        float pe[3];
        int c[3], st[3], nn[3] = {g->nx, g->ny, g->nz};
        float tmx[3], tdl[3];
        for (int k = 0; k < 3; k++) {
            pe[k] = oo[k] + dd[k] * (t0 + 1e-5f);
            c[k] = (int)floorf((pe[k] - bmin[k]) / g->cs);
            if (c[k] < 0) c[k] = 0; if (c[k] >= nn[k]) c[k] = nn[k] - 1;
            if (dd[k] > 0) { st[k] = 1; tmx[k] = (bmin[k] + (c[k] + 1) * g->cs - oo[k]) / dd[k]; tdl[k] = g->cs / dd[k]; }
            else if (dd[k] < 0) { st[k] = -1; tmx[k] = (bmin[k] + c[k] * g->cs - oo[k]) / dd[k]; tdl[k] = -g->cs / dd[k]; }
            else { st[k] = 0; tmx[k] = 1e30f; tdl[k] = 1e30f; }
        }
        float r2 = g->r * g->r;
        for (;;) {
            long cc = ((long)c[1] * g->nz + c[2]) * g->nx + c[0];
            float tcell = fminf(tmx[0], fminf(tmx[1], tmx[2]));
            for (int q = g->cstart[cc]; q < g->cstart[cc + 1]; q++) {
                int i = g->cells[q];
                V3 ce = v3(g->P[3*i] + g->Vv[3*i] * tau, g->P[3*i+1] + g->Vv[3*i+1] * tau, g->P[3*i+2] + g->Vv[3*i+2] * tau);
                V3 oc = sub(o, ce);
                float b = dot(oc, d), cq = dot(oc, oc) - r2, disc = b * b - cq;
                if (disc < 0) continue;
                float s = sqrtf(disc), t = -b - s;
                if (t < tmin) t = -b + s;
                if (t > tmin && t < bt) { bt = t; best = gi; *mi = i; if (any) { *th = bt; return best; } }
            }
            if (bt <= tcell) break;
            int k = tmx[0] < tmx[1] ? (tmx[0] < tmx[2] ? 0 : 2) : (tmx[1] < tmx[2] ? 1 : 2);
            if (tmx[k] > t1) break;
            c[k] += st[k];
            if (c[k] < 0 || c[k] >= nn[k]) break;
            tmx[k] += tdl[k];
        }
    }
    *th = bt;
    return best;
}

// ---------------------------------------------------------------- studio environment (for reflections)
static V3 CAMX;   // camera position this frame (the light and the softboxes follow the camera)
static V3 env(V3 d) {
    V3 c;
    if (d.y < 0) c = mul(STUDIO, 0.32f + 0.1f * (1 + d.y));
    else c = mul(STUDIO, 0.55f + 0.35f * d.y);
    // softboxes: a big one above-front-left (the key), two tall strips at the sides
    V3 L = norm(LOFF);
    float k = dot(d, L);
    if (k > 0.93f) c = add(c, mul(LCOL, 2.2f * fminf(1.0f, (k - 0.93f) / 0.02f)));
    float sx1 = fabsf(d.x + 0.62f), sx2 = fabsf(d.x - 0.70f);
    if (d.y > -0.1f && d.y < 0.75f && d.z < 0.2f) {
        if (sx1 < 0.07f) c = add(c, v3(1.6f, 1.6f, 1.7f));
        if (sx2 < 0.05f) c = add(c, v3(0.9f, 0.9f, 1.0f));
    }
    return c;
}

static V3 light_pos(void) { return add(v3(CAMX.x, 0, 0), LOFF); }

// visibility of the key light from p (soft: one random point on the light sphere)
static float shadow(V3 p, Rng *rg, float tau) {
    V3 lp = light_pos();
    V3 j = v3(rnd(rg) - 0.5f, rnd(rg) - 0.5f, rnd(rg) - 0.5f);
    lp = add(lp, mul(j, 2 * LRAD));
    V3 d = sub(lp, p);
    float dist = sqrtf(dot(d, d));
    d = mul(d, 1.0f / dist);
    float th; int mi;
    if (trace_marbles(p, d, 1e-3f, dist, tau, &th, &mi, 1) >= 0) return 0.0f;
    // glass walls cast a faint shadow
    float vis = 1.0f;
    for (int gi = 0; gi < NG; gi++) {
        float ox = p.x - G[gi].cx, oz = p.z;
        float a = d.x * d.x + d.z * d.z, b = ox * d.x + oz * d.z, c = ox * ox + oz * oz - RO * RO;
        float disc = b * b - a * c;
        if (a < 1e-9f || disc < 0) continue;
        float s = sqrtf(disc), t0 = (-b - s) / a, t1 = (-b + s) / a;
        for (int q = 0; q < 2; q++) {
            float t = q ? t1 : t0;
            if (t <= 1e-3f || t > dist) continue;
            float y = p.y + d.y * t;
            if (y >= 0 && y <= HG) vis *= 0.86f;
        }
    }
    return vis;
}

// soft key shadow on the floor from each glass's filled column (a solid cylinder up to FILLH) and its walls
static float floor_shadow(V3 p, Rng *rg) {
    V3 lc = light_pos();
    float vis = 0;
    const int NS = 12;
    for (int s = 0; s < NS; s++) {
        float u = (s + rnd(rg)) / NS, ph = 6.2831853f * (s * 0.618034f + 0.1f * rnd(rg));
        float rr = LRAD * sqrtf(u);
        V3 lp = add(lc, v3(rr * cosf(ph), 0.3f * (rnd(rg) - 0.5f), rr * sinf(ph)));
        V3 d = sub(lp, p);
        float dist = sqrtf(dot(d, d));
        d = mul(d, 1.0f / dist);
        float v = 1.0f;
        for (int gi = 0; gi < NG && v > 0; gi++) {
            float ox = p.x - G[gi].cx, oz = p.z;
            float a = d.x * d.x + d.z * d.z, b = ox * d.x + oz * d.z;
            for (int w = 0; w < 2 && v > 0; w++) {
                float R = w ? RI * 0.985f : RO, c = ox * ox + oz * oz - R * R, disc = b * b - a * c;
                if (a < 1e-9f || disc < 0) continue;
                float sq = sqrtf(disc), t0 = (-b - sq) / a, t1 = (-b + sq) / a;
                if (w == 0) {
                    for (int q = 0; q < 2; q++) { float t = q ? t1 : t0; float y = p.y + d.y * t; if (t > 1e-3f && y >= 0 && y <= HG) v *= 0.86f; }
                } else if (FILLH[gi] > BASE) {
                    float y0 = p.y + d.y * fmaxf(t0, 0), y1 = p.y + d.y * t1;
                    if (t1 > 1e-3f && fminf(y0, y1) < FILLH[gi] && fmaxf(y0, y1) > BASE) v = 0;
                }
            }
        }
        vis += v;
    }
    return vis / NS;
}

static float ao_marble(V3 p, V3 n, Rng *rg, float r, float tau) {
    int hits = 0, N = 3;
    V3 a = fabsf(n.x) > 0.5f ? v3(0, 1, 0) : v3(1, 0, 0);
    V3 t = norm(cross(n, a)), b = cross(n, t);
    for (int s = 0; s < N; s++) {
        float u = (s + rnd(rg)) / N, ph = 6.2831853f * rnd(rg);
        float sr = sqrtf(u);
        V3 d = norm(add(add(mul(t, sr * cosf(ph)), mul(b, sr * sinf(ph))), mul(n, sqrtf(1 - u))));
        float th; int mi;
        if (trace_marbles(p, d, 1e-3f, 3.0f * r, tau, &th, &mi, 1) >= 0) hits++;
    }
    return 1.0f - 0.8f * hits / (float)N;
}

// ---------------------------------------------------------------- shading
// returns colour; *id identifies what was hit (for adaptive AA); *moving = a fast marble was hit
static V3 shade(V3 o, V3 d, float tau, Rng *rg, int *id, int *moving) {
    float tmar; int mi = -1;
    int gi = trace_marbles(o, d, 1e-4f, 1e9f, tau, &tmar, &mi, 0);
    float tfloor = d.y < 0 ? -o.y / d.y : 1e30f;
    float twall = d.z > 0 ? (WALLZ - o.z) / d.z : 1e30f;
    float topq = 1e30f;
    V3 col;
    *moving = 0;
    if (gi >= 0 && tmar < tfloor && tmar < twall) {
        Glass *g = &G[gi];
        topq = tmar;
        V3 ce = v3(g->P[3*mi] + g->Vv[3*mi] * tau, g->P[3*mi+1] + g->Vv[3*mi+1] * tau, g->P[3*mi+2] + g->Vv[3*mi+2] * tau);
        float sp2 = g->Vv[3*mi] * g->Vv[3*mi] + g->Vv[3*mi+1] * g->Vv[3*mi+1] + g->Vv[3*mi+2] * g->Vv[3*mi+2];
        *moving = sp2 * SHUTTER * SHUTTER > 0.09f * g->r * g->r;
        V3 p = add(o, mul(d, tmar));
        V3 n = norm(sub(p, ce));
        p = add(p, mul(n, 1e-3f * g->r));
        *id = gi * 100000 + mi + 1;
        V3 alb = PAL[(mi * 7 + gi * 3) % NPAL];   // pour order cycles the colours, so neighbours differ
        V3 L = norm(sub(light_pos(), p));
        int nsm = g->r > 0.15f ? 5 : (g->r > 0.08f ? 2 : 1);   // big marbles fill many pixels: smoother shading
        float sh = 0, ao = 0;
        for (int q = 0; q < nsm; q++) { sh += shadow(p, rg, tau); ao += ao_marble(p, n, rg, g->r, tau); }
        sh /= nsm; ao /= nsm;
        float ndl = fmaxf(0, dot(n, L));
        V3 v = mul(d, -1);
        float cosv = fmaxf(0, dot(n, v));
        float F = 0.04f + 0.96f * powf(1 - cosv, 5);
        V3 diff = vmul(alb, add(mul(LCOL, ndl * sh), mul(AMB, ao * (0.65f + 0.35f * n.y))));
        V3 hv = norm(add(L, v));
        float spec = powf(fmaxf(0, dot(n, hv)), 180.0f) * 6.0f * sh;
        V3 rd = sub(d, mul(n, 2 * dot(d, n)));
        V3 refl = mul(env(rd), F * (0.35f + 0.65f * ao));
        col = add(add(mul(diff, 1 - F), mul(LCOL, spec)), refl);
    } else if (tfloor < twall) {
        topq = tfloor;
        V3 p = add(o, mul(d, tfloor));
        *id = -1;
        V3 L = norm(sub(light_pos(), p));
        float sh = floor_shadow(p, rg);
        float ao = 1.0f;
        for (int q = 0; q < NG; q++) {           // contact shadow around each glass's foot
            float dx = p.x - G[q].cx, dz = p.z, rr = sqrtf(dx * dx + dz * dz);
            if (rr < RO + 0.35f) { float u = fmaxf(0, (rr - RO + 0.05f) / 0.4f); ao *= 0.55f + 0.45f * fminf(1, u); }
        }
        float back = fminf(1.0f, fmaxf(0.0f, (p.z - WALLZ + 6.0f) / 6.0f));   // floor darkens a little toward the wall
        V3 alb = mul(STUDIO, 0.95f - 0.15f * back);
        col = vmul(alb, add(mul(LCOL, fmaxf(0, L.y) * sh * 0.9f), mul(AMB, ao)));
    } else {
        topq = twall;
        V3 p = add(o, mul(d, twall));
        *id = -2;
        float hgt = fminf(1.0f, p.y / 9.0f);
        col = vmul(STUDIO, add(mul(AMB, 1.05f + 0.5f * hgt), mul(LCOL, 0.32f)));
    }
    // glass: clear sheets with Fresnel reflections, between the camera and what was hit
    V3 glassc = v3(0, 0, 0);
    float T = 1.0f;
    for (int q = 0; q < NG; q++) {
        if (fabsf(G[q].cx - o.x) > 9.0f) continue;
        float ts[8]; V3 ns[8]; int nh = 0;
        float ox = o.x - G[q].cx, oz = o.z;
        float a = d.x * d.x + d.z * d.z;
        for (int w = 0; w < 2; w++) {
            float R = w ? RI : RO, ylo = w ? BASE : 0.0f;
            float b = ox * d.x + oz * d.z, c = ox * ox + oz * oz - R * R, disc = b * b - a * c;
            if (a < 1e-9f || disc < 0) continue;
            float s = sqrtf(disc);
            for (int k = 0; k < 2; k++) {
                float t = (-b + (k ? s : -s)) / a;
                if (t <= 1e-4f || t >= topq) continue;
                float y = o.y + d.y * t;
                if (y < ylo || y > HG) continue;
                V3 pp = add(o, mul(d, t));
                ns[nh] = norm(v3(pp.x - G[q].cx, 0, pp.z));
                ts[nh++] = t;
            }
        }
        if (fabsf(d.y) > 1e-6f) {
            float t = (BASE - o.y) / d.y;           // top of the solid base
            if (t > 1e-4f && t < topq) { V3 pp = add(o, mul(d, t)); float rr = hypotf(pp.x - G[q].cx, pp.z); if (rr < RI) { ns[nh] = v3(0, 1, 0); ts[nh++] = t; } }
            t = (HG - o.y) / d.y;                   // the rim
            if (t > 1e-4f && t < topq) { V3 pp = add(o, mul(d, t)); float rr = hypotf(pp.x - G[q].cx, pp.z); if (rr >= RI && rr <= RO) { ns[nh] = v3(0, 1, 0); ts[nh++] = t; } }
        }
        for (int i = 0; i < nh; i++) for (int j = i + 1; j < nh; j++) if (ts[j] < ts[i]) { float tt = ts[i]; ts[i] = ts[j]; ts[j] = tt; V3 tn = ns[i]; ns[i] = ns[j]; ns[j] = tn; }
        for (int i = 0; i < nh; i++) {
            V3 n = ns[i];
            float cosv = fabsf(dot(d, n));
            float F = 0.05f + 0.95f * powf(1 - cosv, 5);
            if (n.y > 0.5f) F *= 1.6f;
            V3 nn = dot(d, n) > 0 ? mul(n, -1) : n;
            V3 rd = sub(d, mul(nn, 2 * dot(d, nn)));
            glassc = add(glassc, mul(env(rd), T * F));
            T *= (1 - F) * 0.985f;
            if (n.y > 0.5f && ts[i] > 0) T *= 0.96f;
        }
        // the solid base, seen through its side
        for (int i = 0; i < nh; i++) { V3 pp = add(o, mul(d, ts[i])); if (pp.y < BASE && fabsf(ns[i].y) < 0.5f) { T *= 0.93f; break; } }
    }
    return add(glassc, mul(col, T));
}

static float aces(float x) { x *= EXPO; float a = 2.51f, b = 0.03f, c = 2.43f, d = 0.59f, e = 0.14f; float y = (x * (a * x + b)) / (x * (c * x + d) + e); return y < 0 ? 0 : (y > 1 ? 1 : y); }
static unsigned char to8(float x, float dither) { x = aces(x); x = x <= 0.0031308f ? 12.92f * x : 1.055f * powf(x, 1 / 2.4f) - 0.055f; int v = (int)(x * 255 + dither); return v < 0 ? 0 : (v > 255 ? 255 : v); }

int main(int argc, char **argv) {
    if (argc < 5) { fprintf(stderr, "usage: render SCENE CAMFILE F0 F1 [SCALE]\n"); return 1; }
    load_scene(argv[1]);
    float scale = argc > 5 ? atof(argv[5]) : 1.0f;
    int w = (int)(W * scale), h = (int)(H * scale);
    FILE *cf = fopen(argv[2], "r");
    int ncam = 0; float (*cam)[6] = malloc(sizeof(float[6]) * 20000);
    while (fscanf(cf, "%f %f %f %f %f %f", &cam[ncam][0], &cam[ncam][1], &cam[ncam][2], &cam[ncam][3], &cam[ncam][4], &cam[ncam][5]) == 6) ncam++;
    fclose(cf);
    int F0 = atoi(argv[3]), F1 = atoi(argv[4]);
    unsigned char *img = malloc((size_t)w * h * 3);
    float th = tanf(FOVY / 2), asp = (float)w / h;
    for (int f = F0; f < F1 && f < ncam; f++) {
        V3 eye = v3(cam[f][0], cam[f][1], cam[f][2]), tgt = v3(cam[f][3], cam[f][4], cam[f][5]);
        CAMX = eye;
        setup_frame(f, eye.x);
        V3 fw = norm(sub(tgt, eye)), rt = norm(cross(v3(0, 1, 0), fw)), up = cross(fw, rt);
        // screen columns where moving marbles can be (projected at the glass plane z = 0, with a margin)
        // screen rectangle (per glass) where moving marbles can be, projected at the glass plane z = 0
        int rx0[16], rx1[16], ry0[16], ry1[16], nrect = 0;
        for (int gi = 0; gi < NG; gi++) {
            if (MOVX0[gi] > MOVX1[gi]) continue;
            float X[2] = {MOVX0[gi] - 0.25f, MOVX1[gi] + 0.25f}, Y[2] = {MOVY0[gi] - 0.25f, MOVY1[gi] + 0.25f};
            float zz[2] = {-RI, RI};
            int ax0 = w, ax1 = -1, ay0 = h, ay1 = -1;
            for (int a = 0; a < 2; a++) for (int b = 0; b < 2; b++) for (int c = 0; c < 2; c++) {
                V3 q = sub(v3(X[a], Y[b], zz[c]), eye);
                float cz = dot(q, fw);
                if (cz <= 0.1f) continue;
                float px = (dot(q, rt) / cz / (th * asp) + 1) * 0.5f * w, py = (1 - dot(q, up) / cz / th) * 0.5f * h;
                if (px < ax0) ax0 = (int)px; if (px > ax1) ax1 = (int)px + 1;
                if (py < ay0) ay0 = (int)py; if (py > ay1) ay1 = (int)py + 1;
            }
            rx0[nrect] = ax0; rx1[nrect] = ax1; ry0[nrect] = ay0; ry1[nrect] = ay1; nrect++;
        }
        #pragma omp parallel for schedule(dynamic, 4)
        for (int y = 0; y < h; y++) {
            Rng rg = {hash32((uint32_t)(y * 9781 + f * 6271 + 1))};
            for (int x = 0; x < w; x++) {
                V3 acc = v3(0, 0, 0);
                int ids[2], mv = 0, ns = 0, nstat = 0;
                for (int s = 0; s < 2; s++) {
                    float sx = (x + (s ? 0.75f : 0.25f) + 0.2f * (rnd(&rg) - 0.5f)) / w, sy = (y + (s ? 0.75f : 0.25f) + 0.2f * (rnd(&rg) - 0.5f)) / h;
                    V3 d = norm(add(fw, add(mul(rt, (2 * sx - 1) * th * asp), mul(up, (1 - 2 * sy) * th))));
                    float tau = (s ? 0.25f : -0.25f) * SHUTTER;
                    int m;
                    acc = add(acc, shade(eye, d, tau, &rg, &ids[s], &m));
                    mv |= m; ns++;
                    if (ids[s] > 0 && !m) nstat++;
                }
                int inr = 0;
                for (int q = 0; q < nrect; q++) if (x >= rx0[q] && x <= rx1[q] && y >= ry0[q] && y <= ry1[q]) inr = 1;
                if (nstat == 2 && !mv) inr = 0;     // the settled pile needs no motion blur samples
                if (ids[0] != ids[1] || mv || inr) {
                    int extra = (mv || inr) ? 8 : 3;
                    for (int s = 0; s < extra; s++) {
                        float sx = (x + rnd(&rg)) / w, sy = (y + rnd(&rg)) / h;
                        V3 d = norm(add(fw, add(mul(rt, (2 * sx - 1) * th * asp), mul(up, (1 - 2 * sy) * th))));
                        float tau = ((s + rnd(&rg)) / extra - 0.5f) * SHUTTER;
                        int id, m;
                        acc = add(acc, shade(eye, d, tau, &rg, &id, &m));
                        ns++;
                    }
                }
                acc = mul(acc, 1.0f / ns);
                float vx = (float)x / w - 0.5f, vy = (float)y / h - 0.45f;
                float vig = 1.0f - 0.55f * (vx * vx * 1.2f + vy * vy * 0.9f);
                acc = mul(acc, vig);
                unsigned char *o = img + ((size_t)y * w + x) * 3;
                float dth = rnd(&rg);
                o[0] = to8(acc.x, dth); o[1] = to8(acc.y, dth); o[2] = to8(acc.z, dth);
            }
        }
        fwrite(img, 1, (size_t)w * h * 3, stdout);
        fflush(stdout);
    }
    return 0;
}
