// loopworld: ray tracer for the "Where does it loop?" worlds (grown from ../marble-loop-path/loophop.c).
// One or two glossy or mirror marbles, tiles (box, disc, hexagon, rounded box, heart, star, flower or soap bubble, any
// rotation, optionally see-through or metal) that light up from the impact point or have their colour sucked out by it, a sky texture with procedural stars and an
// optional retro sun, an optional floor (black ice, neon grid, sand with caustics or open water), streak / dot / bubble /
// petal / droplet / glint / heart / butterfly / glow particles,
// bloom and ACES. Reads world.txt (name + numbers per line) and the frame records written by choreo.py; writes RGB24.
//   loopworld scenes.bin sky.bin world.txt W H SPP f0 f1 > frames.rgb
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
static inline float lum(v3 c) { return 0.3f * c.x + 0.59f * c.y + 0.11f * c.z; }

#define HDR_FLOATS 20
#define MAX_MARBLES 2
#define MARBLE_FLOATS 12
#define MAX_SLABS 200
#define SLAB_FLOATS 28
#define MAX_PART 2600
#define PART_FLOATS 12
#define REC_FLOATS (HDR_FLOATS + MAX_MARBLES * MARBLE_FLOATS + MAX_SLABS * SLAB_FLOATS + MAX_PART * PART_FLOATS)

typedef struct { v3 c; float hx, hy, hz; v3 X, Y, Z; v3 col; float mode, fill, flash, ix, iy, lum, clear, p1, metal; int shape; float br; } Slab;
typedef struct { v3 c; float r; v3 a, b; float fill, mirror; } Marble;

// ---------------- world parameters ----------------
static v3 C_UNLIT = {0.006f, 0.005f, 0.018f}, C_EDGE = {0.4f, 0.33f, 1.0f};
static v3 KEY = {1.55f, 1.42f, 1.30f}, AMB_TOP = {0.075f, 0.055f, 0.16f}, AMB_BOT = {0.035f, 0.02f, 0.06f};
static float BASE_GLOW = 0.34f, EXPOSURE = 1.05f, STAR_GAIN = 1.0f, FOG_START = 70, FOG_SCALE = 95, FOG_MAX = 0.92f;
static float OPACITY = 1.0f, LIT_ALB = 0.32f, EDGE_GAIN = 0.8f, EDGE_W = 0.045f, BLOOM = 0.42f, BLOOM_T = 0.75f, VIG = 0.55f, AMB_REFL = 1.0f, LIT_SOLID = 0.85f;
static float FLOOR = 0, FLOOR_Z = -8, GRID = 6, NOISE_L = 100, PHASE = 0;       // floor kind, height, grid step, y period
static v3 FLOOR_COL = {0.01f, 0.02f, 0.03f}, FLOOR_LINE = {1, 0.1f, 0.8f}, FLOOR_FOG = {0.02f, 0.05f, 0.07f};
static float SUN = 0, SUN_EL = 0.17f, SUN_R = 0.17f;
static v3 SUN_A = {1.0f, 0.75f, 0.12f}, SUN_B = {1.0f, 0.05f, 0.45f};
static float GLOW_K = 7.5f, WAVE = 1, FLOOR_F = 0.12f, VEIN = 0, FILM = 1, FLOOR_FAR = 0;
static float BEFORE = 0, AFTER = 0, FROST = 0, BEVEL = 0.11f;                   // tile materials: BEFORE 1 coal, 2 wood, 3 stone, 4 porcelain; AFTER 1 diamond, 2 paint, 3 ice, 4 jelly, 5 fruit, 6 glass, 7 lava, 8 gone
static float MIRROR = 0;                                                       // how strongly streaks and glows show in the water

static void load_world(const char *path) {
    struct { const char *n; float *p; int k; } T[] = {
        {"C_UNLIT", &C_UNLIT.x, 3}, {"C_EDGE", &C_EDGE.x, 3}, {"KEY", &KEY.x, 3}, {"AMB_TOP", &AMB_TOP.x, 3}, {"AMB_BOT", &AMB_BOT.x, 3},
        {"BASE_GLOW", &BASE_GLOW, 1}, {"EXPOSURE", &EXPOSURE, 1}, {"STAR_GAIN", &STAR_GAIN, 1}, {"FOG_START", &FOG_START, 1},
        {"FOG_SCALE", &FOG_SCALE, 1}, {"FOG_MAX", &FOG_MAX, 1}, {"OPACITY", &OPACITY, 1}, {"LIT_ALB", &LIT_ALB, 1}, {"EDGE_GAIN", &EDGE_GAIN, 1},
        {"EDGE_W", &EDGE_W, 1}, {"BLOOM", &BLOOM, 1}, {"BLOOM_T", &BLOOM_T, 1}, {"VIG", &VIG, 1}, {"AMB_REFL", &AMB_REFL, 1}, {"FLOOR", &FLOOR, 1},
        {"FLOOR_Z", &FLOOR_Z, 1}, {"GRID", &GRID, 1}, {"NOISE_L", &NOISE_L, 1}, {"FLOOR_COL", &FLOOR_COL.x, 3}, {"FLOOR_LINE", &FLOOR_LINE.x, 3}, {"FLOOR_FOG", &FLOOR_FOG.x, 3},
        {"SUN", &SUN, 1}, {"SUN_EL", &SUN_EL, 1}, {"SUN_R", &SUN_R, 1}, {"SUN_A", &SUN_A.x, 3}, {"SUN_B", &SUN_B.x, 3}, {"GLOW_K", &GLOW_K, 1}, {"LIT_SOLID", &LIT_SOLID, 1},
        {"WAVE", &WAVE, 1}, {"FLOOR_F", &FLOOR_F, 1}, {"VEIN", &VEIN, 1}, {"FILM", &FILM, 1}, {"FLOOR_FAR", &FLOOR_FAR, 1},
        {"BEFORE", &BEFORE, 1}, {"AFTER", &AFTER, 1}, {"FROST", &FROST, 1}, {"MIRROR", &MIRROR, 1}, {"BEVEL", &BEVEL, 1}};
    FILE *f = fopen(path, "r"); char name[64]; float a, b, c; char line[256];
    while (f && fgets(line, sizeof line, f)) {
        a = b = c = 0;
        int k = sscanf(line, "%63s %f %f %f", name, &a, &b, &c), ok = 0;
        if (k < 2) continue;
        for (size_t i = 0; i < sizeof T / sizeof *T; i++)
            if (!strcmp(name, T[i].n)) { T[i].p[0] = a; if (T[i].k == 3) { T[i].p[1] = b; T[i].p[2] = c; } ok = 1; }
        if (!ok) { fprintf(stderr, "unknown world setting %s\n", name); exit(4); }
    }
    if (f) fclose(f);
}

static int W, H, SPP;
static int SW, SH;
static float *sky;

// frame state
static v3 cam, cf, cr, cu; static float tanfov, pixang;
static v3 Ld;
static Marble mb[MAX_MARBLES]; static int nm;
static Slab sl[MAX_SLABS]; static int ns;
static int lit[MAX_SLABS], nlit;                         // tiles that give off light
static __thread const uint8_t *mlist; static __thread int mn = -1;   // tiles that can show in the floor at this pixel
static __thread int fc_ok; static __thread float fc[3];  // floor pattern of this pixel, worked out once for all its samples
static float stk[MAX_PART * PART_FLOATS]; static int nst;

// ---------------- noise, sky ----------------
static inline uint32_t hash2(int a, int b, int c) {
    uint32_t h = (uint32_t)a * 0x8da6b343u ^ (uint32_t)b * 0xd8163841u ^ (uint32_t)c * 0xcb1ab31fu;
    h ^= h >> 13; h *= 0x5bd1e995u; h ^= h >> 15; return h;
}
static inline float u01(uint32_t h) { return (h & 0xffffff) / 16777216.0f; }

// value noise, periodic in y (py cells) and z (pz cells)
static float pnoise(float x, float y, float z, int py, int pz, int seed) {
    float fx = floorf(x), fy = floorf(y), fz = floorf(z);
    int ix = (int)fx, iy = (int)fy, iz = (int)fz;
    float u = x - fx, v = y - fy, w = z - fz;
    u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w);
    float r = 0;
    for (int k = 0; k < 2; k++) for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) {
        int yy = ((iy + j) % py + py) % py, zz = ((iz + k) % pz + pz) % pz;
        r += u01(hash2(ix + i, yy * 131 + zz, seed)) * (i ? u : 1 - u) * (j ? v : 1 - v) * (k ? w : 1 - w);
    }
    return r;
}

// the same noise with its x and y slopes
static float pnoise_d(float x, float y, int py, int seed, float *gx, float *gy) {
    float fx = floorf(x), fy = floorf(y), u0 = x - fx, v0 = y - fy;
    int ix = (int)fx, y0 = (((int)fy) % py + py) % py, y1 = (y0 + 1) % py;
    float u = u0 * u0 * (3 - 2 * u0), v = v0 * v0 * (3 - 2 * v0), du = 6 * u0 * (1 - u0), dv = 6 * v0 * (1 - v0);
    float a = u01(hash2(ix, y0 * 131, seed)), b = u01(hash2(ix + 1, y0 * 131, seed)), c = u01(hash2(ix, y1 * 131, seed)), d = u01(hash2(ix + 1, y1 * 131, seed));
    *gx = du * ((b - a) * (1 - v) + (d - c) * v); *gy = dv * ((c - a) * (1 - u) + (d - b) * u);
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v;
}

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
            float du = gu - su, dv = gv - sv, r2 = du * du + dv * dv;
            if (r2 > 0.12f) continue;
            float b = powf(u01(hash2(h3, 1, 2)), 5.0f) * 9.0f + 0.15f;
            float sz = 0.055f + 0.05f * u01(hash2(h3, 9, 9));
            float g = expf(-r2 / (sz * sz)) * b, tint = u01(hash2(h2, 5, 6));
            v3 col = tint < 0.33f ? V(0.75f, 0.85f, 1.0f) : (tint < 0.66f ? V(1.0f, 0.86f, 0.95f) : V(1, 1, 1));
            out = add(out, mul(col, g));
        }
    return out;
}

