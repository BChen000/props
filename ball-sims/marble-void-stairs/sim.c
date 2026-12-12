// Marble physics for the void shaft: soft-contact spheres (spring, damper, Coulomb friction, spin) against
// boxes, capsules and the four shaft walls (with door holes). Doors emit marbles.
// usage: sim scene.txt out_dir fps duration k dt e_wood e_ball e_wall mu_wood mu_ball mu_metal gamma_t roll_damp kill_z seed
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

#define MAXB 512
#define MAXC 1024
#define MAXN 4096
#define MAXD 16
#define TS 16384

typedef struct { double c[3], a[3][3], h[3]; int mat; double lo[3], hi[3]; } Box;
typedef struct { double a[3], b[3], r; int mat; double lo[3], hi[3]; } Cap;
typedef struct { int wall; double u0, u1, zb, h, depth, t0, dur, burst, rate, speed; int pal; double acc, kill; } Door;
typedef struct { int wall; double u0, u1, z0, z1; } Hole;

static Box B[MAXB]; static int nb;
static Cap C[MAXC]; static int nc;
static Door D[MAXD]; static int nd;
static Hole HO[MAXD]; static int nh;
static int npal[8];
static double S, ZTOP, R;

static double X[MAXN][3], V[MAXN][3], W[MAXN][3], F[MAXN][3], T[MAXN][3];
static int act[MAXN], col_pal[MAXN], col_idx[MAXN]; static double t_spawn[MAXN], killz[MAXN];
static int N;
static int prevS[MAXN][6], nprevS[MAXN], curS[MAXN][6], ncurS[MAXN];
static int prevB[MAXN][14], nprevB[MAXN], curB[MAXN][14], ncurB[MAXN];

static double K, DT, E_WOOD, E_BALL, E_WALL, MU_WOOD, MU_BALL, MU_METAL, GT, ROLLD, KILLZ;
static double CW, CB, CWL;  // damping coefficients

// static grid
static double g0[3], gc = 0.25; static int gd[3];
static int *gstart, *glist;

static unsigned long long rs = 88172645463325252ULL;
static double rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return (rs >> 11) * (1.0 / 9007199254740992.0); }

static FILE *fev;

static double dot(const double *a, const double *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }

static double zeta(double e) { double l = log(e); return -l / sqrt(M_PI * M_PI + l * l); }

static void load(const char *path) {
    FILE *f = fopen(path, "r"); if (!f) { perror(path); exit(1); }
    char tag[32]; int pi = 0;
    while (fscanf(f, "%31s", tag) == 1) {
        if (!strcmp(tag, "S")) { if (fscanf(f, "%lf %lf %lf", &S, &ZTOP, &R) != 3) exit(2); }
        else if (!strcmp(tag, "box")) {
            Box *b = &B[nb]; int grain, coll;
            if (fscanf(f, "%d %d %d", &b->mat, &grain, &coll) != 3) exit(2);
            for (int i = 0; i < 3; i++) if (fscanf(f, "%lf", &b->c[i]) != 1) exit(2);
            for (int k = 0; k < 3; k++) for (int i = 0; i < 3; i++) if (fscanf(f, "%lf", &b->a[k][i]) != 1) exit(2);
            for (int i = 0; i < 3; i++) if (fscanf(f, "%lf", &b->h[i]) != 1) exit(2);
            for (int i = 0; i < 3; i++) {
                double e = 0; for (int k = 0; k < 3; k++) e += fabs(b->a[k][i]) * b->h[k];
                b->lo[i] = b->c[i] - e; b->hi[i] = b->c[i] + e;
            }
            if (coll) nb++;
        } else if (!strcmp(tag, "cap")) {
            Cap *c = &C[nc];
            if (fscanf(f, "%d %lf %lf %lf %lf %lf %lf %lf", &c->mat, &c->a[0], &c->a[1], &c->a[2], &c->b[0], &c->b[1], &c->b[2], &c->r) != 8) exit(2);
            for (int i = 0; i < 3; i++) { c->lo[i] = fmin(c->a[i], c->b[i]) - c->r; c->hi[i] = fmax(c->a[i], c->b[i]) + c->r; }
            nc++;
        } else if (!strcmp(tag, "hole")) {
            Hole *h = &HO[nh++];
            if (fscanf(f, "%d %lf %lf %lf %lf", &h->wall, &h->u0, &h->u1, &h->z0, &h->z1) != 5) exit(2);
        } else if (!strcmp(tag, "door")) {
            Door *d = &D[nd++];
            if (fscanf(f, "%d %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %d %lf", &d->wall, &d->u0, &d->u1, &d->zb, &d->h, &d->depth,
                       &d->t0, &d->dur, &d->burst, &d->rate, &d->speed, &d->pal, &d->kill) != 13) exit(2);
            d->acc = 0;
        } else if (!strcmp(tag, "pal")) {
            int n; if (fscanf(f, "%d", &n) != 1) exit(2);
            npal[pi++] = n; double x; for (int i = 0; i < 3 * n; i++) if (fscanf(f, "%lf", &x) != 1) exit(2);
        } else { int ch; while ((ch = fgetc(f)) != '\n' && ch != EOF) {} }
    }
    fclose(f);
}

