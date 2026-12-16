// Marble physics for one level of the void: soft-contact spheres of any radius (spring, damper, Coulomb friction,
// spin) against boxes, capsules, moving set pieces and the four shaft walls (with door holes).
// Gravity and air drag can change over time. One marble (the hero) can be nudged along waypoints.
// usage: sim scene.txt out_dir times.bin dt k e_wood e_ball e_wall mu_wood mu_ball mu_metal gamma_t roll_damp seed
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "mover.h"

#define MAXB 1024
#define MAXC 2048
#define MAXN 16000
#define MAXE 64
#define TS 32768
#define MAXBIG 8

typedef struct { double c[3], a[3][3], h[3]; int mat, mv; double lo[3], hi[3]; double c0[3], a0[3][3]; } Box;
typedef struct { double a[3], b[3], r; int mat, mv; double lo[3], hi[3]; double a0[3], b0[3]; } Cap;
typedef struct { double lo[3], hi[3], v[3], j[3], t0, dur, burst, tburst, rate; int pal, nmax, n, hero; double r, dens, kill, acc; } Emit;
typedef struct { int wall; double u0, u1, z0, z1; } Hole;

static Box B[MAXB]; static int nb;
static Cap C[MAXC]; static int nc;
static Emit E[MAXE]; static int ne;
static Hole HO[MAXE]; static int nh;
static Mover MV[64]; static MPose MQ[64]; static int nmv;
static int npal[64];
static double SX, SY, ZTOP, R;
static double gt_[32], gg[32], dt_[32], dc[32]; static int ng, ndr;
static double airhi[2] = {1e9, 0}, airlo[2] = {-1e9, 0};
static double st_[32], sv[32]; static int nsw;   // swirl around the z axis over time
static double part[5] = {0.75, 9.0, 0.1, 3.2, -1e9}; static int partset;   // the crowd parts around the falling hero: radius, push, dz range, only below this height
static double herodrag;
static double lane[3] = {0, 1e9, 0};   // keeps the hero near y = lane[0]
static double gw[32][6]; static int ngw, gwi; static int hero = -1;
static int mvb[MAXB], nmvb, mvc[MAXC], nmvc;

static double X[MAXN][3], V[MAXN][3], W[MAXN][3], F[MAXN][3], T[MAXN][3], RA[MAXN], MA[MAXN], Q[MAXN][4];
static unsigned char act[MAXN]; static int col_pal[MAXN], col_idx[MAXN], em_i[MAXN]; static double t_spawn[MAXN], killz[MAXN];
static int big[MAXBIG], nbig;
static int N;
static int prevS[MAXN][8], nprevS[MAXN], curS[MAXN][8], ncurS[MAXN];
static int prevB[MAXN][16], nprevB[MAXN], curB[MAXN][16], ncurB[MAXN];

static double K, DT, E_WOOD, E_BALL, E_WALL, MU_WOOD, MU_BALL, MU_METAL, GT, ROLLD;
static double ZW, ZB, ZWL, ZBN, EBN = 0.9;

static double g0[3], gc = 0.25; static int gd[3];
static int *gstart, *glist;