static v3 sky_dir(v3 d) {
    float az = atan2f(d.x, d.y), pol = acosf(clampf(d.z, -1, 1));
    float x = (az / (2 * (float)M_PI) + 0.5f) * SW - 0.5f, y = pol / (float)M_PI * SH - 0.5f;
    int x0 = (int)floorf(x), y0 = (int)floorf(y);
    float fx = x - x0, fy = y - y0;
    v3 acc = V(0, 0, 0); float sv = 0;
    for (int j = 0; j < 2; j++)
        for (int i = 0; i < 2; i++) {
            int xx = ((x0 + i) % SW + SW) % SW, yy = clampf(y0 + j, 0, SH - 1);
            float w = (i ? fx : 1 - fx) * (j ? fy : 1 - fy);
            float *p = sky + 4 * ((size_t)yy * SW + xx);
            acc = add(acc, V(p[0] * w, p[1] * w, p[2] * w)); sv += p[3] * w;
        }
    float el = (float)M_PI / 2 - pol;
    if (SUN > 0) {
        float dx = az, dy = el - SUN_EL, r = sqrtf(dx * dx + dy * dy), aa = pixang * 1.2f;
        float in = 1 - smoothstep(SUN_R - aa, SUN_R + aa, r);
        if (in > 0) {
            float h = clampf((dy + SUN_R) / (2 * SUN_R), 0, 1);           // 0 bottom .. 1 top
            v3 c = mul(mix3(SUN_B, SUN_A, smoothstep(0.10f, 0.85f, h)), 1.0f);
            float cut = 0;
            for (int i = 0; i < 7; i++) {                                 // stripes, thicker toward the bottom
                float yc = 0.56f - 0.085f * i, hw = 0.006f + 0.0042f * i;
                cut = fmaxf(cut, 1 - smoothstep(hw, hw + aa / (2 * SUN_R), fabsf(h - yc)));
            }
            acc = mix3(acc, c, in * (1 - cut)); sv *= 1 - in;
        }
        acc = add(acc, mul(SUN_B, 0.20f * expf(-fmaxf(0, r - SUN_R) / 0.13f) * (1 - in)));
    }
    if (STAR_GAIN > 0 && sv > 0.01f) acc = add(acc, mul(stars(d), STAR_GAIN * sv));
    return acc;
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

static const float HEXN[3][2] = {{0, 1}, {0.8660254f, 0.5f}, {-0.8660254f, 0.5f}};

// outlines of the soft shapes as signed distances: 3 heart, 4 star, 5 flower (p1 0 bud .. 1 open), 7 rounded box
static float heart2(float x, float y) {
    x = fabsf(x);
    if (y + x > 1) return sqrtf((x - .25f) * (x - .25f) + (y - .75f) * (y - .75f)) - 0.35355339f;
    float m = 0.5f * fmaxf(x + y, 0), a = x * x + (y - 1) * (y - 1), b = (x - m) * (x - m) + (y - m) * (y - m);
    return sqrtf(fminf(a, b)) * (x > y ? 1.f : -1.f);
}
static inline float petal(float th, float R, float open) { return R * (0.66f + open * (0.10f + 0.40f * powf(fabsf(cosf(2.5f * th)), 0.55f))); }
static float outline(const Slab *s, float x, float y) {
    float R = s->hx;
    if (s->shape == 3) { float k = R / 0.60f; return heart2(x / k, y / k + 0.56f) * k; }
    if (s->shape == 4) {
        const float kx = 0.809016994f, ky = -0.587785252f, r = R * 0.98f, rf = 0.56f; float d;
        x = fabsf(x);
        d = 2 * fmaxf(kx * x + ky * y, 0); x -= d * kx; y -= d * ky;
        d = 2 * fmaxf(-kx * x + ky * y, 0); x += d * kx; y -= d * ky;
        x = fabsf(x); y -= r;
        float bx = rf * -ky, by = rf * kx - 1, h = clampf((x * bx + y * by) / (bx * bx + by * by), 0, r);
        float ex = x - bx * h, ey = y - by * h;
        return sqrtf(ex * ex + ey * ey) * (y * bx - x * by > 0 ? 1.f : -1.f) - R * 0.13f;
    }
    if (s->shape == 5) return (sqrtf(x * x + y * y) - petal(atan2f(x, y), R, s->p1)) * 0.62f;
    const float cr_ = 0.42f;
    float qx = fabsf(x) - s->hx + cr_, qy = fabsf(y) - s->hy + cr_, ax = fmaxf(qx, 0), ay = fmaxf(qy, 0);
    return fminf(fmaxf(qx, qy), 0) + sqrtf(ax * ax + ay * ay) - cr_;
}
// the outline pulled up into a slab with round edges, found by stepping along the ray
static int hit_soft(v3 ol, v3 dl, const Slab *s, float tmax, float *tout, v3 *nl, v3 *pl) {
    float rr = fminf(0.17f, s->hz * 0.7f), Rb = s->br, t0 = 1e-3f, t1 = tmax;
    float iz = 1.0f / (fabsf(dl.z) > 1e-6f ? dl.z : 1e-6f), a = (-s->hz - ol.z) * iz, b = (s->hz - ol.z) * iz;
    if (a > b) { float q = a; a = b; b = q; }
    t0 = fmaxf(t0, a); t1 = fminf(t1, b);
    float A = dl.x * dl.x + dl.y * dl.y, B = ol.x * dl.x + ol.y * dl.y, C = ol.x * ol.x + ol.y * ol.y - Rb * Rb;
    if (A > 1e-9f) { float D = B * B - A * C; if (D < 0) return 0; D = sqrtf(D); t0 = fmaxf(t0, (-B - D) / A); t1 = fminf(t1, (-B + D) / A); }
    if (t0 >= t1) return 0;
    float t = t0;
    for (int i = 0; i < 56 && t < t1; i++) {
        v3 p = add(ol, mul(dl, t));
        float d2 = outline(s, p.x, p.y) + rr, dz = fabsf(p.z) - s->hz + rr, ax = fmaxf(d2, 0), az = fmaxf(dz, 0);
        float d = fminf(fmaxf(d2, dz), 0) + sqrtf(ax * ax + az * az) - rr;
        if (t < 0.12f && d < 0.010f) {                       // just left this tile (a mirror or see-through ray), or started inside
            if (d < -0.03f) return 0;
            t += 0.012f; continue;
        }
        if (d < 0.004f) {
            const float h = 0.012f;
            float gx = outline(s, p.x + h, p.y) - outline(s, p.x - h, p.y), gy = outline(s, p.x, p.y + h) - outline(s, p.x, p.y - h), g = sqrtf(gx * gx + gy * gy) + 1e-9f;
            float wx = ax + (dz < d2 && ax == 0 ? 1e-3f : 0), wz = az + 1e-4f;
            *nl = norm(V(gx / g * wx, gy / g * wx, (p.z > 0 ? 1 : -1) * wz)); *pl = p; *tout = t;
            return 1;
        }
        t += fmaxf(d, 0.004f);
    }
    return 0;
}

// shape 8: one piece of a broken bar. The bar is cut into the cells of 12 points; this piece is the cell of point p1 (tile number in clear)
#define SHARDS 12
static inline void shard_site(const Slab *s, int j, float *x, float *y) {
    int id = (int)(s->clear + 0.5f);
    *x = (-1 + (j % 4 + 0.5f + 0.75f * (u01(hash2(id, j, 77)) - 0.5f)) / 2.0f) * s->hx;
    *y = (-1 + 2 * (j / 4 + 0.5f + 0.75f * (u01(hash2(id, j, 78)) - 0.5f)) / 3.0f) * s->hy;
}
static int hit_shard(v3 ol, v3 dl, const Slab *s, float tmax, float *tout, v3 *nl, v3 *pl) {
    float t0 = -1e30f, t1 = 1e30f; v3 n = V(0, 0, 0), o = V(ol.x + s->ix, ol.y + s->iy, ol.z);
    #define CUT(nx_, ny_, nz_, dd) { float on = o.x * (nx_) + o.y * (ny_) + o.z * (nz_) - (dd), dn = dl.x * (nx_) + dl.y * (ny_) + dl.z * (nz_); \
        if (fabsf(dn) < 1e-9f) { if (on > 0) return 0; } else { float t_ = -on / dn; if (dn < 0) { if (t_ > t0) { t0 = t_; n = V(nx_, ny_, nz_); } } else if (t_ < t1) t1 = t_; } }
    CUT(0, 0, 1, s->hz) CUT(0, 0, -1, s->hz) CUT(1, 0, 0, s->hx) CUT(-1, 0, 0, s->hx) CUT(0, 1, 0, s->hy) CUT(0, -1, 0, s->hy)
    int me = (int)(s->p1 + 0.5f);
    for (int j = 0; j < SHARDS; j++) {
        if (j == me) continue;
        float x, y; shard_site(s, j, &x, &y);
        float dx = x - s->ix, dy = y - s->iy, l = 1 / sqrtf(dx * dx + dy * dy); dx *= l; dy *= l;
        CUT(dx, dy, 0, dx * 0.5f * (x + s->ix) + dy * 0.5f * (y + s->iy) - 0.008f)
        if (t0 > t1) return 0;
    }
    if (t0 > t1 || t0 < 1e-3f || t0 >= tmax) return 0;
    *tout = t0; *nl = n; *pl = V(ol.x + dl.x * t0, ol.y + dl.y * t0, ol.z + dl.z * t0);
    return 1;
}

// shape 0 box (hx, hy), 1 disc (radius hx), 2 hexagon (apothem hx, a flat side toward the camera), 6 soap bubble (radius hx)
static inline int hit_slab(v3 o, v3 d, const Slab *s, float tmax, float *tout, v3 *nl, v3 *pl) {
    v3 q = sub(o, s->c);
    float b = dot(q, d), cc = dot(q, q) - s->br * s->br;
    if (cc > 0 && (b > 0 || b * b - cc < 0)) return 0;
    v3 ol = V(dot(q, s->X), dot(q, s->Y), dot(q, s->Z)), dl = V(dot(d, s->X), dot(d, s->Y), dot(d, s->Z));
    if (s->shape == 6) {
        float r = s->hx, bb = dot(ol, dl), c2 = dot(ol, ol) - r * r, D = bb * bb - c2;
        if (D < 0) return 0;
        float t = -bb - sqrtf(D);
        if (t < 1e-3f || t >= tmax) return 0;
        *tout = t; *pl = add(ol, mul(dl, t)); *nl = mul(*pl, 1.0f / r);
        return 1;
    }
    if (s->shape == 8) return hit_shard(ol, dl, s, tmax, tout, nl, pl);
    if (s->shape >= 3) return hit_soft(ol, dl, s, tmax, tout, nl, pl);
    float t0 = -1e30f, t1 = 1e30f; v3 n = V(0, 0, 0);
    #define PLANE(on, dn, hh, nv) { float dd_ = fabsf(dn) > 1e-9f ? (dn) : 1e-9f, inv = 1.0f / dd_; \
        float a_ = (-(hh) - (on)) * inv, c_ = ((hh) - (on)) * inv; if (a_ > c_) { float tm = a_; a_ = c_; c_ = tm; } \
        if (a_ > t0) { t0 = a_; n = dd_ > 0 ? mul(nv, -1) : nv; } if (c_ < t1) t1 = c_; }
    PLANE(ol.z, dl.z, s->hz, V(0, 0, 1))
    if (s->shape == 0) {
        PLANE(ol.x, dl.x, s->hx, V(1, 0, 0))
        PLANE(ol.y, dl.y, s->hy, V(0, 1, 0))
    } else if (s->shape == 2) {
        for (int i = 0; i < 3; i++)
            PLANE(ol.x * HEXN[i][0] + ol.y * HEXN[i][1], dl.x * HEXN[i][0] + dl.y * HEXN[i][1], s->hx, V(HEXN[i][0], HEXN[i][1], 0))
    } else {
        float A = dl.x * dl.x + dl.y * dl.y, B = ol.x * dl.x + ol.y * dl.y, C = ol.x * ol.x + ol.y * ol.y - s->hx * s->hx;
        if (A < 1e-9f) { if (C > 0) return 0; }
        else {
            float disc = B * B - A * C;
            if (disc < 0) return 0;
            float sq = sqrtf(disc), a = (-B - sq) / A, c = (-B + sq) / A;
            if (a > t0) { t0 = a; n = norm(V(ol.x + dl.x * a, ol.y + dl.y * a, 0)); }
            if (c < t1) t1 = c;
        }
    }
    if (t0 > t1 || t0 < 1e-3f || t0 >= tmax) return 0;
    *tout = t0; *nl = n; *pl = add(ol, mul(dl, t0));
    return 1;
}

static Hit trace(v3 o, v3 d, const uint8_t *list, int nl_) {
    Hit h; h.t = 1e30f; h.type = 0; h.idx = -1;
    for (int i = 0; i < nm; i++) {
        float t = hit_sphere(o, d, mb[i].c, mb[i].r);
        if (t < h.t) { h.t = t; h.type = 1; h.idx = i; }
    }
    int n = list ? nl_ : ns;
    for (int j = 0; j < n; j++) {
        int i = list ? list[j] : j;
        float t; v3 nl, pl;
        if (hit_slab(o, d, &sl[i], h.t, &t, &nl, &pl)) { h.t = t; h.type = 2; h.idx = i; h.nl = nl; h.pl = pl; }
    }
    if (FLOOR > 0 && d.z < -1e-5f) {
        float t = (FLOOR_Z - o.z) / d.z;
        if (t > 1e-3f && t < h.t) { h.t = t; h.type = 3; h.n = V(0, 0, 1); }
    }
    if (h.type) h.p = add(o, mul(d, h.t));
    if (h.type == 1) h.n = mul(sub(h.p, mb[h.idx].c), 1.0f / mb[h.idx].r);
    if (h.type == 2) {
        const Slab *s = &sl[h.idx];
        h.n = add(add(mul(s->X, h.nl.x), mul(s->Y, h.nl.y)), mul(s->Z, h.nl.z));
    }
    return h;
}

// ---------------- shading ----------------
static float marble_shadow(v3 p) {
    float s = 1;
    for (int i = 0; i < nm; i++) {
        v3 v = sub(mb[i].c, p);
        float pr = dot(v, Ld), r = mb[i].r;
        if (pr <= 0) continue;
        v3 perp = sub(v, mul(Ld, pr));
        float dist = sqrtf(dot(perp, perp)), w = r * 0.18f + pr * 0.09f;
        s *= smoothstep(r - w, r + w, dist);
    }
    return s;
}

static float marble_ao(v3 p) {
    float s = 1;
    for (int i = 0; i < nm; i++) {
        float h = mb[i].c.z - p.z, r = mb[i].r;
        if (h < 0) continue;
        float dx = mb[i].c.x - p.x, dy = mb[i].c.y - p.y, spread = r * r * (0.55f + 0.35f * h);
        s *= 1 - 0.78f * expf(-(dx * dx + dy * dy) / spread) * expf(-fmaxf(0, h - r) / 2.2f);
    }
    return s;
}

static v3 shade(v3 o, v3 d, int depth, float *zout, const uint8_t *list, int nl_, int *id);

static v3 tile_glow_on(v3 p, v3 n, float far2) {
    v3 acc = V(0, 0, 0);
    for (int j = 0; j < nlit; j++) {
        const Slab *s = &sl[lit[j]];
        v3 l = sub(add(s->c, mul(s->Z, s->hz)), p);
        float d2 = dot(l, l);
        if (d2 > far2) continue;
        float nd = dot(n, mul(l, 1.0f / sqrtf(d2)));
        if (nd <= 0) continue;
        acc = add(acc, mul(s->col, s->lum * nd * GLOW_K / (d2 + 2.0f) * (1 - d2 / far2)));
    }
    return acc;
}