static void build_grid(void) {
    double lo[3] = {-S - 1.3, -S - 1.3, 1e9}, hi[3] = {S + 1.3, S + 1.3, -1e9};
    for (int i = 0; i < nb; i++) { lo[2] = fmin(lo[2], B[i].lo[2]); hi[2] = fmax(hi[2], B[i].hi[2]); }
    for (int i = 0; i < nc; i++) { lo[2] = fmin(lo[2], C[i].lo[2]); hi[2] = fmax(hi[2], C[i].hi[2]); }
    lo[2] -= 1; hi[2] += 1;
    for (int i = 0; i < 3; i++) { g0[i] = lo[i]; gd[i] = (int)ceil((hi[i] - lo[i]) / gc) + 1; }
    int ncell = gd[0] * gd[1] * gd[2];
    int *cnt = calloc(ncell + 1, sizeof(int));
    double m = R + 0.01;
    for (int pass = 0; pass < 2; pass++) {
        if (pass == 1) {
            gstart = malloc((ncell + 1) * sizeof(int)); gstart[0] = 0;
            for (int i = 0; i < ncell; i++) gstart[i + 1] = gstart[i] + cnt[i];
            glist = malloc((gstart[ncell] + 1) * sizeof(int));
            memset(cnt, 0, (ncell + 1) * sizeof(int));
        }
        for (int o = 0; o < nb + nc; o++) {
            double *l = o < nb ? B[o].lo : C[o - nb].lo, *h = o < nb ? B[o].hi : C[o - nb].hi;
            int i0[3], i1[3];
            for (int k = 0; k < 3; k++) {
                i0[k] = (int)floor((l[k] - m - g0[k]) / gc); i1[k] = (int)floor((h[k] + m - g0[k]) / gc);
                if (i0[k] < 0) i0[k] = 0; if (i1[k] >= gd[k]) i1[k] = gd[k] - 1;
            }
            for (int z = i0[2]; z <= i1[2]; z++) for (int y = i0[1]; y <= i1[1]; y++) for (int x = i0[0]; x <= i1[0]; x++) {
                int ci = (z * gd[1] + y) * gd[0] + x;
                if (pass == 0) cnt[ci]++; else glist[gstart[ci] + cnt[ci]++] = o;
            }
        }
    }
    free(cnt);
}

static void add_event(double t, double speed, int mat, const double *p) {
    float r[6] = {(float)t, (float)speed, (float)mat, (float)p[0], (float)p[1], (float)p[2]};
    fwrite(r, sizeof(float), 6, fev);
}