static unsigned long long rs = 88172645463325252ULL;
static double rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return (rs >> 11) * (1.0 / 9007199254740992.0); }
static FILE *fev;
static inline double dot(const double *a, const double *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
static double zeta(double e) { double l = log(e); return -l / sqrt(M_PI * M_PI + l * l); }
static void need(int got, int want) { if (got != want) { fprintf(stderr, "bad scene file\n"); exit(2); } }

static void bb_box(Box *b) {
    for (int i = 0; i < 3; i++) { double e = 0; for (int k = 0; k < 3; k++) e += fabs(b->a[k][i]) * b->h[k]; b->lo[i] = b->c[i] - e; b->hi[i] = b->c[i] + e; }
}
static void bb_cap(Cap *c) { for (int i = 0; i < 3; i++) { c->lo[i] = fmin(c->a[i], c->b[i]) - c->r; c->hi[i] = fmax(c->a[i], c->b[i]) + c->r; } }

static void load(const char *path) {
    FILE *f = fopen(path, "r"); if (!f) { perror(path); exit(1); }
    char tag[32]; int pi = 0; double z0, z1, cr, cg, cb;
    while (fscanf(f, "%31s", tag) == 1) {
        if (!strcmp(tag, "S")) need(fscanf(f, "%lf %lf %lf %lf %lf %lf", &SX, &SY, &ZTOP, &R, &z0, &z1), 6);
        else if (!strcmp(tag, "box")) {
            Box *b = &B[nb]; int grain, coll;
            need(fscanf(f, "%d %d %d %d %lf %lf %lf", &b->mat, &grain, &coll, &b->mv, &cr, &cg, &cb), 7);
            for (int i = 0; i < 3; i++) need(fscanf(f, "%lf", &b->c[i]), 1);
            for (int k = 0; k < 3; k++) for (int i = 0; i < 3; i++) need(fscanf(f, "%lf", &b->a[k][i]), 1);
            for (int i = 0; i < 3; i++) need(fscanf(f, "%lf", &b->h[i]), 1);
            memcpy(b->c0, b->c, sizeof b->c); memcpy(b->a0, b->a, sizeof b->a); bb_box(b);
            if (coll) { if (b->mv >= 0) mvb[nmvb++] = nb; nb++; }
        } else if (!strcmp(tag, "cap")) {
            Cap *c = &C[nc];
            need(fscanf(f, "%d %d %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf", &c->mat, &c->mv, &cr, &cg, &cb, &c->a[0], &c->a[1], &c->a[2], &c->b[0], &c->b[1], &c->b[2], &c->r), 12);
            memcpy(c->a0, c->a, sizeof c->a); memcpy(c->b0, c->b, sizeof c->b); bb_cap(c);
            if (c->mv >= 0) mvc[nmvc++] = nc;
            nc++;
        } else if (!strcmp(tag, "hole")) { Hole *h = &HO[nh++]; need(fscanf(f, "%d %lf %lf %lf %lf", &h->wall, &h->u0, &h->u1, &h->z0, &h->z1), 5); }
        else if (!strcmp(tag, "emit")) {
            Emit *e = &E[ne++];
            need(fscanf(f, "%lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %d %lf %lf %lf %d %d", &e->lo[0], &e->hi[0], &e->lo[1], &e->hi[1], &e->lo[2], &e->hi[2],
                        &e->v[0], &e->v[1], &e->v[2], &e->j[0], &e->j[1], &e->j[2], &e->t0, &e->dur, &e->burst, &e->tburst, &e->rate, &e->pal, &e->r, &e->dens, &e->kill, &e->nmax, &e->hero), 23);
        } else if (!strcmp(tag, "mover")) {
            Mover *m = &MV[nmv++];
            need(fscanf(f, "%d %lf %lf %lf %lf %lf %lf %lf %lf %lf", &m->type, &m->piv[0], &m->piv[1], &m->piv[2], &m->ax[0], &m->ax[1], &m->ax[2], &m->p[0], &m->p[1], &m->p[2]), 10);
        } else if (!strcmp(tag, "grav")) { need(fscanf(f, "%lf %lf", &gt_[ng], &gg[ng]), 2); ng++; }
        else if (!strcmp(tag, "drag")) { need(fscanf(f, "%lf %lf", &dt_[ndr], &dc[ndr]), 2); ndr++; }
        else if (!strcmp(tag, "swirl")) { need(fscanf(f, "%lf %lf", &st_[nsw], &sv[nsw]), 2); nsw++; }
        else if (!strcmp(tag, "part")) need(fscanf(f, "%lf %lf %lf %lf %lf", &part[0], &part[1], &part[2], &part[3], &part[4]), 5);
        else if (!strcmp(tag, "herodrag")) need(fscanf(f, "%lf", &herodrag), 1);
        else if (!strcmp(tag, "lane")) need(fscanf(f, "%lf %lf %lf", &lane[0], &lane[1], &lane[2]), 3);
        else if (!strcmp(tag, "bouncy")) need(fscanf(f, "%lf", &EBN), 1);
        else if (!strcmp(tag, "airhi")) need(fscanf(f, "%lf %lf", &airhi[0], &airhi[1]), 2);
        else if (!strcmp(tag, "airlo")) need(fscanf(f, "%lf %lf", &airlo[0], &airlo[1]), 2);
        else if (!strcmp(tag, "guide")) { need(fscanf(f, "%lf %lf %lf %lf %lf %lf", &gw[ngw][0], &gw[ngw][1], &gw[ngw][2], &gw[ngw][3], &gw[ngw][4], &gw[ngw][5]), 6); ngw++; }
        else if (!strcmp(tag, "pal")) { int n; need(fscanf(f, "%d", &n), 1); npal[pi++] = n; }
        else { int ch; while ((ch = fgetc(f)) != '\n' && ch != EOF) {} }
    }
    fclose(f);
}

static double table(const double *t, const double *v, int n, double x, double def) {
    if (!n) return def;
    if (x <= t[0]) return v[0];
    for (int i = 0; i + 1 < n; i++) if (x < t[i + 1]) return v[i] + (v[i + 1] - v[i]) * (x - t[i]) / (t[i + 1] - t[i]);
    return v[n - 1];
}

static void build_grid(void) {
    double lo[3] = {-SX - 3.4, -SY - 3.4, 1e9}, hi[3] = {SX + 3.4, SY + 3.4, -1e9};
    for (int i = 0; i < nb; i++) if (B[i].mv < 0) { lo[2] = fmin(lo[2], B[i].lo[2]); hi[2] = fmax(hi[2], B[i].hi[2]); }
    for (int i = 0; i < nc; i++) if (C[i].mv < 0) { lo[2] = fmin(lo[2], C[i].lo[2]); hi[2] = fmax(hi[2], C[i].hi[2]); }
    if (lo[2] > hi[2]) lo[2] = hi[2] = 0;
    lo[2] -= 1; hi[2] += 1;
    for (int i = 0; i < 3; i++) { g0[i] = lo[i]; gd[i] = (int)ceil((hi[i] - lo[i]) / gc) + 1; }
    long ncell = (long)gd[0] * gd[1] * gd[2];
    int *cnt = calloc(ncell + 1, sizeof(int));
    double m = 1.2 * R + 0.01;
    for (int pass = 0; pass < 2; pass++) {
        if (pass == 1) {
            gstart = malloc((ncell + 1) * sizeof(int)); gstart[0] = 0;
            for (long i = 0; i < ncell; i++) gstart[i + 1] = gstart[i] + cnt[i];
            glist = malloc((gstart[ncell] + 1) * sizeof(int));
            memset(cnt, 0, (ncell + 1) * sizeof(int));
        }
        for (int o = 0; o < nb + nc; o++) {
            if ((o < nb ? B[o].mv : C[o - nb].mv) >= 0) continue;
            double *l = o < nb ? B[o].lo : C[o - nb].lo, *h = o < nb ? B[o].hi : C[o - nb].hi;
            int i0[3], i1[3];
            for (int k = 0; k < 3; k++) {
                i0[k] = (int)floor((l[k] - m - g0[k]) / gc); i1[k] = (int)floor((h[k] + m - g0[k]) / gc);
                if (i0[k] < 0) i0[k] = 0; if (i1[k] >= gd[k]) i1[k] = gd[k] - 1;
            }
            for (int z = i0[2]; z <= i1[2]; z++) for (int y = i0[1]; y <= i1[1]; y++) for (int x = i0[0]; x <= i1[0]; x++) {
                if (o < nb) {  // skip cells that a slanted box doesn't reach
                    Box *b = &B[o]; double cc[3] = {g0[0] + (x + .5) * gc - b->c[0], g0[1] + (y + .5) * gc - b->c[1], g0[2] + (z + .5) * gc - b->c[2]}, dd = 0;
                    for (int k = 0; k < 3; k++) { double q = fabs(dot(cc, b->a[k])) - b->h[k]; if (q > 0) dd += q * q; }
                    if (sqrt(dd) > m + gc * 0.8661) continue;
                }
                long ci = ((long)z * gd[1] + y) * gd[0] + x;
                if (pass == 0) cnt[ci]++; else glist[gstart[ci] + cnt[ci]++] = o;
            }
        }
    }
    free(cnt);
}

static void add_event(double t, double speed, int mat, const double *p, double r) {
    float e[7] = {(float)t, (float)speed, (float)mat, (float)p[0], (float)p[1], (float)p[2], (float)r};
    fwrite(e, sizeof(float), 7, fev);
}

static const double ZERO[3] = {0, 0, 0};
static void contact_surf(int i, const double *n, double delta, int mat, int cid, const double *vs, double t) {
    double rel[3], wn[3], Ri = RA[i], m = MA[i];
    wn[0] = W[i][1] * (-Ri * n[2]) - W[i][2] * (-Ri * n[1]);
    wn[1] = W[i][2] * (-Ri * n[0]) - W[i][0] * (-Ri * n[2]);
    wn[2] = W[i][0] * (-Ri * n[1]) - W[i][1] * (-Ri * n[0]);
    for (int k = 0; k < 3; k++) rel[k] = V[i][k] + wn[k] - vs[k];
    double vn = dot(rel, n), kk = K * m;
    double c = 2 * (mat == 0 ? ZWL : mat == 9 ? ZBN : ZW) * sqrt(K) * m, mu = (mat == 3 || mat == 6) ? MU_METAL : MU_WOOD;
    double fn = kk * delta - c * vn; if (fn < 0) fn = 0;
    double vt[3]; for (int k = 0; k < 3; k++) vt[k] = rel[k] - vn * n[k];
    double vtl = sqrt(dot(vt, vt)), ft = 0;
    if (vtl > 1e-9) { ft = GT * m * vtl; if (ft > mu * fn) ft = mu * fn; }
    double Fc[3];
    for (int k = 0; k < 3; k++) Fc[k] = fn * n[k] - (vtl > 1e-9 ? ft * vt[k] / vtl : 0);
    for (int k = 0; k < 3; k++) F[i][k] += Fc[k];
    T[i][0] += (-Ri * n[1]) * Fc[2] - (-Ri * n[2]) * Fc[1];
    T[i][1] += (-Ri * n[2]) * Fc[0] - (-Ri * n[0]) * Fc[2];
    T[i][2] += (-Ri * n[0]) * Fc[1] - (-Ri * n[1]) * Fc[0];
    int seen = 0; for (int k = 0; k < nprevS[i]; k++) if (prevS[i][k] == cid) seen = 1;
    if (ncurS[i] < 8) curS[i][ncurS[i]++] = cid;
    if (!seen && vn < -0.3) { double p[3]; for (int k = 0; k < 3; k++) p[k] = X[i][k] - Ri * n[k]; add_event(t, -vn, mat, p, Ri); }
}

static void contact_pair(int i, int j, double t) {
    double d[3]; for (int k = 0; k < 3; k++) d[k] = X[i][k] - X[j][k];
    double dd = dot(d, d), Ri = RA[i], Rj = RA[j], rs_ = Ri + Rj;
    if (dd >= rs_ * rs_ || dd < 1e-14) return;
    double dist = sqrt(dd), n[3]; for (int k = 0; k < 3; k++) n[k] = d[k] / dist;
    double delta = rs_ - dist, me = MA[i] * MA[j] / (MA[i] + MA[j]);
    double ci[3], cj[3];
    ci[0] = W[i][1] * (-Ri * n[2]) - W[i][2] * (-Ri * n[1]); ci[1] = W[i][2] * (-Ri * n[0]) - W[i][0] * (-Ri * n[2]); ci[2] = W[i][0] * (-Ri * n[1]) - W[i][1] * (-Ri * n[0]);
    cj[0] = W[j][1] * (Rj * n[2]) - W[j][2] * (Rj * n[1]); cj[1] = W[j][2] * (Rj * n[0]) - W[j][0] * (Rj * n[2]); cj[2] = W[j][0] * (Rj * n[1]) - W[j][1] * (Rj * n[0]);
    double rel[3]; for (int k = 0; k < 3; k++) rel[k] = (V[i][k] + ci[k]) - (V[j][k] + cj[k]);
    double vn = dot(rel, n), kk = 2 * K * me;
    double fn = kk * delta - 2 * ZB * sqrt(kk * me) * vn; if (fn < 0) fn = 0;
    double vt[3]; for (int k = 0; k < 3; k++) vt[k] = rel[k] - vn * n[k];
    double vtl = sqrt(dot(vt, vt)), ft = 0;
    if (vtl > 1e-9) { ft = GT * me * vtl; if (ft > MU_BALL * fn) ft = MU_BALL * fn; }
    double Fc[3]; for (int k = 0; k < 3; k++) Fc[k] = fn * n[k] - (vtl > 1e-9 ? ft * vt[k] / vtl : 0);
    for (int k = 0; k < 3; k++) { F[i][k] += Fc[k]; F[j][k] -= Fc[k]; }
    double cr[3] = {n[1] * Fc[2] - n[2] * Fc[1], n[2] * Fc[0] - n[0] * Fc[2], n[0] * Fc[1] - n[1] * Fc[0]};
    for (int k = 0; k < 3; k++) { T[i][k] -= Ri * cr[k]; T[j][k] -= Rj * cr[k]; }
    int seen = 0; for (int k = 0; k < nprevB[i]; k++) if (prevB[i][k] == j) { seen = 1; break; }
    if (ncurB[i] < 16) curB[i][ncurB[i]++] = j;
    if (!seen && vn < -0.45 && (Ri + Rj < 3 * R || vn < -0.8)) { double p[3]; for (int k = 0; k < 3; k++) p[k] = X[j][k] + Rj * n[k]; add_event(t, -vn, 7, p, fmin(Ri, Rj)); }
}

static int in_hole(int wall, double u, double z) {
    for (int h = 0; h < nh; h++) if (HO[h].wall == wall && u > HO[h].u0 && u < HO[h].u1 && z > HO[h].z0 && z < HO[h].z1) return 1;
    return 0;
}

static void hit_box(int i, int o, double t) {
    Box *b = &B[o]; double *p = X[i], Ri = RA[i];
    double d[3] = {p[0] - b->c[0], p[1] - b->c[1], p[2] - b->c[2]}, ql[3], qc[3]; int inside = 1;
    for (int k = 0; k < 3; k++) {
        ql[k] = dot(d, b->a[k]); if (ql[k] > b->h[k] + Ri || ql[k] < -b->h[k] - Ri) return;
        qc[k] = ql[k];
        if (qc[k] > b->h[k]) { qc[k] = b->h[k]; inside = 0; } else if (qc[k] < -b->h[k]) { qc[k] = -b->h[k]; inside = 0; }
    }
    double n[3], delta, cp[3];
    for (int k = 0; k < 3; k++) cp[k] = b->c[k] + qc[0] * b->a[0][k] + qc[1] * b->a[1][k] + qc[2] * b->a[2][k];
    if (!inside) {
        double df[3] = {p[0] - cp[0], p[1] - cp[1], p[2] - cp[2]}, dl = sqrt(dot(df, df));
        if (dl >= Ri || dl < 1e-12) return;
        for (int k = 0; k < 3; k++) n[k] = df[k] / dl;
        delta = Ri - dl;
    } else {
        int ax = 0; double best = 1e9;
        for (int k = 0; k < 3; k++) { double pen = b->h[k] - fabs(ql[k]); if (pen < best) { best = pen; ax = k; } }
        double sg = ql[ax] >= 0 ? 1 : -1;
        for (int k = 0; k < 3; k++) n[k] = sg * b->a[ax][k];
        delta = fmin(Ri + best, 0.06);
    }
    double vs[3] = {0, 0, 0};
    if (b->mv >= 0) mover_vel(&MV[b->mv], &MQ[b->mv], cp, vs);
    contact_surf(i, n, delta, b->mat, o, vs, t);
}

static void hit_cap(int i, int q, double t) {
    Cap *c = &C[q]; double *p = X[i], Ri = RA[i];
    double ab[3] = {c->b[0] - c->a[0], c->b[1] - c->a[1], c->b[2] - c->a[2]}, ap[3] = {p[0] - c->a[0], p[1] - c->a[1], p[2] - c->a[2]};
    double s = dot(ap, ab) / (dot(ab, ab) + 1e-12); if (s < 0) s = 0; if (s > 1) s = 1;
    double df[3] = {ap[0] - s * ab[0], ap[1] - s * ab[1], ap[2] - s * ab[2]}, d2 = dot(df, df), rr = Ri + c->r;
    if (d2 >= rr * rr || d2 < 1e-20) return;
    double dl = sqrt(d2), n[3] = {df[0] / dl, df[1] / dl, df[2] / dl}, vs[3] = {0, 0, 0};
    if (c->mv >= 0) { double cp[3]; for (int k = 0; k < 3; k++) cp[k] = p[k] - n[k] * Ri; mover_vel(&MV[c->mv], &MQ[c->mv], cp, vs); }
    contact_surf(i, n, rr - dl, c->mat, MAXB + q, vs, t);
}

static void collide_static(int i, double t) {
    double *p = X[i], Ri = RA[i];
    for (int w = 0; w < 4; w++) {
        double dist, n[3] = {0, 0, 0}, u;
        if (w == 0) { dist = SX - p[0]; n[0] = -1; u = p[1]; }
        else if (w == 1) { dist = p[0] + SX; n[0] = 1; u = p[1]; }
        else if (w == 2) { dist = SY - p[1]; n[1] = -1; u = p[0]; }
        else { dist = p[1] + SY; n[1] = 1; u = p[0]; }
        if (dist < Ri && !in_hole(w, u, p[2])) contact_surf(i, n, fmin(Ri - dist, 0.06), 0, 100000 + w, ZERO, t);
    }
    for (int q = 0; q < nmvb; q++) { Box *b = &B[mvb[q]]; if (p[0] > b->lo[0] - Ri && p[0] < b->hi[0] + Ri && p[2] > b->lo[2] - Ri && p[2] < b->hi[2] + Ri && p[1] > b->lo[1] - Ri && p[1] < b->hi[1] + Ri) hit_box(i, mvb[q], t); }
    for (int q = 0; q < nmvc; q++) { Cap *b = &C[mvc[q]]; if (p[0] > b->lo[0] - Ri && p[0] < b->hi[0] + Ri && p[2] > b->lo[2] - Ri && p[2] < b->hi[2] + Ri && p[1] > b->lo[1] - Ri && p[1] < b->hi[1] + Ri) hit_cap(i, mvc[q], t); }
    if (Ri > 1.2 * R) {
        for (int o = 0; o < nb; o++) if (B[o].mv < 0) hit_box(i, o, t);
        for (int o = 0; o < nc; o++) if (C[o].mv < 0) hit_cap(i, o, t);
        return;
    }
    int gi[3];
    for (int k = 0; k < 3; k++) { gi[k] = (int)floor((p[k] - g0[k]) / gc); if (gi[k] < 0 || gi[k] >= gd[k]) return; }
    long ci = ((long)gi[2] * gd[1] + gi[1]) * gd[0] + gi[0];
    for (int q = gstart[ci]; q < gstart[ci + 1]; q++) { int o = glist[q]; if (o < nb) hit_box(i, o, t); else hit_cap(i, o - nb, t); }
}

#define SKIN 0.03
static double HC;  // hash cell
static int hstart[TS + 1], hcnt[TS], hkey[MAXN][3], hcell[MAXN], sorted[MAXN];
static inline unsigned hashc(int x, int y, int z) { return ((unsigned)(x * 73856093) ^ (unsigned)(y * 19349663) ^ (unsigned)(z * 83492791)) & (TS - 1); }
static int is_big(int i);
static int is_big(int i) { return RA[i] > 1.2 * R; }
static void build_hash(void) {
    memset(hcnt, 0, sizeof(hcnt));
    for (int i = 0; i < N; i++) if (act[i] && !is_big(i)) {
        for (int k = 0; k < 3; k++) hkey[i][k] = (int)floor(X[i][k] / HC);
        hcell[i] = hashc(hkey[i][0], hkey[i][1], hkey[i][2]); hcnt[hcell[i]]++;
    }
    hstart[0] = 0; for (int b = 0; b < TS; b++) hstart[b + 1] = hstart[b] + hcnt[b];
    memset(hcnt, 0, sizeof(hcnt));
    for (int i = 0; i < N; i++) if (act[i] && !is_big(i)) sorted[hstart[hcell[i]] + hcnt[hcell[i]]++] = i;
}
#define SKIN 0.03
static int nbs[MAXN + 1], *nbl, nbcap; static double moved = 1e9; static int listN;
static void build_list(void) {   // pairs that can touch before anything has moved half a skin
    build_hash(); int n = 0;
    for (int i = 0; i < N; i++) {
        nbs[i] = n; if (!act[i] || is_big(i)) continue;
        if (n + 400 > nbcap) { nbcap = 2 * nbcap + 100000; nbl = realloc(nbl, sizeof(int) * nbcap); }
        for (int dz = -1; dz <= 1; dz++) for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) {
            int c0 = hkey[i][0] + dx, c1 = hkey[i][1] + dy, c2 = hkey[i][2] + dz; unsigned b = hashc(c0, c1, c2);
            for (int q = hstart[b]; q < hstart[b + 1]; q++) {
                int j = sorted[q]; if (j <= i || hkey[j][0] != c0 || hkey[j][1] != c1 || hkey[j][2] != c2) continue;
                double d[3] = {X[i][0] - X[j][0], X[i][1] - X[j][1], X[i][2] - X[j][2]}, s = RA[i] + RA[j] + SKIN;
                if (dot(d, d) < s * s && n < nbcap) nbl[n++] = j;
            }
        }
    }
    nbs[N] = n; listN = N; moved = 0;
}
static int overlaps_any(const double *p, double r, int upto) {
    int k0 = (int)floor(p[0] / HC), k1 = (int)floor(p[1] / HC), k2 = (int)floor(p[2] / HC);
    for (int dz = -1; dz <= 1; dz++) for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) {
        unsigned b = hashc(k0 + dx, k1 + dy, k2 + dz);
        for (int q = hstart[b]; q < hstart[b + 1]; q++) {
            int j = sorted[q]; double d[3] = {p[0] - X[j][0], p[1] - X[j][1], p[2] - X[j][2]}, s = (r + RA[j]) * 1.04;
            if (dot(d, d) < s * s) return 1;
        }
    }
    for (int j = upto; j < N; j++) { double d[3] = {p[0] - X[j][0], p[1] - X[j][1], p[2] - X[j][2]}, s = (r + RA[j]) * 1.04; if (dot(d, d) < s * s) return 1; }
    for (int q = 0; q < nbig; q++) { int j = big[q]; if (!act[j]) continue; double d[3] = {p[0] - X[j][0], p[1] - X[j][1], p[2] - X[j][2]}, s = (r + RA[j]); if (dot(d, d) < s * s) return 1; }
    return 0;
}