// a soap bubble: tinted film with rainbow bands, bright rim, see-through; p1 is how far it has popped
static v3 shade_bubble(Hit *h, v3 d, int depth) {
    const Slab *s = &sl[h->idx];
    v3 n = h->n; float z, c = fmaxf(0, -dot(d, n)), rim = powf(1 - c, 2.2f), keep = 1 - s->p1;
    v3 back = depth < 4 ? shade(add(h->p, mul(d, 2e-3f)), d, depth + 1, &z, 0, 0, 0) : sky_dir(d);
    float th = 1.1f + 0.9f * n.z + 0.35f * sinf(5 * n.x + 3 * n.z + s->ix) + 0.25f * sinf(7 * n.y - 4 * n.x) + 1.6f * rim;
    v3 film = V(0.5f + 0.5f * cosf(6.2832f * th), 0.5f + 0.5f * cosf(6.2832f * (th * 1.15f + 0.33f)), 0.5f + 0.5f * cosf(6.2832f * (th * 1.3f + 0.67f)));
    v3 tint = mix3(s->col, film, (0.12f + 0.38f * rim) * FILM);
    float a = (0.42f + 0.50f * rim) * keep;
    v3 col = add(mul(back, 1 - a), mul(tint, a * (0.80f + s->flash)));
    v3 hv = norm(sub(Ld, d)); float nh = fmaxf(0, dot(n, hv));
    col = add(col, mul(V(1, 1, 1), keep * (powf(nh, 260) * 5.0f + powf(nh, 40) * 0.35f)));
    v3 m = V(-n.x, -n.y, -n.z); nh = fmaxf(0, dot(m, hv));   // the glint on the far inside wall
    v3 r = sub(d, mul(n, 2 * dot(d, n)));
    col = add(col, mul(sky_dir(norm(r)), keep * (0.04f + 0.55f * powf(1 - c, 4))));
    float e = expf(-c * c / 0.012f);
    return add(col, mul(mix3(V(1, 1, 1), film, 0.35f), e * 0.75f * keep));
}

// ---------------- tile materials that change when the marble lands ----------------
// nearest random point of a grid: returns its id and how far the border with its neighbour is
static uint32_t cells(float x, float y, int seed, float *border) {
    int ix = (int)floorf(x), iy = (int)floorf(y); float d1 = 1e9f, d2 = 1e9f; uint32_t id = 0;
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
        uint32_t q = hash2(ix + i, iy + j, seed); float a = ix + i + 0.1f + 0.8f * u01(q) - x, b = iy + j + 0.1f + 0.8f * u01(hash2(q, 5, 7)) - y, d = a * a + b * b;
        if (d < d1) { d2 = d1; d1 = d; id = q; } else if (d < d2) d2 = d;
    }
    *border = sqrtf(d2) - sqrtf(d1);
    return id;
}
static float ridge(float x, float y, float w, int seed) { return expf(-fabsf(pnoise(x, y, 0.5f, 512, 4, seed) - 0.5f) / w); }

// a cut of fruit: colour of the flesh at x, y on the face; *seed 0..1 where a pip sits, *wet how much light comes through it
static v3 fruit(int kind, float x, float y, float hx, float hy, int id, float *seed, float *wet) {
    float qx = x / hx, qy = y / hy, r = powf(powf(fabsf(qx), 3.4f) + powf(fabsf(qy), 3.4f), 1 / 3.4f), an = atan2f(qy, qx) / (2 * (float)M_PI) + 0.5f;
    float cx = cosf(2 * (float)M_PI * an), sx = sinf(2 * (float)M_PI * an), n1 = pnoise(x * 3 + 40, y * 3 + 40 + id * 3, 0.5f, 512, 4, 181);
    *seed = 0; *wet = 0.5f;
    if (kind == 1 || kind == 4 || kind == 5) {               // orange, lemon, grapefruit: zest, pith, ten segments
        static const v3 F[3] = {{1.0f, 0.30f, 0.006f}, {1.0f, 0.72f, 0.03f}, {0.95f, 0.10f, 0.075f}}, Z[3] = {{1.0f, 0.26f, 0.004f}, {1.0f, 0.68f, 0.012f}, {1.0f, 0.36f, 0.03f}};
        int c = kind == 1 ? 0 : kind - 3; v3 pith = V(1.0f, 0.90f, 0.70f);
        float sg = an * 10 + 0.12f * sinf(id * 2.1f), f = sg - floorf(sg), m = fminf(f, 1 - f) * 0.628f * r * hy * 1.25f;
        float ves = pnoise(r * 5.5f + 3 * cx + 9, cx * 15 + 40, sx * 15 + 40, 512, 512, 182), v2 = pnoise(r * 13 + 9, cx * 34 + 60, sx * 34 + 60, 512, 512, 183);
        v3 fl = mul(F[c], 0.62f + 0.55f * ves + 0.30f * (v2 - 0.5f)); fl = add(fl, mul(V(1, 0.85f, 0.6f), 0.10f * smoothstep(0.70f, 0.95f, v2)));
        float mem = 1 - smoothstep(0.016f, 0.050f, m), corner = smoothstep(0.76f, 0.83f, r - 0.05f * (1 - smoothstep(0, 0.14f, fminf(f, 1 - f))) + 0.06f * (1 - smoothstep(0.0f, 0.22f, fminf(f, 1 - f))));
        fl = mix3(fl, mul(pith, 0.94f), fmaxf(fmaxf(mem * 0.92f, corner), 1 - smoothstep(0.08f, 0.13f, r)));
        *wet = 0.75f * (1 - fmaxf(corner, mem));
        return mix3(fl, Z[c], smoothstep(0.915f, 0.945f, r));
    }
    if (kind == 0) {                                         // watermelon
        v3 fl = mul(mix3(V(0.95f, 0.030f, 0.045f), V(1.0f, 0.13f, 0.11f), n1), 0.88f + 0.24f * pnoise(x * 11 + 40, y * 11 + 40, 0.5f, 512, 4, 184));
        for (int ring = 0; ring < 2; ring++) {
            float R = ring ? 0.68f : 0.40f, k = ring ? 13 : 8, a = an * k + 0.4f * ring + id * 0.37f, ia = floorf(a), jr = R + 0.10f * (u01(hash2((int)ia, ring, id)) - 0.5f), da = (a - ia - 0.5f - 0.3f * (u01(hash2((int)ia, ring + 5, id)) - 0.5f)) / k * 6.283f * R * 1.55f, dr = (r - jr) * 1.5f;
            float w = 0.055f * (1 - 0.45f * clampf(-dr / 0.10f, -1, 1)); float q = da * da / (w * w) + dr * dr / 0.0110f;
            *seed = fmaxf(*seed, 1 - smoothstep(0.75f, 1.05f, q));
        }
        fl = mix3(fl, V(1.0f, 0.80f, 0.66f), smoothstep(0.80f, 0.875f, r)); fl = mix3(fl, V(0.62f, 0.86f, 0.36f), smoothstep(0.87f, 0.915f, r));
        *wet = 0.6f * (1 - smoothstep(0.80f, 0.87f, r));
        return mix3(fl, V(0.030f, 0.23f, 0.035f), smoothstep(0.935f, 0.955f, r));
    }
    if (kind == 2) {                                         // kiwi
        float ray = pnoise(cx * 17 + 40, sx * 17 + 40, 0.5f, 512, 4, 185), ed = 0.27f + 0.05f * ray;
        v3 fl = mix3(V(0.44f, 0.80f, 0.055f), V(0.13f, 0.47f, 0.012f), smoothstep(0.35f, 0.90f, r)); fl = mix3(fl, V(0.70f, 0.95f, 0.30f), 0.50f * smoothstep(0.52f, 0.80f, ray) * (1 - smoothstep(0.7f, 0.9f, r)));
        fl = mix3(V(0.93f, 0.95f, 0.66f), fl, smoothstep(ed - 0.05f, ed + 0.06f, r));
        for (int ring = 0; ring < 2; ring++) {
            float k = 26, a = an * k + 0.5f * ring, ia = floorf(a), jr = 0.42f + 0.10f * ring + 0.05f * (u01(hash2((int)ia, ring, id + 3)) - 0.5f), da = (a - ia - 0.5f) / k * 6.283f * jr * 1.6f, dr = (r - jr) * 1.5f, q = da * da / 0.0011f + dr * dr / 0.0042f;
            *seed = fmaxf(*seed, 1 - smoothstep(0.7f, 1.05f, q));
        }
        *wet = 0.7f;
        return mix3(fl, V(0.20f, 0.095f, 0.028f), smoothstep(0.945f, 0.965f, r));
    }
    v3 fl = mix3(V(0.70f, 0.010f, 0.19f), V(0.95f, 0.035f, 0.34f), n1);   // red dragon fruit: tiny pips everywhere
    for (int o = 0; o < 2; o++) { float g = o ? 9.5f : 7.0f, u = (x + 40 + 0.31f * o) * g, v = (y + 40) * g; int iu = (int)floorf(u), iv = (int)floorf(v); uint32_t q = hash2(iu, iv, id + 191 + o);
        if (u01(q) < 0.55f) { float du = u - iu - 0.3f - 0.4f * u01(hash2(q, 1, 1)), dv = v - iv - 0.3f - 0.4f * u01(hash2(q, 2, 1)); *seed = fmaxf(*seed, 1 - smoothstep(0.028f, 0.055f, du * du + dv * dv)); } }
    *seed *= 1 - smoothstep(0.84f, 0.88f, r); *wet = 0.6f;
    fl = mix3(fl, V(1.0f, 0.62f, 0.78f), smoothstep(0.86f, 0.89f, r) * 0.6f);
    return mix3(fl, V(0.98f, 0.055f, 0.33f), smoothstep(0.91f, 0.93f, r));
}
static v3 fruit_rind(int kind, float u, float v, float *rough) {
    float n = pnoise(u * 9, v * 9, 0.5f, 512, 4, 186); *rough = 0;
    if (kind == 0) { float w = pnoise(u * 1.8f, v * 3, 0.5f, 512, 4, 187), st = 0.5f + 0.5f * sinf(u * 7.5f + 5 * w); return mix3(V(0.018f, 0.16f, 0.022f), V(0.26f, 0.55f, 0.10f), smoothstep(0.35f, 0.75f, st + 0.3f * (n - 0.5f))); }
    if (kind == 1) return mul(V(1.0f, 0.25f, 0.004f), 0.85f + 0.3f * n);
    if (kind == 2) { *rough = 0.8f; return mul(V(0.23f, 0.115f, 0.035f), 0.7f + 0.6f * n); }
    if (kind == 3) return mix3(V(0.95f, 0.035f, 0.28f), V(0.45f, 0.75f, 0.10f), smoothstep(0.66f, 0.80f, n));
    if (kind == 4) return mul(V(1.0f, 0.66f, 0.010f), 0.88f + 0.24f * n);
    return mix3(V(1.0f, 0.36f, 0.025f), V(1.0f, 0.18f, 0.06f), n);
}

// a gem cut on a rectangular bar: a table, a ring of kites, a ring of long facets; returns three random numbers and the edge distance
static void gem(float x, float y, float hx, float hy, float turn, int id, float *t, float *ed) {
    float qx = x / hx, qy = y / hy, r = powf(qx * qx * qx * qx + qy * qy * qy * qy, 0.25f), an = atan2f(y * hx / hy, x) / (2 * (float)M_PI) + 0.5f + turn;
    #define ZIG(n_, o_) (fabsf(an * (n_) + (o_) - floorf(an * (n_) + (o_)) - 0.5f) * 2)
    float b0 = 0.12f + 0.20f * ZIG(8, 0.25f), b1 = 0.44f + 0.14f * ZIG(8, 0), b2 = 0.72f + 0.14f * ZIG(16, 0.5f);
    int ring = r < b0 ? 0 : (r < b1 ? 1 : (r < b2 ? 2 : 3)), n = ring == 0 ? 8 : (ring == 1 ? 16 : (ring == 2 ? 16 : 32));
    float sv = an * n + (ring == 1 ? 0.5f : 0), sf = sv - floorf(sv); int f = ((int)floorf(sv)) % n;
    *ed = fminf(fminf(fabsf(r - b0), fminf(fabsf(r - b1), fabsf(r - b2))) * 1.3f, fminf(sf, 1 - sf) * r * 5.0f / n);
    for (int i = 0; i < 3; i++) t[i] = u01(hash2(f, ring + 10 * id, 131 + i));
}