// contact between sphere i and a static surface: n points from the surface to the centre
static void contact_static(int i, const double *n, double delta, int mat, int cid, double t) {
    double rel[3], wn[3];
    // velocity of the contact point: v + w x (-R n)
    wn[0] = W[i][1] * (-R * n[2]) - W[i][2] * (-R * n[1]);
    wn[1] = W[i][2] * (-R * n[0]) - W[i][0] * (-R * n[2]);
    wn[2] = W[i][0] * (-R * n[1]) - W[i][1] * (-R * n[0]);
    for (int k = 0; k < 3; k++) rel[k] = V[i][k] + wn[k];
    double vn = dot(rel, n);
    double c = mat == 0 ? CWL : CW, mu = mat == 1 ? MU_WOOD : (mat == 3 || mat == 6) ? MU_METAL : MU_WOOD;
    double fn = K * delta - c * vn; if (fn < 0) fn = 0;
    double vt[3]; for (int k = 0; k < 3; k++) vt[k] = rel[k] - vn * n[k];
    double vtl = sqrt(dot(vt, vt)), ft = 0;
    if (vtl > 1e-9) { ft = GT * vtl; if (ft > mu * fn) ft = mu * fn; }
    double Fc[3];
    for (int k = 0; k < 3; k++) Fc[k] = fn * n[k] - (vtl > 1e-9 ? ft * vt[k] / vtl : 0);
    for (int k = 0; k < 3; k++) F[i][k] += Fc[k];
    // torque = (-R n) x Fc
    T[i][0] += (-R * n[1]) * Fc[2] - (-R * n[2]) * Fc[1];
    T[i][1] += (-R * n[2]) * Fc[0] - (-R * n[0]) * Fc[2];
    T[i][2] += (-R * n[0]) * Fc[1] - (-R * n[1]) * Fc[0];
    // impact events: a contact that was not there in the previous step
    int seen = 0; for (int k = 0; k < nprevS[i]; k++) if (prevS[i][k] == cid) seen = 1;
    if (ncurS[i] < 6) curS[i][ncurS[i]++] = cid;
    if (!seen && vn < -0.3) { double p[3]; for (int k = 0; k < 3; k++) p[k] = X[i][k] - R * n[k]; add_event(t, -vn, mat, p); }
}

static void contact_pair(int i, int j, double t) {
    double d[3]; for (int k = 0; k < 3; k++) d[k] = X[i][k] - X[j][k];
    double dd = dot(d, d);
    if (dd >= 4 * R * R || dd < 1e-14) return;
    double dist = sqrt(dd), n[3]; for (int k = 0; k < 3; k++) n[k] = d[k] / dist;
    double delta = 2 * R - dist;
    double ci[3], cj[3];  // contact point velocities
    ci[0] = W[i][1] * (-R * n[2]) - W[i][2] * (-R * n[1]); ci[1] = W[i][2] * (-R * n[0]) - W[i][0] * (-R * n[2]); ci[2] = W[i][0] * (-R * n[1]) - W[i][1] * (-R * n[0]);
    cj[0] = W[j][1] * (R * n[2]) - W[j][2] * (R * n[1]); cj[1] = W[j][2] * (R * n[0]) - W[j][0] * (R * n[2]); cj[2] = W[j][0] * (R * n[1]) - W[j][1] * (R * n[0]);
    double rel[3]; for (int k = 0; k < 3; k++) rel[k] = (V[i][k] + ci[k]) - (V[j][k] + cj[k]);
    double vn = dot(rel, n);
    double fn = K * delta - CB * vn; if (fn < 0) fn = 0;
    double vt[3]; for (int k = 0; k < 3; k++) vt[k] = rel[k] - vn * n[k];
    double vtl = sqrt(dot(vt, vt)), ft = 0;
    if (vtl > 1e-9) { ft = GT * 0.5 * vtl; if (ft > MU_BALL * fn) ft = MU_BALL * fn; }
    double Fc[3]; for (int k = 0; k < 3; k++) Fc[k] = fn * n[k] - (vtl > 1e-9 ? ft * vt[k] / vtl : 0);
    for (int k = 0; k < 3; k++) { F[i][k] += Fc[k]; F[j][k] -= Fc[k]; }
    double ti[3] = {(-R * n[1]) * Fc[2] - (-R * n[2]) * Fc[1], (-R * n[2]) * Fc[0] - (-R * n[0]) * Fc[2], (-R * n[0]) * Fc[1] - (-R * n[1]) * Fc[0]};
    double tj[3] = {(R * n[1]) * (-Fc[2]) - (R * n[2]) * (-Fc[1]), (R * n[2]) * (-Fc[0]) - (R * n[0]) * (-Fc[2]), (R * n[0]) * (-Fc[1]) - (R * n[1]) * (-Fc[0])};
    for (int k = 0; k < 3; k++) { T[i][k] += ti[k]; T[j][k] += tj[k]; }
    int seen = 0; for (int k = 0; k < nprevB[i]; k++) if (prevB[i][k] == j) seen = 1;
    if (ncurB[i] < 14) curB[i][ncurB[i]++] = j;
    if (!seen && vn < -0.45) { double p[3]; for (int k = 0; k < 3; k++) p[k] = X[j][k] + R * n[k]; add_event(t, -vn, 7, p); }
}