static double emit_rate(Emit *d, double t) {
    double u = t - d->t0;
    if (u < 0 || u > d->dur) return 0;
    if (u < d->tburst) return d->burst;
    if (u < d->tburst + 0.3) return d->burst + (d->rate - d->burst) * (u - d->tburst) / 0.3;
    if (u > d->dur - 0.6 && d->dur > 1.5) return d->rate * (d->dur - u) / 0.6;
    return d->rate;
}

static void spawn(double t) {
    int firstnew = N;
    for (int ei = 0; ei < ne; ei++) {
        Emit *e = &E[ei];
        double rate = emit_rate(e, t);
        if (rate <= 0) continue;
        e->acc += rate * DT;
        if (e->acc > 6) e->acc = 6;
        while (e->acc >= 1 && N < MAXN && e->n < e->nmax) {
            double p[3]; int ok = 0;
            for (int tries = 0; tries < 8 && !ok; tries++) {
                for (int k = 0; k < 3; k++) p[k] = e->lo[k] + (e->hi[k] - e->lo[k]) * rnd();
                ok = e->nmax == 1 || !overlaps_any(p, e->r, firstnew);
            }
            if (!ok) break;
            int i = N++; e->n++;
            double sp = e->hero || e->nmax == 1 || (e->lo[0] == e->hi[0] && e->lo[1] == e->hi[1]) ? 1 : 0.8 + 0.4 * rnd();
            for (int k = 0; k < 3; k++) { X[i][k] = p[k]; V[i][k] = e->v[k] * sp + e->j[k] * (rnd() - 0.5) * 2; W[i][k] = 0; Q[i][k] = 0; }
            Q[i][3] = 1; RA[i] = e->r; MA[i] = pow(e->r / R, 3) * e->dens;
            act[i] = 1; t_spawn[i] = t; killz[i] = e->kill; col_pal[i] = e->pal; col_idx[i] = (int)(rnd() * npal[e->pal]) % npal[e->pal]; em_i[i] = ei;
            nprevS[i] = nprevB[i] = 0;
            if (is_big(i) && nbig < MAXBIG) big[nbig++] = i;
            if (e->hero) hero = i;
            e->acc -= 1;
        }
    }
}