static v3 shade_skin(Hit *h, v3 d, int depth, v3 pl, v3 nl, v3 n, float L, float front, float line, int top) {
    const Slab *s = &sl[h->idx];
    float u, v, id = s->p1 * 7.31f, z;                       // u, v run along the face that was hit
    v3 T, Bt; float ax = fabsf(nl.x), ay = fabsf(nl.y), az = fabsf(nl.z);
    if (az >= ax && az >= ay) { u = pl.x; v = pl.y; T = s->X; Bt = s->Y; }
    else if (ax > ay) { u = pl.y; v = pl.z + 5; T = s->Y; Bt = s->Z; }
    else { u = pl.x; v = pl.z + 9; T = s->X; Bt = s->Z; }
    u += 40; v += 40 + id;
    float sh = marble_shadow(h->p), ao = top ? marble_ao(h->p) : 1, cosv = fmaxf(0, -dot(d, n));
    v3 amb = mix3(AMB_BOT, AMB_TOP, 0.5f + 0.5f * n.z), c0 = V(0, 0, 0), c1 = V(0, 0, 0), W1 = V(1, 1, 1);
    v3 hv = norm(sub(Ld, d));
    #define BUMP(gx, gy, k) norm(add(n, add(mul(T, (gx) * (k)), mul(Bt, (gy) * (k)))))
    if (L < 0.999f) {                                        // before
        v3 a = C_UNLIT, nb = n; float gx, gy, spec = 0.10f, ex = 40, refl = 0.6f;
        if (BEFORE == 1) {                                   // coal: black, broken into little shiny planes
            float bd; uint32_t c = cells(u * 1.7f, v * 1.7f, 101, &bd), c2 = cells(u * 4.3f, v * 4.3f, 102, &bd);
            float r1 = u01(c) - 0.5f + 0.35f * (u01(c2) - 0.5f), r2 = u01(hash2(c, 1, 2)) - 0.5f + 0.35f * (u01(hash2(c2, 1, 2)) - 0.5f), g = pnoise_d(u * 6, v * 6, 512, 105, &gx, &gy);
            a = mul(V(0.026f, 0.027f, 0.032f), 0.5f + g);
            nb = BUMP(r1 * 1.15f + gx * 0.16f, r2 * 1.15f + gy * 0.16f, 1); spec = 0.45f; ex = 24; refl = 0.85f;
        } else if (BEFORE == 2) {                            // wood: long grain, darker rings
            float w = pnoise(u * 0.7f, v * 1.3f, 0.5f, 512, 4, 111), g1 = pnoise(u * 1.1f, v * 9 + w * 5, 0.5f, 512, 4, 112), g2 = pnoise_d(u * 2.5f, v * 34, 512, 113, &gx, &gy);
            float ring = 0.5f + 0.5f * sinf((v * 3.2f + w * 4.5f) * 3.1f);
            a = mul(mix3(V(0.150f, 0.052f, 0.018f), V(0.46f, 0.205f, 0.075f), clampf(0.30f * ring + 0.50f * g1 + 0.30f * g2, 0, 1)), 1.0f);
            nb = BUMP(gx * 0.2f, gy, 0.05f); spec = 0.12f; ex = 30; refl = 0.5f;
        } else if (BEFORE == 3) {                            // granite
            float g = pnoise_d(u * 3, v * 3, 512, 121, &gx, &gy), f1 = pnoise(u * 11, v * 11, 0.5f, 512, 4, 122), f2 = u01(hash2((int)floorf(u * 26), (int)floorf(v * 26), 123));
            a = mul(V(0.30f, 0.31f, 0.34f), 0.55f + 0.55f * g + 0.45f * (f1 - 0.5f) + (f2 > 0.93f ? 0.55f : 0) - (f2 < 0.09f ? 0.35f : 0));
            nb = BUMP(gx, gy, 0.14f); spec = 0.04f; ex = 20; refl = 0.25f;
        }
        c0 = mulv(a, add(mul(KEY, fmaxf(0, dot(nb, Ld)) * sh), mul(amb, ao)));
        c0 = add(c0, mul(KEY, powf(fmaxf(0, dot(nb, hv)), ex) * spec * sh));
        if (BEFORE == 4) c0 = add(c0, mul(KEY, powf(fmaxf(0, dot(n, hv)), 260) * 2.0f * sh));
        float F = 0.04f + 0.96f * powf(1 - fmaxf(0, -dot(d, nb)), 5);
        v3 r = sub(d, mul(nb, 2 * dot(d, nb))); if (top && r.z < 0.03f) r.z = 0.03f;
        v3 rc = depth == 0 ? shade(add(h->p, mul(n, 2e-3f)), norm(r), 1, &z, 0, 0, 0) : mix3(AMB_BOT, AMB_TOP, 0.7f);
        c0 = add(c0, mul(rc, F * refl * ao));
    }
    if (L > 0.001f) {                                        // after
        float F = 0.04f + 0.96f * powf(1 - cosv, 5), nh = fmaxf(0, dot(n, hv));
        v3 rf = sub(d, mul(n, 2 * dot(d, n))); if (top && rf.z < 0.03f) rf.z = 0.03f;
        v3 rc = depth == 0 ? shade(add(h->p, mul(n, 2e-3f)), norm(rf), 1, &z, 0, 0, 0) : mix3(AMB_BOT, AMB_TOP, 0.8f);
        if (AFTER == 1) {                                    // diamond: hard facets, each bending red, green and blue its own way
            float tf[3], tp[3], ed, ed2; int cell = (int)s->p1;
            v3 dl = V(dot(d, s->X), dot(d, s->Y), dot(d, s->Z));
            if (top) {
                float k = 0.62f * s->hz / fmaxf(0.25f, -dl.z);   // how far the ray slides before it meets the lower facets
                gem(pl.x, pl.y, s->hx, s->hy, 0, cell, tf, &ed);
                gem((pl.x + dl.x * k + 0.30f * (tf[0] - 0.5f)) * 1.30f, (pl.y + dl.y * k + 0.30f * (tf[1] - 0.5f)) * 1.30f, s->hx, s->hy, 0.031f, cell + 3, tp, &ed2);
            } else {
                for (int l = 0; l < 2; l++) {
                    float k = l ? 1.9f : 1.1f, uu = u + (l ? dot(d, T) * 0.5f + 0.3f * (tf[0] - 0.5f) : 0), vv = v + (l ? dot(d, Bt) * 0.5f : 0), sk = (vv - 40) * (l ? -0.8f : 0.9f); int cx = (int)floorf(uu * k + sk), cy = (int)floorf(vv * k); float a_ = uu * k + sk - cx, b_ = vv * k - cy;
                    for (int i = 0; i < 3; i++) (l ? tp : tf)[i] = u01(hash2(cx * 2 + (a_ + b_ > 1), cy + 100 * l, 131 + i));
                    *(l ? &ed2 : &ed) = fminf(fminf(a_, b_), fabsf(a_ + b_ - 1) * 0.7f);
                }
            }
            float t3 = tp[2];
            v3 nf = BUMP(tf[0] - 0.5f, tf[1] - 0.5f, 0.55f), c; float *cc = &c.x;
            for (int i = 0; i < 3; i++) {                    // the light that comes back up, its colours fanned out a little
                v3 q = norm(V(dl.x * 0.6f + (tp[0] - 0.5f) * 2.0f + (i - 1) * 0.16f + 0.35f * pl.x, dl.y * 0.6f + (tp[1] - 0.5f) * 2.0f + 0.35f * pl.y, 0.42f + 0.5f * tf[2]));
                v3 e = sky_dir(norm(add(add(mul(s->X, q.x), mul(s->Y, q.y)), mul(s->Z, q.z)))); cc[i] = (&e.x)[i];
            }
            float g = lum(c); c = mix3(V(g, g, g), c, 0.62f);
            c = mulv(c, V(1.05f, 1.22f, 1.32f));
            float br = t3 < 0.30f ? 0.16f : (t3 < 0.72f ? 0.95f : 2.7f);   // dark, clear and blazing facets side by side, as in a real stone
            c = add(mul(c, br * (0.75f + 0.5f * tf[2])), V(0.015f, 0.05f, 0.08f));
            float fire = powf(fmaxf(0, dot(norm(add(nf, mul(n, 0.4f))), hv)), 60) + 0.5f * (tp[1] > 0.88f);
            v3 hue = V(0.5f + 0.5f * cosf(6.28f * t3), 0.5f + 0.5f * cosf(6.28f * (t3 + 0.33f)), 0.5f + 0.5f * cosf(6.28f * (t3 + 0.67f)));
            c = add(c, mul(add(mul(hue, 2.2f), W1), fire * 1.6f * sh));
            c = add(c, mul(W1, 0.22f * expf(-ed * ed / 0.00018f) + 0.07f * expf(-ed2 * ed2 / 0.00018f)));
            c1 = add(mul(c, 1 - F), mul(rc, F + 0.10f)); c1 = add(c1, mul(W1, line * 0.55f + powf(nh, 200) * 5 * sh));
            c1 = mul(c1, 0.45f + 0.55f * ao);
        } else if (AFTER == 2) {                             // wet paint
            float nd = fmaxf(0, dot(n, Ld));
            c1 = mulv(mul(s->col, 0.92f), add(mul(KEY, (0.25f + 0.75f * nd) * (0.35f + 0.65f * sh)), mul(amb, ao)));
            c1 = add(c1, mul(s->col, 0.10f + s->flash * 0.5f));
            c1 = add(c1, add(mul(rc, 0.05f + F * 0.9f), mul(KEY, (powf(nh, 300) * 5 + powf(nh, 30) * 0.18f) * sh)));
        } else if (AFTER == 3) {                             // ice: see-through blue, white cracks inside, frost on the edges
            float par = 0.35f, uu = u + dot(d, T) * par, vv = v + dot(d, Bt) * par;
            float cr1 = ridge(uu * 1.1f, vv * 1.1f, 0.018f, 141), cr2 = ridge(uu * 2.7f + 5, vv * 2.7f, 0.022f, 142), cl = pnoise(uu * 1.6f, vv * 1.6f, 0.5f, 512, 4, 143);
            float fr = clampf(line * 1.4f + 0.55f * smoothstep(0.55f, 0.85f, pnoise(u * 4, v * 4, 0.5f, 512, 4, 144)) + front * 1.5f, 0, 1);
            v3 bc = depth == 0 ? shade(add(h->p, mul(d, 2e-3f)), norm(add(d, mul(n, -0.22f))), 1, &z, 0, 0, 0) : V(0.25f, 0.55f, 0.65f);
            v3 body = mix3(V(0.20f, 0.62f, 0.86f), V(0.72f, 0.92f, 1.0f), cl);
            c1 = add(mul(mulv(bc, V(0.62f, 0.92f, 1.0f)), 0.55f), mul(mulv(body, add(mul(KEY, 0.30f + 0.30f * fmaxf(0, dot(n, Ld)) * sh), mul(amb, 0.8f))), 0.62f));
            c1 = add(c1, mul(V(0.85f, 0.97f, 1.0f), 0.38f * cr1 + 0.20f * cr2));
            c1 = mix3(c1, mulv(V(0.93f, 0.97f, 1.0f), add(mul(KEY, 0.35f + 0.55f * sh), mul(amb, ao))), fr * 0.80f);
            float tw = u01(hash2((int)floorf(u * 17), (int)floorf(v * 17), 145));
            c1 = add(c1, mul(W1, tw > 0.972f ? 1.3f * powf(fmaxf(0, sinf(tw * 9000 + 22 * dot(d, T) + 17 * dot(d, Bt))), 6) : 0));
            c1 = add(c1, add(mul(rc, (0.06f + F) * (1 - 0.6f * fr)), mul(KEY, powf(nh, 240) * 4.5f * sh)));
            c1 = mul(c1, 0.55f + 0.45f * ao);
        } else if (AFTER == 5) {                             // fruit: a wet slice, the light glowing through its flesh
            int kind = ((int)s->p1) % 6; float seed = 0, wet = 0.3f, rgh = 0, nd = fmaxf(0, dot(n, Ld));
            v3 a = top ? fruit(kind, pl.x, pl.y, s->hx, s->hy, (int)s->p1, &seed, &wet) : fruit_rind(kind, u, v, &rgh);
            if (!top) wet = 0.1f;
            a = mix3(a, V(0.012f, 0.008f, 0.006f), seed);
            float gx, gy; pnoise_d(u * 4.5f, v * 4.5f, 512, 188, &gx, &gy); v3 nw = top ? BUMP(gx, gy, 0.035f) : n; nh = fmaxf(0, dot(nw, hv));
            c1 = mulv(a, add(mul(KEY, (0.22f + 0.78f * nd) * (0.35f + 0.65f * sh)), mul(amb, ao)));
            c1 = add(c1, mul(a, (0.20f * wet + s->flash * 0.4f) * (1 - seed)));
            c1 = add(c1, add(mul(rc, (0.045f + F * 0.75f) * (1 - rgh)), mul(KEY, (powf(nh, 220) * 4.0f + powf(nh, 26) * 0.16f + seed * powf(nh, 60) * 0.5f) * (1 - rgh) * sh)));
            c1 = mul(c1, 0.55f + 0.45f * ao);
        } else if (AFTER == 6) {                             // coloured glass: clear body, bright edges, a sparkle on every cut
            v3 tr = V(0.10f + 0.90f * s->col.x, 0.10f + 0.90f * s->col.y, 0.10f + 0.90f * s->col.z);
            v3 bc = depth == 0 ? shade(add(h->p, mul(d, 2e-3f)), norm(add(d, mul(n, top ? -0.20f : 0.12f))), 1, &z, 0, 0, 0) : mix3(AMB_BOT, AMB_TOP, 1.4f);
            float thick = top ? 0.62f : 0.45f;
            c1 = mul(mulv(bc, mix3(V(1, 1, 1), tr, 0.85f)), 1 - thick * 0.62f);
            c1 = add(c1, mul(mulv(s->col, add(mul(KEY, 0.40f + 0.30f * fmaxf(0, dot(n, Ld)) * sh), mul(amb, 0.9f))), thick));
            c1 = add(c1, mul(add(mul(s->col, 0.9f), V(0.55f, 0.55f, 0.55f)), line * (0.42f + 1.2f * s->flash)));
            c1 = add(c1, mul(s->col, s->flash * 0.7f));
            c1 = add(c1, add(mul(rc, 0.06f + F * 0.9f), mul(KEY, (powf(nh, 260) * 7 + powf(nh, 30) * 0.20f) * sh)));
            c1 = mul(c1, 0.65f + 0.35f * ao);
        } else if (AFTER == 7) {                             // lava: dark plates drifting on a bright melt
            float dr = 0.10f * s->fill, w1 = pnoise(u * 1.3f, v * 1.3f, 0.5f, 512, 4, 201), w2 = pnoise(u * 1.3f + 7, v * 1.3f, 0.5f, 512, 4, 202), bd, bd2;
            float uu = u + 0.9f * (w1 - 0.5f) + 0.05f * dr, vv = v + 0.9f * (w2 - 0.5f) - 0.12f * dr; cells(uu * 1.15f, vv * 1.15f, 203, &bd); cells(uu * 3.1f, vv * 3.1f, 204, &bd2);
            float n3 = pnoise(uu * 6, vv * 6, 0.5f, 512, 4, 205), cool = clampf((s->fill - 2.2f) / 7.0f, 0, 1);
            float plate = smoothstep(0.10f + 0.16f * (1 - cool), 0.30f + 0.16f * (1 - cool), bd + 0.16f * (n3 - 0.5f)) * (0.62f + 0.38f * cool);
            float heat = clampf(1 - bd * 2.1f + 0.35f * (w1 - 0.5f), 0, 1), vein = expf(-bd2 / 0.05f) * 0.55f;
            v3 melt = mix3(V(0.80f, 0.040f, 0.002f), V(1.75f, 0.30f, 0.010f), heat); melt = mix3(melt, V(2.7f, 1.25f, 0.16f), smoothstep(0.80f, 1.0f, heat) * 0.65f + 0.35f * expf(-s->fill / 1.6f));
            v3 crust = mulv(mul(V(0.050f, 0.032f, 0.030f), 0.6f + 0.9f * n3), add(mul(KEY, 0.2f + 0.8f * fmaxf(0, dot(n, Ld)) * sh), mul(amb, ao)));
            crust = add(crust, add(mul(V(1.3f, 0.16f, 0.006f), vein * 0.8f), mul(rc, F * 0.3f)));
            c1 = mix3(melt, crust, plate); c1 = add(c1, add(mul(V(1.2f, 0.5f, 0.1f), s->flash * 0.5f), mul(rc, 0.03f)));
            c1 = mul(c1, 0.80f + 0.20f * ao);
        } else if (AFTER == 4) {                             // jelly: the light goes through it and comes out coloured
            v3 dl = V(dot(d, s->X), dot(d, s->Y), dot(d, s->Z)); float len = 1e9f;
            len = fminf(len, (s->hz - pl.z * (dl.z > 0 ? 1 : -1)) / (fabsf(dl.z) + 1e-3f)); len = fminf(len, (s->hx - pl.x * (dl.x > 0 ? 1 : -1)) / (fabsf(dl.x) + 1e-3f)); len = fminf(len, (s->hy - pl.y * (dl.y > 0 ? 1 : -1)) / (fabsf(dl.y) + 1e-3f));
            len = clampf(len, 0.02f, 3.5f);
            v3 tr = V(expf(-len * 1.35f * (1.05f - s->col.x)), expf(-len * 1.35f * (1.05f - s->col.y)), expf(-len * 1.35f * (1.05f - s->col.z)));
            v3 bc = depth == 0 ? shade(add(h->p, mul(d, 2e-3f)), norm(add(d, mul(n, -0.18f))), 1, &z, 0, 0, 0) : V(0.3f, 0.5f, 0.55f);
            float thick = 1 - expf(-len * 0.9f), under = 0.5f + 0.5f * clampf(-pl.z / s->hz, -1, 1);
            c1 = mul(mulv(bc, tr), 0.95f);
            c1 = add(c1, mulv(s->col, add(mul(KEY, (0.20f + 0.28f * thick + 0.42f * under) * (0.45f + 0.55f * sh)), mul(amb, 0.7f))));
            c1 = add(c1, mul(s->col, 0.10f + s->flash * 0.55f + 0.35f * line));
            int bx = (int)floorf(u * 3.1f), by = (int)floorf(v * 3.1f); float q = u01(hash2(bx, by, 151));
            if (q > 0.72f) { float ox = u * 3.1f - bx - 0.3f - 0.4f * u01(hash2(bx, by, 152)), oy = v * 3.1f - by - 0.3f - 0.4f * u01(hash2(bx, by, 153)), rr = 0.05f + 0.10f * (q - 0.72f) / 0.28f, dd = sqrtf(ox * ox + oy * oy);
                c1 = add(c1, mul(add(s->col, V(0.4f, 0.4f, 0.4f)), 0.40f * expf(-(dd - rr) * (dd - rr) / 0.0006f))); }
            c1 = add(c1, add(mul(rc, 0.06f + F * 0.95f), mul(KEY, (powf(nh, 170) * 6 + powf(nh, 22) * 0.22f) * sh)));
            c1 = mul(c1, 0.6f + 0.4f * ao);
        }
    }
    v3 col = mix3(c0, c1, L);
    v3 fc_ = AFTER == 3 ? V(0.85f, 0.97f, 1.0f) : (AFTER == 1 ? V(0.9f, 1.0f, 1.1f) : (AFTER == 7 ? V(2.2f, 0.9f, 0.15f) : (AFTER == 8 ? V(1.5f, 1.05f, 0.45f) : s->col)));
    if (AFTER == 8) return mix3(col, V(1.35f, 0.62f, 0.07f), clampf(front * 0.9f, 0, 1));
    if (AFTER != 2 && AFTER != 5) col = add(col, mul(add(mul(fc_, 1.0f), V(0.25f, 0.25f, 0.25f)), front * (AFTER == 4 ? 0.8f : 1.3f)));
    return col;
}

