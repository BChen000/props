// Marble pour into one glass: soft-sphere physics (spring, damper, Coulomb-limited tangential damping) inside a
// cylinder with a floor, marbles spawned in a falling stream above the rim. One glass per run, local coordinates
// (glass axis at x = z = 0, the glass base top at y = BASE).
//
// usage: sim N R RI BASE H SPAWN_Y DURATION SETTLE GRAV FPS SEED STREAM_R OUT_POS OUT_EVENTS
// writes OUT_POS: int32 N, int32 NF, float32 R, then NF frames of N*3 float32 (an unspawned marble has y = -1000);
//        OUT_EVENTS: float32 (t, speed, kind, x, y, z) per impact (kind 0 marble-marble, 1 glass wall, 2 glass floor)
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static double urand(uint64_t *s) {
    *s ^= *s << 13; *s ^= *s >> 7; *s ^= *s << 17;
    return (double)(*s >> 11) * (1.0 / 9007199254740992.0);
}

int main(int argc, char **argv) {
    if (argc < 15) { fprintf(stderr, "usage: see sim.c\n"); return 1; }
    int N = atoi(argv[1]);
    double R = atof(argv[2]), RI = atof(argv[3]), BASE = atof(argv[4]), HG = atof(argv[5]);
    double SPAWN_Y = atof(argv[6]), DUR = atof(argv[7]), SETTLE = atof(argv[8]), GRAV = atof(argv[9]);
    double FPS = atof(argv[10]);
    uint64_t seed = 88172645463325252ULL ^ (uint64_t)atoll(argv[11]) * 2654435761ULL;
    double STREAM_R = atof(argv[12]);
    const char *out_pos = argv[13], *out_ev = argv[14];

    // contact stiffness: the bottom of a full glass sinks at most EPS * R under the weight of the column above it
    double layers = fmax(1.0, (HG - BASE) / (2 * R));
    double EPS = 0.03;
    double omega = sqrt(GRAV * layers / (EPS * R));
    // stiff enough that a marble landing at full speed sinks at most 15 % of a radius into another (capped for cost)
    double v_imp = sqrt(2 * GRAV * SPAWN_Y);
    omega = fmax(omega, fmin(v_imp / (0.15 * R), 1000.0));
    double K = omega * omega;                       // per unit mass
    double ZETA = 0.45;
    double C = 2 * ZETA * omega;                    // normal damping (m_eff = 1/2 for two marbles, close enough)
    double MU = 0.35, CT = 0.6 * C;
    double dt = 0.14 / omega;
    if (dt > 1.0 / (FPS * 8)) dt = 1.0 / (FPS * 8);
    int sub = (int)ceil((1.0 / FPS) / dt);
    dt = (1.0 / FPS) / sub;
    int NF = (int)ceil((DUR + SETTLE) * FPS) + 1, NFMAX = NF + (int)(4 * FPS);
    fprintf(stderr, "sim N=%d R=%.4f omega=%.0f dt=%.2e sub=%d frames=%d\n", N, R, omega, dt, sub, NF);

    double *p = calloc(N * 3, sizeof(double)), *v = calloc(N * 3, sizeof(double)), *a = calloc(N * 3, sizeof(double));
    double *ts = malloc(N * sizeof(double)), *cool = calloc(N, sizeof(double));
    double (*sp)[3] = malloc(N * sizeof(*sp));
    for (int i = 0; i < N; i++) {
        double u = (double)i / N;
        ts[i] = DUR * (u + 0.5 / N);
        double rr = sqrt(urand(&seed)) * STREAM_R, ph = 2 * M_PI * urand(&seed);
        sp[i][0] = rr * cos(ph);
        sp[i][2] = rr * sin(ph);
        sp[i][1] = SPAWN_Y + urand(&seed) * fmax(4 * R, 1.2);
        cool[i] = -1;
    }
    char *alive = calloc(N, 1);

    // grid over the glass interior and the stream above it
    double cs = 2.05 * R;
    double gx0 = -RI - cs, gy0 = BASE - cs, gz0 = -RI - cs;
    int nx = (int)ceil((2 * RI + 2 * cs) / cs), nz = nx, ny = (int)ceil((SPAWN_Y + 6 * R + 3.5 - gy0) / cs) + 1;
    long ncell = (long)nx * ny * nz;
    int *head = malloc(ncell * sizeof(int)), *next = malloc(N * sizeof(int));

    FILE *fp = fopen(out_pos, "wb"), *fe = fopen(out_ev, "wb");
    int32_t hdr[2] = {N, NF};
    float rf = (float)R;
    fwrite(hdr, 4, 2, fp);
    fwrite(&rf, 4, 1, fp);
    float *fbuf = malloc(N * 3 * sizeof(float));
    double t = 0, t_last = 0;
    int built = 0, nf_out = 0;
    for (int f = 0; f < NFMAX; f++) {
        for (int i = 0; i < N; i++) {
            if (alive[i]) { fbuf[3*i] = p[3*i]; fbuf[3*i+1] = p[3*i+1]; fbuf[3*i+2] = p[3*i+2]; }
            else { fbuf[3*i] = 0; fbuf[3*i+1] = -1000; fbuf[3*i+2] = 0; }
        }
        fwrite(fbuf, 4, N * 3, fp);
        nf_out++;
        int all = 1;
        for (int i = 0; i < N; i++) if (!alive[i]) { all = 0; break; }
        if (all && t_last == 0) t_last = t;
        if (all && t >= t_last + SETTLE && f >= NF - 1) break;
        for (int s = 0; s < sub; s++) {
            for (int i = 0; i < N; i++)
                if (!alive[i] && t >= ts[i]) {
                    if (built) {        // wait while the spawn point is taken by a falling marble
                        int busy = 0;
                        int ix = (int)((sp[i][0] - gx0) / cs), iy = (int)((sp[i][1] - gy0) / cs), iz = (int)((sp[i][2] - gz0) / cs);
                        if (iy >= ny - 1) iy = ny - 2;
                        for (int dy = -1; dy <= 1 && !busy; dy++) for (int dz = -1; dz <= 1 && !busy; dz++) for (int dx = -1; dx <= 1 && !busy; dx++) {
                            int jx = ix + dx, jy = iy + dy, jz = iz + dz;
                            if (jx < 0 || jx >= nx || jy < 0 || jy >= ny || jz < 0 || jz >= nz) continue;
                            for (int j = head[((long)jy * nz + jz) * nx + jx]; j >= 0; j = next[j]) {
                                double d0 = sp[i][0] - p[3*j], d1 = sp[i][1] - p[3*j+1], d2 = sp[i][2] - p[3*j+2];
                                if (d0*d0 + d1*d1 + d2*d2 < 4.4 * R * R) { busy = 1; break; }
                            }
                        }
                        if (busy) { ts[i] = t + dt; continue; }
                    }
                    alive[i] = 1;
                    p[3*i] = sp[i][0]; p[3*i+1] = sp[i][1]; p[3*i+2] = sp[i][2];
                    v[3*i] = 0; v[3*i+1] = -4.0; v[3*i+2] = 0;
                }
            for (long c = 0; c < ncell; c++) head[c] = -1;
            for (int i = 0; i < N; i++) {
                if (!alive[i]) continue;
                int ix = (int)((p[3*i] - gx0) / cs), iy = (int)((p[3*i+1] - gy0) / cs), iz = (int)((p[3*i+2] - gz0) / cs);
                if (ix < 0) ix = 0; if (ix >= nx) ix = nx - 1;
                if (iy < 0) iy = 0; if (iy >= ny) iy = ny - 1;
                if (iz < 0) iz = 0; if (iz >= nz) iz = nz - 1;
                long c = ((long)iy * nz + iz) * nx + ix;
                next[i] = head[c];
                head[c] = i;
            }
            built = 1;
            #pragma omp parallel for schedule(dynamic, 64)
            for (int i = 0; i < N; i++) {
                if (!alive[i]) continue;
                double ax = 0, ay = -GRAV, az = 0;
                double *pi = p + 3*i, *vi = v + 3*i;
                int ix = (int)((pi[0] - gx0) / cs), iy = (int)((pi[1] - gy0) / cs), iz = (int)((pi[2] - gz0) / cs);
                for (int dy = -1; dy <= 1; dy++) for (int dz = -1; dz <= 1; dz++) for (int dx = -1; dx <= 1; dx++) {
                    int jx = ix + dx, jy = iy + dy, jz = iz + dz;
                    if (jx < 0 || jx >= nx || jy < 0 || jy >= ny || jz < 0 || jz >= nz) continue;
                    for (int j = head[((long)jy * nz + jz) * nx + jx]; j >= 0; j = next[j]) {
                        if (j == i) continue;
                        double d0 = pi[0] - p[3*j], d1 = pi[1] - p[3*j+1], d2 = pi[2] - p[3*j+2];
                        double d2s = d0*d0 + d1*d1 + d2*d2;
                        if (d2s >= 4 * R * R || d2s < 1e-12) continue;
                        double d = sqrt(d2s), ov = fmin(2 * R - d, 0.6 * R);
                        double n0 = d0 / d, n1 = d1 / d, n2 = d2 / d;
                        double r0 = vi[0] - v[3*j], r1 = vi[1] - v[3*j+1], r2 = vi[2] - v[3*j+2];
                        double vn = r0*n0 + r1*n1 + r2*n2;
                        double fn = K * ov - C * vn;
                        if (fn < 0) fn = 0;
                        ax += fn * n0; ay += fn * n1; az += fn * n2;
                        double t0 = r0 - vn*n0, t1 = r1 - vn*n1, t2 = r2 - vn*n2;
                        double vt = sqrt(t0*t0 + t1*t1 + t2*t2);
                        if (vt > 1e-9) {
                            double ft = fmin(MU * fn, CT * vt) / vt;
                            ax -= ft * t0; ay -= ft * t1; az -= ft * t2;
                        }
                        if (vn < -1.5 && ov < 0.25 * R && i < j && t > cool[i]) {
                            cool[i] = t + 0.06;
                            #pragma omp critical
                            {
                                float e[6] = {(float)t, (float)-vn, 0, (float)pi[0], (float)pi[1], (float)pi[2]};
                                fwrite(e, 4, 6, fe);
                            }
                        }
                    }
                }
                // glass wall (inside) and floor
                double rr = sqrt(pi[0]*pi[0] + pi[2]*pi[2]);
                if (rr > RI - R && rr < RI + R && rr > 1e-9) {     // the wall goes on invisibly above the rim, so splashes fall back in
                    double ov = fmin(rr - (RI - R), 0.6 * R);
                    double n0 = -pi[0] / rr, n2 = -pi[2] / rr;
                    double vn = vi[0]*n0 + vi[2]*n2;
                    double fn = K * ov - C * vn;
                    if (fn > 0) {
                        ax += fn * n0; az += fn * n2;
                        double t0 = vi[0] - vn*n0, t1 = vi[1], t2 = vi[2] - vn*n2;
                        double vt = sqrt(t0*t0 + t1*t1 + t2*t2);
                        if (vt > 1e-9) { double ft = fmin(MU * fn, CT * vt) / vt; ax -= ft*t0; ay -= ft*t1; az -= ft*t2; }
                        if (vn < -1.5 && ov < 0.25 * R && t > cool[i]) {
                            cool[i] = t + 0.06;
                            #pragma omp critical
                            { float e[6] = {(float)t, (float)-vn, 1, (float)pi[0], (float)pi[1], (float)pi[2]}; fwrite(e, 4, 6, fe); }
                        }
                    }
                }
                if (pi[1] < BASE + R) {
                    double ov = fmin(BASE + R - pi[1], 0.6 * R), vn = vi[1];
                    double fn = K * ov - C * vn;
                    if (fn > 0) {
                        ay += fn;
                        double vt = sqrt(vi[0]*vi[0] + vi[2]*vi[2]);
                        if (vt > 1e-9) { double ft = fmin(MU * fn, CT * vt) / vt; ax -= ft*vi[0]; az -= ft*vi[2]; }
                        if (vn < -1.5 && ov < 0.25 * R && t > cool[i]) {
                            cool[i] = t + 0.06;
                            #pragma omp critical
                            { float e[6] = {(float)t, (float)-vn, 2, (float)pi[0], (float)pi[1], (float)pi[2]}; fwrite(e, 4, 6, fe); }
                        }
                    }
                }
                a[3*i] = ax; a[3*i+1] = ay; a[3*i+2] = az;
            }
            for (int i = 0; i < N; i++) {
                if (!alive[i]) continue;
                for (int k = 0; k < 3; k++) { v[3*i+k] += a[3*i+k] * dt; p[3*i+k] += v[3*i+k] * dt; }
            }
            t += dt;
        }
    }
    fseek(fp, 4, SEEK_SET);
    int32_t nfo = nf_out;
    fwrite(&nfo, 4, 1, fp);
    fclose(fp);
    fclose(fe);
    fprintf(stderr, "frames written %d, last spawn at %.2f s\n", nf_out, t_last);
    double top = -1;
    for (int i = 0; i < N; i++) if (alive[i] && p[3*i+1] > top) top = p[3*i+1];
    double sum = 0; int cnt = 0;
    for (int i = 0; i < N; i++) if (alive[i] && sqrt(p[3*i]*p[3*i] + p[3*i+2]*p[3*i+2]) < 0.5 * RI && p[3*i+1] > top - 6*R) { sum += p[3*i+1]; cnt++; }
    int na = 0; for (int i = 0; i < N; i++) na += alive[i];
    fprintf(stderr, "done: %d of %d marbles poured, highest marble top y=%.3f (rim %.3f)\n", na, N, top + R, HG);
    return 0;
}