static int in_hole(int wall, double u, double z) {
    for (int h = 0; h < nh; h++) if (HO[h].wall == wall && u > HO[h].u0 && u < HO[h].u1 && z > HO[h].z0 && z < HO[h].z1) return 1;
    return 0;
}

static void collide_static(int i, double t) {
    double *p = X[i];
    // walls: E x=+S, W x=-S, N y=+S, S y=-S
    for (int w = 0; w < 4; w++) {
        double dist, n[3] = {0, 0, 0}, u;
        if (w == 0) { dist = S - p[0]; n[0] = -1; u = p[1]; }
        else if (w == 1) { dist = p[0] + S; n[0] = 1; u = p[1]; }
        else if (w == 2) { dist = S - p[1]; n[1] = -1; u = p[0]; }
        else { dist = p[1] + S; n[1] = 1; u = p[0]; }
        if (dist < R && !in_hole(w, u, p[2])) contact_static(i, n, R - dist, 0, 100000 + w, t);
    }
    int gi[3];
    for (int k = 0; k < 3; k++) { gi[k] = (int)floor((p[k] - g0[k]) / gc); if (gi[k] < 0 || gi[k] >= gd[k]) return; }
    int ci = (gi[2] * gd[1] + gi[1]) * gd[0] + gi[0];
    for (int q = gstart[ci]; q < gstart[ci + 1]; q++) {
        int o = glist[q];
        if (o < nb) {
            Box *b = &B[o];
            double d[3] = {p[0] - b->c[0], p[1] - b->c[1], p[2] - b->c[2]}, ql[3], qc[3];
            int inside = 1;
            for (int k = 0; k < 3; k++) {
                ql[k] = dot(d, b->a[k]); qc[k] = ql[k];
                if (qc[k] > b->h[k]) { qc[k] = b->h[k]; inside = 0; } else if (qc[k] < -b->h[k]) { qc[k] = -b->h[k]; inside = 0; }
            }
            double n[3], delta;
            if (!inside) {
                double cp[3]; for (int k = 0; k < 3; k++) cp[k] = b->c[k] + qc[0] * b->a[0][k] + qc[1] * b->a[1][k] + qc[2] * b->a[2][k];
                double df[3] = {p[0] - cp[0], p[1] - cp[1], p[2] - cp[2]}, dl = sqrt(dot(df, df));
                if (dl >= R || dl < 1e-12) continue;
                for (int k = 0; k < 3; k++) n[k] = df[k] / dl;
                delta = R - dl;
            } else {
                int ax = 0; double best = 1e9;
                for (int k = 0; k < 3; k++) { double pen = b->h[k] - fabs(ql[k]); if (pen < best) { best = pen; ax = k; } }
                double sg = ql[ax] >= 0 ? 1 : -1;
                for (int k = 0; k < 3; k++) n[k] = sg * b->a[ax][k];
                delta = R + best;
            }
            contact_static(i, n, delta, b->mat, o, t);
        } else {
            Cap *c = &C[o - nb];
            double ab[3] = {c->b[0] - c->a[0], c->b[1] - c->a[1], c->b[2] - c->a[2]}, ap[3] = {p[0] - c->a[0], p[1] - c->a[1], p[2] - c->a[2]};
            double s = dot(ap, ab) / dot(ab, ab); if (s < 0) s = 0; if (s > 1) s = 1;
            double df[3] = {ap[0] - s * ab[0], ap[1] - s * ab[1], ap[2] - s * ab[2]}, dl = sqrt(dot(df, df));
            if (dl >= R + c->r || dl < 1e-12) continue;
            double n[3] = {df[0] / dl, df[1] / dl, df[2] / dl};
            contact_static(i, n, R + c->r - dl, c->mat, o, t);
        }
    }
}

// sphere hash
static int hstart[TS + 1], hcnt[TS], hidx[MAXN], hkey[MAXN][3], hcell[MAXN];
static unsigned hashc(int x, int y, int z) { return ((unsigned)(x * 73856093) ^ (unsigned)(y * 19349663) ^ (unsigned)(z * 83492791)) & (TS - 1); }
static int sorted[MAXN];