static v3 shade_slab(Hit *h, v3 d, int depth) {
    const Slab *s = &sl[h->idx];
    if (s->shape == 6) return shade_bubble(h, d, depth);
    v3 pl = h->pl, nl = h->nl, n2 = nl;
    float hx = s->hx, hy = s->hy, hz = s->hz, e = 1e9f;
    const float BW = BEVEL, BEND = 1.15f;
    int flat = fabsf(nl.z) > 0.5f, top = nl.z > 0.5f;
    // distance to the face's edges, and a bevelled normal
    #define EDGE_TO(dist, nv) { float e_ = (dist); if (e_ < BW) n2 = add(n2, mul(nv, (1 - e_ / BW) * BEND)); if (e_ < e) e = e_; }
    v3 scol = s->col;
    if (s->shape == 8) {
        float qx = pl.x + s->ix, qy = pl.y + s->iy; int me = (int)(s->p1 + 0.5f);
        if (!flat) EDGE_TO(hz - fabsf(pl.z), V(0, 0, pl.z > 0 ? 1 : -1))
        if (fabsf(nl.x) < 0.95f) EDGE_TO(hx - fabsf(qx), V(qx > 0 ? 1 : -1, 0, 0))
        if (fabsf(nl.y) < 0.95f) EDGE_TO(hy - fabsf(qy), V(0, qy > 0 ? 1 : -1, 0))
        for (int j = 0; j < SHARDS; j++) {
            if (j == me) continue;
            float x, y; shard_site(s, j, &x, &y);
            float ex = x - s->ix, ey = y - s->iy, l = 1 / sqrtf(ex * ex + ey * ey); ex *= l; ey *= l;
            if (nl.x * ex + nl.y * ey > 0.95f) continue;
            EDGE_TO(ex * (0.5f * (x + s->ix) - qx) + ey * (0.5f * (y + s->iy) - qy), V(ex, ey, 0))
        }
    } else
    if (s->shape >= 3) e = top ? fmaxf(0, -outline(s, pl.x, pl.y) - 0.05f) : fmaxf(0, hz - fabsf(pl.z));
    else if (!flat) EDGE_TO(hz - fabsf(pl.z), V(0, 0, pl.z > 0 ? 1 : -1))
    if (s->shape >= 3) ;                                     // the soft outlines and shards are done above
    else if (s->shape == 1) {
        if (flat) { float r = sqrtf(pl.x * pl.x + pl.y * pl.y); EDGE_TO(hx - r, V(pl.x / (r + 1e-6f), pl.y / (r + 1e-6f), 0)) }
    } else if (s->shape == 0) {
        if (fabsf(nl.x) < 0.5f) EDGE_TO(hx - fabsf(pl.x), V(pl.x > 0 ? 1 : -1, 0, 0))
        if (fabsf(nl.y) < 0.5f) EDGE_TO(hy - fabsf(pl.y), V(0, pl.y > 0 ? 1 : -1, 0))
    } else {
        for (int i = 0; i < 3; i++) {
            float pn = pl.x * HEXN[i][0] + pl.y * HEXN[i][1], nn = nl.x * HEXN[i][0] + nl.y * HEXN[i][1];
            if (fabsf(nn) > 0.9f) continue;
            float sg = pn > 0 ? 1 : -1;
            EDGE_TO(hx - fabsf(pn), V(HEXN[i][0] * sg, HEXN[i][1] * sg, 0))
        }
    }
    n2 = norm(n2);
    v3 n = norm(add(add(mul(s->X, n2.x), mul(s->Y, n2.y)), mul(s->Z, n2.z)));
    float line = expf(-(e * e) / (EDGE_W * EDGE_W));

    float L = 0, front = 0;
    float dx = pl.x - s->ix, dy = pl.y - s->iy, dz = top ? 0 : (hz - pl.z) * 1.2f, dist = sqrtf(dx * dx + dy * dy + dz * dz);
    if (s->mode < 0.5f) {                                    // colour spreads from the impact point
        if (s->fill > 0) {
            if (AFTER == 2 || AFTER == 5 || AFTER == 7) {
                if (top) { float th = atan2f(pl.y, pl.x); dist *= 1.25f - 0.62f * pnoise(2.1f * cosf(th) + 9 + s->p1 * 2.3f, 2.1f * sinf(th) + 9, 0.5f, 512, 4, 91) - 0.18f * pnoise(6 * cosf(th) + 19, 6 * sinf(th) + 9 + s->p1, 0.5f, 512, 4, 92); L = 1 - smoothstep(s->fill - 0.10f, s->fill, dist); }
                else {
                    float u = fabsf(nl.x) > fabsf(nl.y) ? pl.y * (nl.x > 0 ? 1 : -1) + 11 : pl.x * (nl.y > 0 ? 1 : -1) + 31, q = pnoise(u * 2.1f + s->p1 * 5.3f, 3.5f, 0.5f, 512, 4, 93), run = 1 - expf(-fmaxf(0, s->fill - 1.6f) / 3.4f);
                    float len = hz * (0.55f + 3.4f * smoothstep(0.30f, 0.80f, q)) * run;
                    L = 1 - smoothstep(len - 0.05f, len, hz - pl.z);
                }
            } else
            L = 1 - smoothstep(s->fill - 0.5f, s->fill, dist);
            if (s->fill < 7) front = expf(-((dist - s->fill) * (dist - s->fill)) / 0.045f) * (1 - s->fill / 7);
        }
    } else {                                                 // colour is sucked into the impact point (fill shrinks)
        L = s->fill > 50 ? 1 : (s->fill <= 0 ? 0 : 1 - smoothstep(s->fill - 0.35f, s->fill + 0.05f, dist));
        if (s->fill > 0 && s->fill < 50) front = expf(-((dist - s->fill) * (dist - s->fill)) / 0.05f) * 0.9f;
    }
    if (AFTER == 8 && s->fill > 0) {                         // the bar comes apart: a ragged hole grows from where it was hit, with a glowing rim
        float q = pnoise(pl.x * 2.6f + 40 + s->p1 * 3.1f, pl.y * 2.6f + 40 + pl.z * 2, 0.5f, 512, 4, 171), g = s->fill * 1.15f - dist - 1.7f * (q - 0.5f);
        if (g > 0) { float z_; return depth < 4 ? shade(add(h->p, mul(d, 2e-3f)), d, depth ? depth + 1 : 0, &z_, 0, 0, 0) : sky_dir(d); }
        front = 1.5f * expf(g * 7.0f); L = 0;
    }
    if (AFTER > 0) return shade_skin(h, d, depth, pl, nl, n, L, front, line, top);
    v3 unlit = C_UNLIT;
    if (s->shape == 5) {                                     // petals: pale at the heart, a golden middle, a crease between them
        float r = sqrtf(pl.x * pl.x + pl.y * pl.y), th = atan2f(pl.x, pl.y), k = r / petal(th, hx, s->p1), cr2 = powf(fabsf(cosf(2.5f * th)), 0.5f);
        scol = mix3(mix3(V(1, 0.93f, 0.95f), s->col, smoothstep(0.25f, 0.85f, k)), mul(s->col, 0.55f), (1 - cr2) * 0.75f * smoothstep(0.2f, 0.5f, k));
        float mid = 1 - smoothstep(0.24f, 0.30f, r / hx);
        scol = mix3(scol, V(1.0f, 0.62f, 0.03f), mid);
        unlit = mul(C_UNLIT, 0.80f + 0.35f * cr2 * smoothstep(0.1f, 0.9f, k));
    }
    if (VEIN > 0) {
        float vx = pl.x * 0.55f + s->p1 * 3.7f, vy = pl.y * 0.8f + pl.z, w = pnoise(vx * 2, vy * 2, 0.3f, 512, 4, 61);
        float v = fabsf(pnoise(vx + w * 1.3f, vy + w, 0.5f, 512, 4, 60) - 0.5f);
        unlit = mul(unlit, 1 - VEIN * expf(-v / 0.022f) - 0.10f * w);
    }
    v3 alb = mix3(unlit, mul(scol, LIT_ALB), L);
    float glow = (BASE_GLOW + s->flash) * L * (top ? 1.0f : 0.62f);
    if (nl.z < -0.5f) glow *= 0.35f;
    v3 emis = mul(scol, glow);
    emis = add(emis, mul(add(mul(s->col, 1.4f), V(0.35f, 0.35f, 0.35f)), front));
    v3 edgecol = mix3(mul(C_EDGE, 0.55f), add(mul(s->col, 1.5f), V(0.25f, 0.25f, 0.25f)), L);
    emis = add(emis, mul(edgecol, line * (EDGE_GAIN + 0.6f * L * (1 - s->metal))));

    float sh = marble_shadow(h->p), ao = top ? marble_ao(h->p) : 1, nlite = fmaxf(0, dot(n, Ld));
    v3 amb = mix3(AMB_BOT, AMB_TOP, 0.5f + 0.5f * n.z);
    v3 col = add(mulv(alb, add(mul(KEY, nlite * sh), mul(amb, ao))), mul(emis, 0.55f + 0.45f * ao));
    float cosv = fmaxf(0, -dot(d, n)), F = 0.045f + 0.955f * powf(1 - cosv, 5);
    if (top) F = fminf(1, F * 1.6f + 0.03f);
    float z;
    if (OPACITY < 1 && depth == 0) {                         // see-through unlit glass
        float op = OPACITY + (1 - OPACITY) * fmaxf(LIT_SOLID * L, line);
        op += (fmaxf(0.07f, 0.8f * line) - op) * s->clear;       // clears up while it is in front of the other marble
        v3 bc = shade(add(h->p, mul(d, 2e-3f)), d, 1, &z, 0, 0, 0);
        col = add(mul(col, op), mul(mulv(bc, V(0.93f, 0.96f, 1.0f)), (1 - op) * (1 - F)));
    }
    v3 hv = norm(sub(Ld, d));
    col = add(col, mul(KEY, powf(fmaxf(0, dot(n, hv)), 220) * 2.2f * sh * (top ? 1 : 0.5f)));
    if (depth == 0) {
        v3 r = sub(d, mul(n, 2 * dot(d, n)));
        v3 rc = shade(add(h->p, mul(n, 1e-3f)), norm(r), 1, &z, 0, 0, 0);
        if (s->metal > 0 && L > 0) {                         // polished metal: the world mirrored in the tile's colour
            float gx, gy; pnoise_d(pl.x * 0.9f + s->p1 * 3.1f, pl.y * 0.9f + pl.z, 512, 71, &gx, &gy);
            v3 nm_ = norm(add(n, add(mul(s->X, gx * 0.07f), mul(s->Y, gy * 0.07f))));
            v3 r2 = sub(d, mul(nm_, 2 * dot(d, nm_))); if (top && r2.z < 0.10f) r2.z = 0.10f;
            rc = shade(add(h->p, mul(n, 1e-3f)), norm(r2), 1, &z, 0, 0, 0);
            rc = mix3(V(lum(rc), lum(rc), lum(rc)), rc, 0.30f);
            hv = norm(sub(Ld, d)); n = nm_; nlite = fmaxf(0, dot(n, Ld));
            v3 mt = add(mulv(rc, mul(s->col, 1.75f)), mulv(s->col, add(mul(KEY, nlite * sh * 0.30f), mul(amb, 0.45f))));
            mt = add(mt, mul(KEY, powf(fmaxf(0, dot(n, hv)), 60) * 0.8f * sh));
            mt = add(mul(mt, 0.35f + 0.65f * ao), add(mul(s->col, s->flash * 0.8f), mul(add(s->col, V(0.4f, 0.4f, 0.4f)), front + 0.5f * line)));
            col = mix3(col, mt, L * s->metal);
        }
        col = add(col, mul(rc, F * ao * AMB_REFL * (1 - 0.7f * L * s->metal)));
    } else
        col = add(col, mul(mix3(AMB_BOT, AMB_TOP, 0.6f), F * 2));
    return col;
}