static void pose_movers(double t) {
    for (int m = 0; m < nmv; m++) mover_pose(&MV[m], t, &MQ[m]);
    for (int q = 0; q < nmvb; q++) {
        Box *b = &B[mvb[q]]; Mover *m = &MV[b->mv]; MPose *o = &MQ[b->mv];
        mover_pt(m, o, b->c0, b->c); double s = sin(o->ang), c = cos(o->ang);
        for (int k = 0; k < 3; k++) rot_axis(m->ax, s, c, b->a0[k], b->a[k]);
        bb_box(b);
    }
    for (int q = 0; q < nmvc; q++) { Cap *c = &C[mvc[q]]; mover_pt(&MV[c->mv], &MQ[c->mv], c->a0, c->a); mover_pt(&MV[c->mv], &MQ[c->mv], c->b0, c->b); bb_cap(c); }
}

int main(int argc, char **argv) {
    if (argc < 15) { fprintf(stderr, "usage\n"); return 1; }
    load(argv[1]); const char *out = argv[2];
    FILE *ft = fopen(argv[3], "rb"); fseek(ft, 0, SEEK_END); int nframes = ftell(ft) / 8; fseek(ft, 0, SEEK_SET);
    double *times = malloc(8 * nframes); if ((int)fread(times, 8, nframes, ft) != nframes) return 3; fclose(ft);
    DT = atof(argv[4]); K = atof(argv[5]); E_WOOD = atof(argv[6]); E_BALL = atof(argv[7]); E_WALL = atof(argv[8]);
    MU_WOOD = atof(argv[9]); MU_BALL = atof(argv[10]); MU_METAL = atof(argv[11]); GT = atof(argv[12]); ROLLD = atof(argv[13]);
    rs ^= (unsigned long long)atoi(argv[14]) * 2654435761ULL;
    for (int i = 0; i < 20; i++) rnd();
    ZW = zeta(E_WOOD); ZBN = zeta(EBN); ZWL = zeta(E_WALL); ZB = zeta(E_BALL); HC = 2 * R + SKIN;
    build_grid();
    char path[1024];
    snprintf(path, sizeof path, "%s/events.bin", out); fev = fopen(path, "wb");
    snprintf(path, sizeof path, "%s/pos_raw.bin", out); FILE *fp = fopen(path, "wb");
    snprintf(path, sizeof path, "%s/rot.bin", out); FILE *fr = fopen(path, "wb");
    int frame = 0; static float buf[MAXN * 3];
    for (long s = 0; frame < nframes; s++) {
        double t = s * DT;
        while (frame < nframes && t >= times[frame] - 1e-9) {
            int32_t hdr[1] = {N}; fwrite(hdr, 4, 1, fp);
            for (int i = 0; i < N; i++) for (int k = 0; k < 3; k++) buf[3 * i + k] = act[i] ? (float)X[i][k] : NAN;
            fwrite(buf, sizeof(float), 3 * N, fp);
            float rq[MAXBIG * 5]; memset(rq, 0, sizeof rq);
            for (int q = 0; q < MAXBIG; q++) { rq[5 * q] = q < nbig ? (float)big[q] : -1.f; for (int k = 0; k < 4; k++) rq[5 * q + 1 + k] = q < nbig ? (float)Q[big[q]][k] : 0; }
            fwrite(rq, sizeof(float), MAXBIG * 5, fr);
            if (frame % 150 == 0) { int na = 0; for (int i = 0; i < N; i++) na += act[i]; fprintf(stderr, "t=%.1f spawned %d active %d\n", t, N, na); }
            frame++;
        }
        if (nmv) pose_movers(t);
        int spawning = 0; for (int e = 0; e < ne; e++) if (emit_rate(&E[e], t) > 0 && E[e].n < E[e].nmax) spawning = 1;
        int before = N;
        if (spawning) { static int since = 0; if (++since >= 1) { build_hash(); since = 0; } spawn(t); }
        if (N != before || moved > 0.5 * SKIN) build_list();
        double g = table(gt_, gg, ng, t, 9.81), drag = table(dt_, dc, ndr, t, 0);
        for (int i = 0; i < N; i++) if (act[i]) { F[i][0] = F[i][1] = 0; F[i][2] = -g * MA[i]; T[i][0] = T[i][1] = T[i][2] = 0; ncurS[i] = ncurB[i] = 0; }
        double sw = table(st_, sv, nsw, t, 0);
        if (sw > 1e-6) for (int i = 0; i < N; i++) if (act[i] && X[i][2] > airlo[0]) {
            double x = X[i][0], y = X[i][1], l = sqrt(x * x + y * y) + 0.3, a = sw * MA[i] * (0.6 + 0.8 * fabs(sin(i * 12.9898))), q = 0.25 * sw * MA[i] * l;
            F[i][0] += -a * y / l - q * x / l; F[i][1] += a * x / l - q * y / l; F[i][2] += 0.35 * a * sin(i * 7.7 + t * 0.6);
        }
        if (hero >= 0 && act[hero] && X[hero][2] > airlo[0] + 1) {
            double dy = X[hero][1] - lane[0], o = fabs(dy) - lane[1];
            if (o > 0) F[hero][1] -= lane[2] * MA[hero] * fmin(1, o / 0.3) * (dy > 0 ? 1 : -1) + 2.0 * MA[hero] * V[hero][1];
        }
        if (hero >= 0 && act[hero] && X[hero][2] < fmax(airlo[0], part[4])) {   // falling into the dark: the crowd parts above the hero, so the camera can see it
            for (int i = 0; i < N; i++) if (act[i] && i != hero) {
                double dz = X[i][2] - X[hero][2]; if (dz < part[2] || dz > part[3]) continue;
                double dx = X[i][0] - X[hero][0], dy = X[i][1] - X[hero][1], l = sqrt(dx * dx + dy * dy) + 1e-6, rr = part[0]; if (l > rr) continue;
                double a = part[1] * (1 - l / rr) * MA[i]; F[i][0] += a * dx / l; F[i][1] += a * dy / l;
            }
        }
        if (hero >= 0 && act[hero] && gwi < ngw) {
            double *w = gw[gwi], dx = w[0] - X[hero][0], dy = w[1] - X[hero][1], l = sqrt(dx * dx + dy * dy) + 1e-6;
            if (t > w[5] && (l < w[3] || X[hero][2] < w[2] - 0.5)) gwi++;
            else if (X[hero][2] < w[2] + 1.2) { double a = w[4] * fmin(1, l / 0.4) * MA[hero]; F[hero][0] += a * dx / l; F[hero][1] += a * dy / l; }
        }
        for (int i = 0; i < N; i++) if (act[i]) {
            collide_static(i, t);
            if (is_big(i)) continue;
            for (int q = nbs[i]; q < nbs[i + 1]; q++) if (act[nbl[q]]) contact_pair(i, nbl[q], t);
        }
        for (int q = 0; q < nbig; q++) { int i = big[q]; if (!act[i]) continue;
            for (int j = 0; j < N; j++) if (act[j] && j != i && !(is_big(j) && j < i)) {
                double rr = RA[i] + RA[j]; if (fabs(X[i][2] - X[j][2]) < rr && fabs(X[i][0] - X[j][0]) < rr) contact_pair(i, j, t); } }
        double vm = 0;
        for (int i = 0; i < N; i++) if (act[i]) {
            double im = 1 / MA[i], ii = im / (0.4 * RA[i] * RA[i]), dk = 1 - (drag + (X[i][2] > airhi[0] ? airhi[1] : 0) + (X[i][2] < airlo[0] ? airlo[1] : 0)) * DT; if (i == hero && herodrag > 0) dk = 1 - herodrag * DT;
            for (int k = 0; k < 3; k++) { V[i][k] = (V[i][k] + F[i][k] * im * DT) * dk; X[i][k] += V[i][k] * DT; W[i][k] += T[i][k] * ii * DT; }
            if (!is_big(i)) { double v2 = dot(V[i], V[i]); if (v2 > vm) vm = v2; }
            if (ncurS[i] + ncurB[i] > 0) { double f = 1 - ROLLD * DT; for (int k = 0; k < 3; k++) W[i][k] *= f; }
            if (is_big(i)) {
                double *q = Q[i], *w = W[i], h = 0.5 * DT;
                double d0 = h * (w[0] * q[3] + w[1] * q[2] - w[2] * q[1]), d1 = h * (w[1] * q[3] + w[2] * q[0] - w[0] * q[2]),
                       d2 = h * (w[2] * q[3] + w[0] * q[1] - w[1] * q[0]), d3 = -h * (w[0] * q[0] + w[1] * q[1] + w[2] * q[2]);
                q[0] += d0; q[1] += d1; q[2] += d2; q[3] += d3; double l = 1 / sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3]); for (int k = 0; k < 4; k++) q[k] *= l;
            }
            nprevS[i] = ncurS[i]; memcpy(prevS[i], curS[i], sizeof(int) * ncurS[i]);
            nprevB[i] = ncurB[i]; memcpy(prevB[i], curB[i], sizeof(int) * ncurB[i]);
            if (X[i][2] < killz[i] || fabs(X[i][0]) > SX + 5 || fabs(X[i][1]) > SY + 5) act[i] = 0;
        }
        moved += sqrt(vm) * DT;
    }
    fclose(fp); fclose(fev); fclose(fr);
    snprintf(path, sizeof path, "%s/marbles.txt", out); FILE *fm = fopen(path, "w");
    for (int i = 0; i < N; i++) fprintf(fm, "%.4f %d %d %.5f %d\n", t_spawn[i], col_pal[i], col_idx[i], RA[i], em_i[i]);
    fclose(fm);
    fprintf(stderr, "done: %d marbles, %d frames\n", N, frame);
    return 0;
}