static void build_hash(void) {
    memset(hcnt, 0, sizeof(hcnt));
    double h = 2 * R;
    for (int i = 0; i < N; i++) if (act[i]) {
        for (int k = 0; k < 3; k++) hkey[i][k] = (int)floor(X[i][k] / h);
        hcell[i] = hashc(hkey[i][0], hkey[i][1], hkey[i][2]); hcnt[hcell[i]]++;
    }
    hstart[0] = 0; for (int b = 0; b < TS; b++) hstart[b + 1] = hstart[b] + hcnt[b];
    memset(hcnt, 0, sizeof(hcnt));
    for (int i = 0; i < N; i++) if (act[i]) sorted[hstart[hcell[i]] + hcnt[hcell[i]]++] = i;
}

static int overlaps_any(const double *p, int upto) {
    double h = 2 * R; int k0 = (int)floor(p[0] / h), k1 = (int)floor(p[1] / h), k2 = (int)floor(p[2] / h);
    for (int dz = -1; dz <= 1; dz++) for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) {
        unsigned b = hashc(k0 + dx, k1 + dy, k2 + dz);
        for (int q = hstart[b]; q < hstart[b + 1]; q++) {
            int j = sorted[q]; double d[3] = {p[0] - X[j][0], p[1] - X[j][1], p[2] - X[j][2]};
            if (dot(d, d) < 4.4 * R * R) return 1;
        }
    }
    for (int j = upto; j < N; j++) { double d[3] = {p[0] - X[j][0], p[1] - X[j][1], p[2] - X[j][2]}; if (dot(d, d) < 4.4 * R * R) return 1; }
    return 0;
}

static double door_rate(Door *d, double t) {
    double u = t - d->t0;
    if (u < 0 || u > d->dur) return 0;
    if (u < 0.7) return d->burst;
    if (u < 1.0) return d->burst + (d->rate - d->burst) * (u - 0.7) / 0.3;
    if (u > d->dur - 0.6) return d->rate * (d->dur - u) / 0.6;
    return d->rate;
}

static void wall_frame(int wall, double *inward, double *uax) {
    inward[0] = inward[1] = inward[2] = 0; uax[0] = uax[1] = uax[2] = 0;
    if (wall == 0) { inward[0] = -1; uax[1] = 1; } else if (wall == 1) { inward[0] = 1; uax[1] = 1; }
    else if (wall == 2) { inward[1] = -1; uax[0] = 1; } else { inward[1] = 1; uax[0] = 1; }
}

static void spawn(double t) {
    int firstnew = N;
    for (int di = 0; di < nd; di++) {
        Door *d = &D[di];
        d->acc += door_rate(d, t) * DT;
        if (d->acc > 4) d->acc = 4;
        while (d->acc >= 1 && N < MAXN) {
            double in[3], ua[3]; wall_frame(d->wall, in, ua);
            int ok = 0; double p[3];
            for (int tries = 0; tries < 6 && !ok; tries++) {
                double depth = 0.3 + rnd() * (d->depth - 0.3 - R - 0.03);
                double u = d->u0 + R + 0.02 + rnd() * (d->u1 - d->u0 - 2 * R - 0.04);
                double z = d->zb + R + 0.005 + rnd() * 0.62;
                for (int k = 0; k < 3; k++) p[k] = -in[k] * (S + depth) + ua[k] * u;
                p[2] = z;
                ok = !overlaps_any(p, firstnew);
            }
            if (!ok) break;
            int i = N++;
            double sp = d->speed * (0.8 + 0.4 * rnd());
            for (int k = 0; k < 3; k++) { X[i][k] = p[k]; V[i][k] = in[k] * sp + ua[k] * (rnd() - 0.5) * 0.6; W[i][k] = 0; }
            V[i][2] = 0.15 + rnd() * 0.45;
            act[i] = 1; t_spawn[i] = t; killz[i] = d->kill; col_pal[i] = d->pal; col_idx[i] = (int)(rnd() * npal[d->pal]) % npal[d->pal];
            nprevS[i] = nprevB[i] = 0;
            d->acc -= 1;
        }
    }
}