static v3 shade_marble(Hit *h, v3 d, int depth) {
    const Marble *m = &mb[h->idx];
    v3 n = h->n;
    float edge = -1.15f + 2.3f * m->fill;                    // new colour floods up from the contact point
    float k = m->fill >= 1 ? 1 : 1 - smoothstep(edge - 0.10f, edge + 0.02f, n.z);
    float frt = m->fill < 1 ? expf(-(n.z - edge) * (n.z - edge) / 0.012f) : 0;
    v3 base = mix3(m->a, m->b, k); float mir = m->mirror < 0 ? -m->mirror * k : m->mirror;   // below 0: only the new colour is a mirror
    float nl = dot(n, Ld), wrap = fmaxf(0, (nl + 0.05f) / 1.05f);
    v3 amb = mix3(AMB_BOT, AMB_TOP, 0.5f + 0.5f * n.z), glow = tile_glow_on(h->p, n, 160);
    v3 diff = add(add(mul(KEY, wrap * 1.1f), mul(amb, 0.9f)), glow);
    v3 col = mul(mulv(base, diff), 1 - mir);
    col = add(col, mul(add(mul(base, 0.9f), V(0.3f, 0.3f, 0.3f)), frt * 0.9f));
    v3 hv = norm(sub(Ld, d));
    float nh = fmaxf(0, dot(n, hv));
    col = add(col, mul(KEY, powf(nh, 520) * 10.0f + powf(nh, 45) * 0.3f));
    float cosv = fmaxf(0, -dot(d, n)), F = 0.05f + 0.95f * powf(1 - cosv, 5);
    if (depth == 0) {
        v3 r = sub(d, mul(n, 2 * dot(d, n)));
        float z;
        v3 rc = shade(add(h->p, mul(n, 1e-3f)), norm(r), 1, &z, 0, 0, 0);
        if (m->mirror < 0) rc = mix3(rc, mul(V(1, 1, 1), lum(rc) * 1.25f), 0.80f * k);   // gold keeps its own colour under a blue sky
        col = add(col, mul(rc, F * 0.95f * (1 - mir)));
        col = add(col, mulv(rc, mul(base, 0.22f * (1 - mir) + mir)));
        col = add(col, mul(rc, F * mir * 0.3f));
    } else
        col = add(col, mul(base, 0.35f * mir));
    return col;
}

static v3 shade_floor(Hit *h, v3 d, int depth) {
    v3 p = h->p;
    float foot = h->t * pixang / fmaxf(0.02f, -d.z);         // pixel footprint along the view
    int kind = (int)(FLOOR + 0.5f);
    v3 n = V(0, 0, 1), col = FLOOR_COL;
    float z;
    if (kind == 1) {                                         // black ice: soft ripples, a mirror near grazing angles
        int cy = (int)roundf(NOISE_L / 5.0f);
        float sc = cy / NOISE_L, a = 0.030f / (1 + foot * 0.25f), nx, ny;
        pnoise_d(p.x * sc, p.y * sc, cy, 3, &nx, &ny);
        n = norm(V(-nx * sc * a * 3.15f, -ny * sc * a * 3.15f, 1));
        if (depth || !fc_ok) {
            int c2 = (int)roundf(NOISE_L / 17.0f); float s2 = c2 / NOISE_L;
            float fr = pnoise(p.x * s2, p.y * s2, 0, c2, 4, 8) * 0.6f + pnoise(p.x * s2 * 3, p.y * s2 * 3, 0, c2 * 3, 4, 9) * 0.4f;
            float crack = fabsf(pnoise(p.x * s2 * 2, p.y * s2 * 2, 0, c2 * 2, 4, 21) - 0.5f);
            float f0_ = 0.5f + 1.3f * smoothstep(0.42f, 0.75f, fr), f1_ = expf(-crack * crack / (0.000012f + foot * foot * 0.0005f)) * 0.16f / (1 + foot * 4);
            if (depth) { col = add(mul(FLOOR_COL, f0_), mul(FLOOR_LINE, f1_)); goto ice_done; }
            fc[0] = f0_; fc[1] = f1_; fc_ok = 1;
        }
        col = add(mul(FLOOR_COL, fc[0]), mul(FLOOR_LINE, fc[1]));    // frosted patches and hairline cracks
        ice_done:;
    } else if (kind == 4) {                                  // open water: running ripples, colour from below, the sky on top
        int c1 = (int)roundf(NOISE_L / 6.0f), c2 = (int)roundf(NOISE_L / 1.9f); float s1 = c1 / NOISE_L, s2 = c2 / NOISE_L, gx, gy, hx_, hy_;
        float w1 = 2 * (float)M_PI * PHASE, w2 = 3 * w1;    // the ripples move in small circles, whole turns per loop
        float v1 = pnoise_d(p.x * s1 + 0.55f * cosf(w1), p.y * s1 + 0.55f * sinf(w1), c1, 3, &gx, &gy), v2 = pnoise_d(p.x * s2 + 5 + 0.6f * cosf(w2), p.y * s2 - 0.6f * sinf(w2), c2, 4, &hx_, &hy_);
        float a1 = 0.22f * WAVE / (1 + foot * 0.10f), a2 = 0.13f * WAVE / (1 + foot * 0.9f);
        n = norm(V(-gx * s1 * a1 - hx_ * s2 * a2, -gy * s1 * a1 - hy_ * s2 * a2, 1));
        float sh = 1;
        if (depth == 0) {
            if (fc_ok) sh = fc[0];
            else {
                for (int i = 0; i < ns; i++) {
                    v3 v = sub(sl[i].c, p); float pr = dot(v, Ld); if (pr <= 0) continue;
                    v3 pp = sub(v, mul(Ld, pr)); float d2 = dot(pp, pp), r = sl[i].br * 0.85f;
                    if (d2 < (r + 2.5f) * (r + 2.5f)) sh *= 0.72f + 0.28f * smoothstep(r * 0.3f, r + 2, sqrtf(d2));
                }
                fc[0] = sh; fc_ok = 1;
            }
        }
        col = mul(mix3(FLOOR_COL, FLOOR_LINE, smoothstep(0.35f, 0.85f, 0.65f * v1 + 0.35f * v2)), sh * (0.70f + 0.30f * marble_shadow(p)));
        float cs = fmaxf(0.02f, -dot(d, n)), Fr = FLOOR_F + (0.92f - FLOOR_F) * powf(1 - cs, 4), frost = 0;
        if (FROST > 0) {
            float jag = 0, got = 0;
            for (int i = 0; i < ns; i++) {
                const Slab *q = &sl[i]; if (q->fill <= 0.1f) continue;
                v3 w = sub(p, q->c); if (w.x * w.x + w.y * w.y > 90) continue;
                float lx = fmaxf(0, fabsf(dot(w, q->X)) - q->hx * 0.5f), ly = fmaxf(0, fabsf(dot(w, q->Y)) - q->hy * 0.5f), dd = sqrtf(lx * lx + ly * ly), R = FROST * (1 - expf(-(q->fill - 0.1f) / 1.7f));
                if (dd > R + 1.4f) continue;
                if (!got) { int c3 = (int)roundf(NOISE_L / 1.1f), c4 = (int)roundf(NOISE_L / 0.42f); float s3 = c3 / NOISE_L, s4 = c4 / NOISE_L;
                    jag = 1.5f * (fabsf(pnoise(p.x * s3, p.y * s3, 0.5f, c3, 4, 161) - 0.5f) * 2) + 0.7f * pnoise(p.x * s4, p.y * s4, 0.5f, c4, 4, 162); got = 1; }
                frost = fmaxf(frost, smoothstep(R + 0.15f, R - 0.35f, dd + jag) * (0.55f + 0.45f * smoothstep(0, R, R - dd)));
            }
            if (frost > 0) {
                int c5 = (int)roundf(NOISE_L / 1.7f); float s5 = c5 / NOISE_L, cr = expf(-fabsf(pnoise(p.x * s5, p.y * s5, 0.5f, c5, 4, 163) - 0.5f) / 0.02f);
                v3 fz = mul(mix3(V(0.42f, 0.72f, 0.84f), V(0.92f, 0.98f, 1.0f), clampf(jag * 0.6f + 0.5f * cr, 0, 1)), 0.62f * sh * (0.6f + 0.4f * marble_shadow(p)));
                col = mix3(col, fz, frost * 0.92f); Fr *= 1 - 0.75f * frost;
            }
        }
        v3 r = sub(d, mul(n, 2 * dot(d, n))); if (r.z < 0.015f) r.z = 0.015f;
        v3 rc = depth == 0 ? shade(add(p, V(0, 0, 1e-3f)), norm(r), 1, &z, mn >= 0 ? mlist : 0, mn, 0) : sky_dir(norm(r));
        col = add(col, mulv(add(FLOOR_COL, V(0.05f, 0.05f, 0.05f)), mul(tile_glow_on(p, V(0, 0, 1), 400), 0.8f)));
        return add(mul(col, 1 - Fr), mul(rc, Fr));
    } else if (kind == 2) {                                  // neon grid
        float gx = p.x / GRID, gy = p.y / GRID, ax = fabsf(gx - roundf(gx)) * GRID, ay = fabsf(gy - roundf(gy)) * GRID;
        float fx = h->t * pixang, w = 0.055f;
        float lx = (1 - smoothstep(w, w + fx * 1.4f + 0.01f, ax)) * fminf(1, w * 2.2f / fx), ly = (1 - smoothstep(w, w + foot * 1.4f + 0.01f, ay)) * fminf(1, w * 2.2f / foot);
        float gl = 0.16f * (expf(-ax / 0.42f) + expf(-ay / 0.42f)) / (1 + foot * 0.6f);
        col = add(col, mul(FLOOR_LINE, 1.5f * fminf(1.3f, lx + ly) + gl));
    } else {                                                 // rippled sand with caustic light
        float web, rip, s = 1;
        if (depth == 0 && fc_ok) { web = fc[0]; rip = fc[1]; s = fc[2]; }
        else {
            int c1 = (int)roundf(NOISE_L / 7.0f); float s1 = c1 / NOISE_L, x = p.x * s1, y = p.y * s1;
            float wx = pnoise(x, y, PHASE * 3, c1, 3, 31), wy = pnoise(x + 7, y, PHASE * 3, c1, 3, 32), ca = 1e9f;
            for (int k = 0; k < 2; k++) {
                float v = pnoise(x * (k + 2) + 1.3f * wx * (k + 1), y * (k + 2) + 1.3f * wy, PHASE * 4 + k * 0.5f, c1 * (k + 2), 4, 40 + k);
                ca = fminf(ca, fabsf(v - 0.5f));
            }
            float v3a = pnoise(x * 1.5f + wx, y * 2 + wy, PHASE * 3 + 0.4f, c1 * 2, 3, 47);
            web = 0.75f * expf(-ca / (0.060f + foot * 0.02f)) + 0.45f * expf(-ca * ca / (0.0004f + foot * 0.004f)) * smoothstep(0.35f, 0.75f, v3a);
            rip = 0.5f + 0.5f * sinf((p.y / NOISE_L * roundf(NOISE_L / 1.6f) + wx * 1.2f) * 2 * (float)M_PI);
            rip = 1 - 0.16f * rip / (1 + foot * 2);
            if (depth == 0) {
                for (int i = 0; i < ns; i++) {               // soft tile shadows
                    v3 v = sub(sl[i].c, p); float pr = dot(v, Ld); if (pr <= 0) continue;
                    v3 pp = sub(v, mul(Ld, pr)); float d2 = dot(pp, pp), r = sl[i].br * 0.8f;
                    if (d2 < (r + 2) * (r + 2)) s *= 0.45f + 0.55f * smoothstep(r * 0.4f, r + 1.5f, sqrtf(d2));
                }
                fc[0] = web; fc[1] = rip; fc[2] = s; fc_ok = 1;
            }
        }
        v3 lit = add(mul(KEY, 0.30f + 0.62f * web / (1 + foot * 0.15f)), AMB_TOP);
        return mulv(FLOOR_COL, add(mul(lit, rip * s * marble_shadow(p)), mul(tile_glow_on(p, n, 500), 1.2f)));
    }
    col = add(col, mulv(add(FLOOR_COL, V(0.02f, 0.02f, 0.02f)), mul(tile_glow_on(p, n, 400), 1.5f)));
    float cosv = fmaxf(0.02f, -dot(d, n)), F = (kind == 1 ? 0.22f : 0.10f) + 0.75f * powf(1 - cosv, 4);
    v3 r = sub(d, mul(n, 2 * dot(d, n)));
    if (r.z < 0.01f) r.z = 0.01f;
    v3 rc = depth == 0 ? shade(add(p, V(0, 0, 1e-3f)), norm(r), 1, &z, mn >= 0 ? mlist : 0, mn, 0) : sky_dir(norm(r));
    return add(mul(col, 1 - 0.6f * F), mul(rc, F));
}

static v3 shade(v3 o, v3 d, int depth, float *zout, const uint8_t *list, int nl_, int *id) {
    Hit h = trace(o, d, list, nl_);
    if (id) *id = h.type * 1000 + (h.type == 3 ? 0 : h.idx);
    if (!h.type) { *zout = 1e30f; return sky_dir(d); }
    *zout = h.t;
    v3 c = h.type == 1 ? shade_marble(&h, d, depth) : (h.type == 2 ? shade_slab(&h, d, depth) : shade_floor(&h, d, depth));
    float fogd = h.t - FOG_START;
    if (fogd > 0) {
        float f = (1 - expf(-fogd / (h.type == 3 && FLOOR_FAR > 0 ? FLOOR_FAR : FOG_SCALE))) * (h.type == 3 ? fmaxf(FOG_MAX, 0.995f) : FOG_MAX);
        c = mix3(c, h.type == 3 ? FLOOR_FOG : sky_dir(d), f);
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
    return clampf((x * (2.51f * x + 0.03f)) / (x * (2.43f * x + 0.59f) + 0.14f), 0, 1);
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

#define BLK 24
int main(int argc, char **argv) {
    if (argc < 9) { fprintf(stderr, "usage: loopworld scenes.bin sky.bin world.txt W H SPP f0 f1\n"); return 1; }
    load_world(argv[3]);
    W = atoi(argv[4]); H = atoi(argv[5]); SPP = atoi(argv[6]);
    int f0 = atoi(argv[7]), f1 = atoi(argv[8]);
    FILE *fs = fopen(argv[2], "rb");
    int hdr[2]; if (fread(hdr, 4, 2, fs) != 2) return 2;
    SW = hdr[0]; SH = hdr[1];
    sky = malloc(sizeof(float) * 4 * SW * SH);
    if (fread(sky, sizeof(float), (size_t)4 * SW * SH, fs) != (size_t)4 * SW * SH) return 2;
    fclose(fs);
    FILE *fsc = fopen(argv[1], "rb");
    float *rec = malloc(sizeof(float) * REC_FLOATS), *hdrbuf = malloc(sizeof(float) * 3 * W * H), *zbuf = malloc(sizeof(float) * W * H); uint8_t *wet = malloc(W * H);
    int qw = W / 4, qh = H / 4, bw = (W + BLK - 1) / BLK, bh = (H + BLK - 1) / BLK;
    float *q1 = malloc(sizeof(float) * 3 * qw * qh), *q2 = malloc(sizeof(float) * 3 * qw * qh);
    uint8_t *out = malloc(3 * W * H), *bl = malloc((size_t)bw * bh * MAX_SLABS), *bn = malloc(bw * bh), *ml = malloc((size_t)bw * bh * MAX_SLABS), *mc_ = malloc(bw * bh);
    // samples: 4 spread ones first; a pixel that isn't flat gets the rest of a jittered SPP grid
    float so[36][2]; int nall = 4, nfirst = 4;
    float g4[4][2] = {{0.375f, 0.125f}, {0.875f, 0.375f}, {0.125f, 0.625f}, {0.625f, 0.875f}};
    memcpy(so, g4, sizeof g4);
    if (SPP == 1) { so[0][0] = so[0][1] = 0.5f; nall = nfirst = 1; }
    else if (SPP > 4) {
        int k = (int)sqrtf(SPP);
        for (int j = 0; j < k; j++) for (int i = 0; i < k; i++) { so[nall][0] = (i + (j + 0.5f) / k) / k; so[nall][1] = (j + (i + 0.5f) / k) / k; nall++; }
    }

    for (int f = f0; f < f1; f++) {
        fseek(fsc, (long)f * REC_FLOATS * 4, SEEK_SET);
        if (fread(rec, 4, REC_FLOATS, fsc) != REC_FLOATS) { fprintf(stderr, "short read at frame %d\n", f); return 3; }
        cam = V(rec[0], rec[1], rec[2]); cf = V(rec[3], rec[4], rec[5]); cr = V(rec[6], rec[7], rec[8]); cu = V(rec[9], rec[10], rec[11]);
        tanfov = rec[12]; Ld = norm(V(rec[13], rec[14], rec[15]));
        pixang = 2 * tanfov / H;
        nm = (int)rec[16]; ns = (int)rec[17]; nst = (int)rec[18]; PHASE = rec[19];
        for (int i = 0; i < nm; i++) {
            float *p = rec + HDR_FLOATS + i * MARBLE_FLOATS;
            mb[i].c = V(p[0], p[1], p[2]); mb[i].r = p[3]; mb[i].a = V(p[4], p[5], p[6]); mb[i].b = V(p[7], p[8], p[9]); mb[i].fill = p[10]; mb[i].mirror = p[11];
        }
        memset(bn, 0, bw * bh); memset(mc_, 0, bw * bh); nlit = 0;
        for (int i = 0; i < ns; i++) {
            float *p = rec + HDR_FLOATS + MAX_MARBLES * MARBLE_FLOATS + i * SLAB_FLOATS;
            Slab *s = &sl[i];
            s->c = V(p[0], p[1], p[2]); s->hx = p[3]; s->hy = p[4]; s->hz = p[5];
            s->X = V(p[6], p[7], p[8]); s->Y = V(p[9], p[10], p[11]); s->Z = V(p[12], p[13], p[14]);
            s->col = V(p[15], p[16], p[17]); s->mode = p[18]; s->fill = p[19]; s->flash = p[20]; s->ix = p[21]; s->iy = p[22]; s->lum = p[23]; s->shape = (int)p[24]; s->clear = p[25]; s->p1 = p[26]; s->metal = p[27];
            float rr = s->shape == 0 ? s->hx * s->hx + s->hy * s->hy : (s->shape == 1 ? s->hx * s->hx : (s->shape == 2 ? s->hx * s->hx * 1.3334f : (s->shape == 6 ? 0 : s->shape == 8 ? 1.7f : (s->shape == 7 ? s->hx * s->hx + s->hy * s->hy : s->hx * s->hx * 1.7f))));
            s->br = sqrtf(rr + s->hz * s->hz) + 0.01f;
            if (s->lum > 0.001f) lit[nlit++] = i;
            // which screen blocks can see it, directly (pass 0) and mirrored in the floor (pass 1)
            for (int pass = 0; pass < (FLOOR > 0 ? 2 : 1); pass++) {
                v3 sc = s->c; if (pass) sc.z = 2 * FLOOR_Z - sc.z;
                uint8_t *L_ = pass ? ml : bl, *N_ = pass ? mc_ : bn;
                float sx, sy, z = dot(sub(sc, cam), cf); int bx0 = 0, bx1 = bw - 1, by0 = 0, by1 = bh - 1;
                if (z < -s->br) continue;
                if (z > s->br * 1.6f && project(sc, &sx, &sy, &z)) {
                    float k = (H * 0.5f) / ((z - s->br) * tanfov) * s->br * (pass ? 1.4f : 1.12f) + (pass ? 45.0f * H / 1920 : 3);
                    k *= 1 + 0.35f * (fabsf(sx - W * .5f) + fabsf(sy - H * .5f)) / H;
                    float ky = pass ? k * 1.6f : k;
                    bx0 = (int)floorf((sx - k) / BLK); bx1 = (int)floorf((sx + k) / BLK); by0 = (int)floorf((sy - ky) / BLK); by1 = (int)floorf((sy + ky) / BLK);
                    if (bx1 < 0 || by1 < 0 || bx0 >= bw || by0 >= bh) continue;
                    bx0 = bx0 < 0 ? 0 : bx0; by0 = by0 < 0 ? 0 : by0; bx1 = bx1 >= bw ? bw - 1 : bx1; by1 = by1 >= bh ? bh - 1 : by1;
                }
                for (int y = by0; y <= by1; y++) for (int x = bx0; x <= bx1; x++) L_[(size_t)(y * bw + x) * MAX_SLABS + N_[y * bw + x]++] = i;
            }
        }
        memcpy(stk, rec + HDR_FLOATS + MAX_MARBLES * MARBLE_FLOATS + MAX_SLABS * SLAB_FLOATS, sizeof(float) * PART_FLOATS * nst);

        #pragma omp parallel for schedule(dynamic, 4)
        for (int y = 0; y < H; y++)
            for (int x = 0; x < W; x++) {
                int b = (y / BLK) * bw + x / BLK;
                mlist = ml + (size_t)b * MAX_SLABS; mn = mc_[b]; fc_ok = 0;
                v3 acc = V(0, 0, 0); float zc = 1e30f, lo = 1e30f, hi = -1e30f; int id0 = -1, same = 1, n = 0;
                for (int s = 0; s < nall; s++) {
                    if (s == nfirst && same && (hi - lo) < 0.012f + 0.07f * lo) break;
                    float px = (2 * (x + so[s][0]) / W - 1) * tanfov * W / H, py = (1 - 2 * (y + so[s][1]) / H) * tanfov;
                    v3 d = norm(add(cf, add(mul(cr, px), mul(cu, py))));
                    float z; int id;
                    v3 c = shade(cam, d, 0, &z, bl + (size_t)b * MAX_SLABS, bn[b], &id);
                    c.x = fminf(c.x, 14); c.y = fminf(c.y, 14); c.z = fminf(c.z, 14);
                    float l = lum(c); lo = fminf(lo, l); hi = fmaxf(hi, l);
                    if (id0 < 0) id0 = id; else if (id != id0) same = 0;
                    acc = add(acc, c); n++;
                    if (z * dot(d, cf) < zc) zc = z * dot(d, cf);
                }
                acc = mul(acc, 1.0f / n);
                float *o = hdrbuf + 3 * (y * W + x);
                o[0] = acc.x; o[1] = acc.y; o[2] = acc.z;
                zbuf[y * W + x] = zc; wet[y * W + x] = id0 >= 3000;
            }

        // particles, depth tested: kind 0 streak or dot, 1 bubble
        for (int i = 0; i < nst; i++) {
            float *q = stk + PART_FLOATS * i, ax, ay, az, bx, by, bz;
            if (!project(V(q[0], q[1], q[2]), &ax, &ay, &az)) continue;
            v3 col = mul(V(q[8], q[9], q[10]), q[6]);
            if (q[11] > 7.5f) {                              // 8 soft glow, added
                for (int m = 0; m < (MIRROR > 0 ? 2 : 1); m++) {
                    float gx_ = ax, gy_ = ay, gz_ = az, gain = m ? MIRROR * 0.6f : 1;
                    if (m && !project(V(q[0], q[1], 2 * FLOOR_Z - q[2]), &gx_, &gy_, &gz_)) continue;
                    float R = q[7] * (H * 0.5f) / (gz_ * tanfov); if (R < 0.5f || R > 900) continue;
                    for (int yy = (int)fmaxf(0, gy_ - R); yy <= (int)fminf(H - 1, gy_ + R); yy++)
                        for (int xx = (int)fmaxf(0, gx_ - R); xx <= (int)fminf(W - 1, gx_ + R); xx++) {
                            if (m ? !wet[yy * W + xx] : gz_ > zbuf[yy * W + xx]) continue;
                            float ex = (xx + .5f - gx_) / R, ey = (yy + .5f - gy_) / R, r2 = ex * ex + ey * ey; if (r2 >= 1) continue;
                            float a = (1 - r2) * (1 - r2) * expf(-3 * r2) * gain; float *o = hdrbuf + 3 * (yy * W + xx);
                            o[0] += col.x * a; o[1] += col.y * a; o[2] += col.z * a;
                        }
                }
                continue;
            }
            if (q[11] > 1.5f) {                              // 2 petal, 3 droplet, 4 sparkle, 5 heart, 6 butterfly, 7 puff: q[3] turn, q[4] squash
                float R = q[7] * (H * 0.5f) / (az * tanfov); if (R < 0.5f || R > 220) continue;
                int k = (int)q[11]; float ca = cosf(q[3]), sa = sinf(q[3]), sq = fmaxf(0.12f, q[4]), aa = 1.0f / R, ext = k == 4 ? R * 1.05f : R + 2;
                v3 base = V(q[8], q[9], q[10]);
                for (int yy = (int)fmaxf(0, ay - ext); yy <= (int)fminf(H - 1, ay + ext); yy++)
                    for (int xx = (int)fmaxf(0, ax - ext); xx <= (int)fminf(W - 1, ax + ext); xx++) {
                        if (az > zbuf[yy * W + xx]) continue;
                        float ex = (xx + .5f - ax) / R, ey = (ay - yy - .5f) / R, u = ex * ca + ey * sa, v = (-ex * sa + ey * ca), al, hl = 0;
                        float *o = hdrbuf + 3 * (yy * W + xx);
                        if (k == 7) {                        // a puff of steam
                            float r2 = u * u + v * v; if (r2 >= 1) continue; al = (1 - r2) * (1 - r2) * q[6];
                            o[0] += (base.x - o[0]) * al; o[1] += (base.y - o[1]) * al; o[2] += (base.z - o[2]) * al; continue;
                        }
                        if (k == 6) {                        // butterfly: two wings a side, dark rims with pale dots; q[4] how far the wings are open
                            float x = fabsf(u) / sq, e1, e2, xx1 = x - 0.47f, yy1 = v - 0.33f, xx2 = x - 0.33f, yy2 = v + 0.36f, a1 = aa / sq;
                            float r1 = (xx1 * 0.83f + yy1 * 0.56f) / 0.52f, r2 = (-xx1 * 0.56f + yy1 * 0.83f) / 0.33f; e1 = sqrtf(r1 * r1 + r2 * r2);
                            r1 = xx2 / 0.31f; r2 = yy2 / 0.36f; e2 = sqrtf(r1 * r1 + r2 * r2);
                            float w1 = 1 - smoothstep(1 - 2.2f * a1, 1 + 0.5f * a1, e1), w2 = 1 - smoothstep(1 - 2.6f * a1, 1 + 0.5f * a1, e2), e = w1 > 0.5f ? e1 : e2;
                            float bd = (1 - smoothstep(0.034f, 0.034f + 1.5f * aa, fabsf(u))) * (1 - smoothstep(0.34f, 0.34f + 2 * aa, fabsf(v - 0.02f)));
                            al = fmaxf(fmaxf(w1, w2), bd) * q[6]; if (al <= 0) continue;
                            float an = w1 > 0.5f ? atan2f(yy1, xx1) : atan2f(yy2, xx2), rim = smoothstep(0.80f, 0.90f, e), dot_ = 0.65f * rim * (1 - smoothstep(0.07f, 0.17f, sqrtf((e - 0.94f) * (e - 0.94f) * 9 + powf(fabsf(an * 2.2f - roundf(an * 2.2f)) * 0.5f, 2))));
                            float ribs = 0.86f + 0.14f * smoothstep(0.02f, 0.10f, fabsf(an * 1.6f - roundf(an * 1.6f)));
                            v3 cw = mix3(mix3(V(1.0f, 0.93f, 0.75f), base, smoothstep(0.05f, 0.60f, x)), mul(base, 1.0f), 0.35f); cw = mul(cw, ribs * (0.80f + 0.45f * sq));
                            cw = mix3(cw, add(mul(base, 0.06f), V(0.020f, 0.014f, 0.030f)), rim * 0.88f); cw = mix3(cw, V(1.0f, 0.97f, 0.9f), dot_); cw = mix3(cw, V(0.02f, 0.015f, 0.02f), bd);
                            o[0] += (cw.x - o[0]) * al; o[1] += (cw.y - o[1]) * al; o[2] += (cw.z - o[2]) * al; continue;
                        }
                        if (k == 4) {                        // four-pointed glint, added
                            float g = expf(-fabsf(u) * 5) * expf(-v * v * 900 / (1 + 40 * fabsf(u))) + expf(-fabsf(v) * 5) * expf(-u * u * 900 / (1 + 40 * fabsf(v))) + 1.4f * expf(-(u * u + v * v) * 90);
                            g *= q[6] * (1 - smoothstep(0.6f, 1.0f, sqrtf(u * u + v * v)));
                            o[0] += base.x * g; o[1] += base.y * g; o[2] += base.z * g; continue;
                        }
                        v /= sq;
                        if (k == 5) { float h2 = heart2(u * 0.62f, v * 0.62f + 0.54f) / 0.62f; al = 1 - smoothstep(-aa * 0.6f, aa * 0.6f, h2); hl = 1.3f * expf(-((u + .38f) * (u + .38f) + (v - .34f) * (v - .34f)) * 16) - 0.25f * smoothstep(-0.25f, 0, h2); }
                        else if (k == 2) { float w = 0.62f * sqrtf(fmaxf(0, 1 - u * u)) * (1 - 0.35f * u); al = 1 - smoothstep(-aa, aa, fabsf(v) - w); hl = 0.25f * u; }
                        else { float r = sqrtf(u * u + v * v); al = 1 - smoothstep(1 - aa * 1.5f, 1 + aa * 0.5f, r); hl = 1.6f * expf(-((u + .35f) * (u + .35f) + (v - .35f) * (v - .35f)) * 9) + 0.5f * r * r; }
                        al *= q[6]; if (al <= 0) continue;
                        o[0] += (base.x * (1 + hl) + 0.4f * fmaxf(0, hl) - o[0]) * al; o[1] += (base.y * (1 + hl) + 0.4f * fmaxf(0, hl) - o[1]) * al; o[2] += (base.z * (1 + hl) + 0.4f * fmaxf(0, hl) - o[2]) * al;
                    }
                continue;
            }
            if (q[11] > 0.5f) {
                float R = q[7] * (H * 0.5f) / (az * tanfov); if (R < 0.6f || R > 160) continue;
                float lw = fmaxf(0.9f, R * 0.13f);
                for (int yy = (int)fmaxf(0, ay - R - 2); yy <= (int)fminf(H - 1, ay + R + 2); yy++)
                    for (int xx = (int)fmaxf(0, ax - R - 2); xx <= (int)fminf(W - 1, ax + R + 2); xx++) {
                        if (az > zbuf[yy * W + xx]) continue;
                        float ex = xx + .5f - ax, ey = yy + .5f - ay, dd = sqrtf(ex * ex + ey * ey);
                        float a = expf(-(dd - R) * (dd - R) / (lw * lw)) * 0.75f + (dd < R ? 0.10f : 0);
                        float hx = ex + R * .38f, hy = ey + R * .40f;
                        a += expf(-(hx * hx + hy * hy) / (R * R * 0.035f + 0.3f)) * 1.3f;
                        float *o = hdrbuf + 3 * (yy * W + xx);
                        o[0] += col.x * a; o[1] += col.y * a; o[2] += col.z * a;
                    }
                continue;
            }
            for (int m = 0; m < (MIRROR > 0 ? 2 : 1); m++) {
            if (m && (!project(V(q[0], q[1], 2 * FLOOR_Z - q[2]), &ax, &ay, &az))) continue;
            if (!project(V(q[3], q[4], m ? 2 * FLOOR_Z - q[5] : q[5]), &bx, &by, &bz)) continue;
            if (m) { float wob = 0.010f * H * (u01(hash2(i, (int)ay / 6, 5)) - 0.5f); ax += wob; bx += wob; }
            float wpx = 0.9f * q[7] * (W / 1080.0f) * clampf(26.0f / az, 0.6f, 3.0f) * (m ? 1.7f : 1) + 0.35f;
            int x0 = (int)floorf(fminf(ax, bx) - wpx - 2), x1 = (int)ceilf(fmaxf(ax, bx) + wpx + 2), y0 = (int)floorf(fminf(ay, by) - wpx - 2), y1 = (int)ceilf(fmaxf(ay, by) + wpx + 2);
            if (x1 < 0 || y1 < 0 || x0 >= W || y0 >= H || (float)(x1 - x0) * (y1 - y0) > 400000) continue;
            x0 = x0 < 0 ? 0 : x0; y0 = y0 < 0 ? 0 : y0; x1 = x1 >= W ? W - 1 : x1; y1 = y1 >= H ? H - 1 : y1;
            float dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy + 1e-6f, near = fminf(1.f, az / 6.f);
            for (int yy = y0; yy <= y1; yy++)
                for (int xx = x0; xx <= x1; xx++) {
                    float t = clampf(((xx + 0.5f - ax) * dx + (yy + 0.5f - ay) * dy) / l2, 0, 1);
                    float ex = ax + dx * t - (xx + 0.5f), ey = ay + dy * t - (yy + 0.5f), dd = sqrtf(ex * ex + ey * ey);
                    float a = 1 - smoothstep(wpx * 0.5f, wpx * 0.5f + 1.0f + wpx * 0.3f, dd);
                    if (a <= 0 || (m ? !wet[yy * W + xx] : az + (bz - az) * t > zbuf[yy * W + xx])) continue;
                    a *= (1 - t) * (1 - t) * near * (m ? MIRROR : 1);
                    float *o = hdrbuf + 3 * (yy * W + xx);
                    o[0] += col.x * a; o[1] += col.y * a; o[2] += col.z * a;
                }
            }
        }

        #pragma omp parallel for
        for (int y = 0; y < qh; y++)
            for (int x = 0; x < qw; x++) {
                float a[3] = {0, 0, 0};
                for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) { float *p = hdrbuf + 3 * ((4 * y + j) * W + 4 * x + i); for (int c = 0; c < 3; c++) a[c] += p[c]; }
                for (int c = 0; c < 3; c++) { float v = a[c] / 16 - BLOOM_T; v = v > 0 ? v : 0; q1[3 * (y * qw + x) + c] = v; q2[3 * (y * qw + x) + c] = v; }
            }
        gblur(q1, qw, qh, 2.5f * W / 1080.f);
        gblur(q2, qw, qh, 11.f * W / 1080.f);

        #pragma omp parallel for
        for (int y = 0; y < H; y++)
            for (int x = 0; x < W; x++) {
                float fx = (x + 0.5f) / 4 - 0.5f, fy = (y + 0.5f) / 4 - 0.5f, b[3] = {0, 0, 0};
                int ix = (int)floorf(fx), iy = (int)floorf(fy);
                float ax = fx - ix, ay = fy - iy;
                for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) {
                    int xx = clampf(ix + i, 0, qw - 1), yy = clampf(iy + j, 0, qh - 1);
                    float w = (i ? ax : 1 - ax) * (j ? ay : 1 - ay);
                    for (int c = 0; c < 3; c++) b[c] += w * (0.55f * q1[3 * (yy * qw + xx) + c] + 0.75f * q2[3 * (yy * qw + xx) + c]);
                }
                float vx = (x + 0.5f) / W - 0.5f, vy = (y + 0.5f) / H - 0.5f;
                float vig = 1 - VIG * powf(vx * vx * 1.6f + vy * vy * 0.9f, 1.15f) * 1.6f, dith = (u01(hash2(x, y, f)) - 0.5f) / 255.f;
                for (int c = 0; c < 3; c++) {
                    float v = aces((hdrbuf[3 * (y * W + x) + c] + b[c] * BLOOM) * vig);
                    v = v <= 0.0031308f ? 12.92f * v : 1.055f * powf(v, 1 / 2.4f) - 0.055f;
                    out[3 * (y * W + x) + c] = (uint8_t)(clampf(v + dith, 0, 1) * 255.f + 0.5f);
                }
            }
        fwrite(out, 1, 3 * W * H, stdout);
        fflush(stdout);
    }
    return 0;
}