int main(int argc, char **argv) {
    if (argc < 17) { fprintf(stderr, "usage\n"); return 1; }
    load(argv[1]);
    const char *out = argv[2];
    double fps = atof(argv[3]), dur = atof(argv[4]);
    K = atof(argv[5]); DT = atof(argv[6]); E_WOOD = atof(argv[7]); E_BALL = atof(argv[8]); E_WALL = atof(argv[9]);
    MU_WOOD = atof(argv[10]); MU_BALL = atof(argv[11]); MU_METAL = atof(argv[12]); GT = atof(argv[13]); ROLLD = atof(argv[14]);
    KILLZ = atof(argv[15]); rs ^= (unsigned long long)atoi(argv[16]) * 2654435761ULL;
    for (int i = 0; i < 20; i++) rnd();
    CW = 2 * zeta(E_WOOD) * sqrt(K); CWL = 2 * zeta(E_WALL) * sqrt(K); CB = 2 * zeta(E_BALL) * sqrt(K * 0.5);
    build_grid();
    char path[1024];
    snprintf(path, sizeof path, "%s/events.bin", out); fev = fopen(path, "wb");
    snprintf(path, sizeof path, "%s/pos_raw.bin", out); FILE *fp = fopen(path, "wb");
    int nframes = (int)floor(dur * fps + 0.5) + 2;
    long steps = (long)ceil(dur / DT) + (long)(2 / fps / DT);
    int frame = 0; double I = 0.4 * R * R;
    static float buf[MAXN * 3];
    for (long s = 0; s <= steps && frame < nframes; s++) {
        double t = s * DT;
        if (t >= frame / fps - 1e-9) {
            int32_t hdr[1] = {N}; fwrite(hdr, 4, 1, fp);
            for (int i = 0; i < N; i++) for (int k = 0; k < 3; k++) buf[3 * i + k] = act[i] ? (float)X[i][k] : NAN;
            fwrite(buf, sizeof(float), 3 * N, fp);
            if (frame % 30 == 0) { int na = 0; for (int i = 0; i < N; i++) na += act[i]; fprintf(stderr, "t=%.1f spawned %d active %d\n", t, N, na); }
            frame++;
        }
        build_hash();
        spawn(t);
        for (int i = 0; i < N; i++) if (act[i]) { F[i][0] = F[i][1] = 0; F[i][2] = -9.81; T[i][0] = T[i][1] = T[i][2] = 0; ncurS[i] = ncurB[i] = 0; }
        double h = 2 * R;
        for (int i = 0; i < N; i++) if (act[i]) {
            collide_static(i, t);
            int k0 = (int)floor(X[i][0] / h), k1 = (int)floor(X[i][1] / h), k2 = (int)floor(X[i][2] / h);
            for (int dz = -1; dz <= 1; dz++) for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) {
                int c0 = k0 + dx, c1 = k1 + dy, c2 = k2 + dz; unsigned b = hashc(c0, c1, c2);
                for (int q = hstart[b]; q < hstart[b + 1]; q++) {
                    int j = sorted[q];
                    if (j <= i || !act[j] || hkey[j][0] != c0 || hkey[j][1] != c1 || hkey[j][2] != c2) continue;
                    contact_pair(i, j, t);
                }
            }
        }
        for (int i = 0; i < N; i++) if (act[i]) {
            for (int k = 0; k < 3; k++) { V[i][k] += F[i][k] * DT; X[i][k] += V[i][k] * DT; W[i][k] += T[i][k] / I * DT; }
            if (ncurS[i] + ncurB[i] > 0) { double f = 1 - ROLLD * DT; for (int k = 0; k < 3; k++) W[i][k] *= f; }
            nprevS[i] = ncurS[i]; memcpy(prevS[i], curS[i], sizeof(int) * ncurS[i]);
            nprevB[i] = ncurB[i]; memcpy(prevB[i], curB[i], sizeof(int) * ncurB[i]);
            if (X[i][2] < killz[i] || X[i][2] < KILLZ) act[i] = 0;
        }
    }
    fclose(fp); fclose(fev);
    snprintf(path, sizeof path, "%s/marbles.txt", out); FILE *fm = fopen(path, "w");
    for (int i = 0; i < N; i++) fprintf(fm, "%.4f %d %d\n", t_spawn[i], col_pal[i], col_idx[i]);
    fclose(fm);
    fprintf(stderr, "done: %d marbles, %d frames\n", N, frame);
    return 0;
}
