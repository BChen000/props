// Marbles on a flat track of period L that repeats for ever, pushed along +y, against round bumpers, bars that slide in and out
// of the walls and turnstiles. Every obstacle's motion has whole cycles per loop, so any stretch of T seconds can become a loop.
//   race in.bin out_pos.f32 out_hits.f32
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef double D;
static int M, NB, NS, NT, NP, LOOPS, SUB; static D L, T, R, V0, A0, KP, DRAG, EB, EM, DT0; static unsigned seed;
static D *cx, *hw, *B, *S, *Q;                             // profile (NP samples over L); bumpers x y r; bars y side e0 e1 cyc ph r; turnstiles x y len n turns ph r
static D rnd(void) { seed ^= seed << 13; seed ^= seed >> 17; seed ^= seed << 5; return (seed & 0xffffff) / 16777216.0; }
static D prof(const D *a, D y) { y = fmod(y, L); if (y < 0) y += L; D q = y / L * NP; int i = (int)q; D f = q - i; return a[i % NP] * (1 - f) + a[(i + 1) % NP] * f; }
#define SLANT 0.42                                         // the bars lean downstream, so a marble slides off their tips
static D X[32], Y[32], U[32], W[32]; static FILE *fh;
static void bounce(int i, D nx, D ny, D pen, D vx, D vy, D e, D t, int id) {   // n points at the marble, v is the surface's own speed
    X[i] += nx * pen; Y[i] += ny * pen;
    D vn = (U[i] - vx) * nx + (W[i] - vy) * ny;
    if (vn < 0) { U[i] -= (1 + e) * vn * nx; W[i] -= (1 + e) * vn * ny; if (-vn > 0.9) { float h[5] = {(float)t, (float)i, (float)id, (float)-vn, (float)Y[i]}; fwrite(h, 4, 5, fh); } }
}
int main(int c, char **v) {
    FILE *f = fopen(v[1], "rb"); int I[8]; D H[12];
    if (fread(I, 4, 8, f) != 8 || fread(H, 8, 12, f) != 12) return 1;
    M = I[0]; NB = I[1]; NS = I[2]; NT = I[3]; NP = I[4]; LOOPS = I[5]; SUB = I[6]; seed = I[7];
    L = H[0]; T = H[1]; R = H[2]; V0 = H[3]; A0 = H[4]; KP = H[5]; DRAG = H[6]; EB = H[7]; EM = H[8]; DT0 = H[9];
    cx = malloc(8 * NP); hw = malloc(8 * NP); B = malloc(24 * NB + 8); S = malloc(56 * NS + 8); Q = malloc(56 * NT + 8);
    size_t n = fread(cx, 8, NP, f) + fread(hw, 8, NP, f) + fread(B, 8, 3 * NB, f) + fread(S, 8, 7 * NS, f) + fread(Q, 8, 7 * NT, f); (void)n; fclose(f);
    FILE *fp = fopen(v[2], "wb"); fh = fopen(v[3], "wb");
    for (int i = 0; i < M; i++) { X[i] = (rnd() - 0.5) * 0.6; Y[i] = -i * 0.75; U[i] = 0; W[i] = V0; }
    int fr = (int)lrint(T / DT0) * LOOPS; D dt = DT0 / SUB;
    for (int k = 0; k < fr; k++) {
        float o[64]; for (int i = 0; i < M; i++) { o[2 * i] = X[i]; o[2 * i + 1] = Y[i]; } fwrite(o, 4, 2 * M, fp);
        for (int s = 0; s < SUB; s++) {
            D t = k * DT0 + s * dt, yr = V0 * t;
            for (int i = 0; i < M; i++) {
                D q = 1 + KP * (yr - Y[i]); if (q < 0.25) q = 0.25; if (q > 2.2) q = 2.2;
                if (yr - Y[i] > 9 || Y[i] - yr > 9) { Y[i] = yr - 2.5 * rnd(); X[i] = prof(cx, Y[i]); U[i] = 0; W[i] = V0; }   // lost for good: back to the pack (no loop is cut from here)
                U[i] += (-DRAG * U[i]) * dt; W[i] += (A0 * q - DRAG * W[i]) * dt; X[i] += U[i] * dt; Y[i] += W[i] * dt;
            }
            for (int i = 0; i < M; i++) for (int j = i + 1; j < M; j++) {
                D dx = X[i] - X[j], dy = Y[i] - Y[j], d2 = dx * dx + dy * dy; if (d2 >= 4 * R * R || d2 < 1e-12) continue;
                D d = sqrt(d2), nx = dx / d, ny = dy / d, p = (2 * R - d) / 2; X[i] += nx * p; Y[i] += ny * p; X[j] -= nx * p; Y[j] -= ny * p;
                D vn = (U[i] - U[j]) * nx + (W[i] - W[j]) * ny; if (vn < 0) { D J = -(1 + EM) * vn / 2; U[i] += J * nx; W[i] += J * ny; U[j] -= J * nx; W[j] -= J * ny; if (-vn > 0.9) { float h[5] = {(float)t, (float)i, -1, (float)-vn, (float)Y[i]}; fwrite(h, 4, 5, fh); } }
            }
            for (int i = 0; i < M; i++) {
                D base = floor(Y[i] / L) * L, y = Y[i] - base;
                for (int b = 0; b < NB; b++) { D dx = X[i] - B[3 * b], dy = y - B[3 * b + 1], rr = B[3 * b + 2] + R, d2 = dx * dx + dy * dy; if (d2 < rr * rr) { D d = sqrt(d2) + 1e-9; bounce(i, dx / d, dy / d, rr - d, 0, 0, EB, t, b); y = Y[i] - base; } }
                for (int b = 0; b < NS; b++) {
                    D *p = S + 7 * b; if (y < p[0] - 1.4 || y > p[0] + 3.0) continue; D w = 2 * M_PI * p[4] / T, C = prof(cx, p[0]), hh = prof(hw, p[0]);
                    D e = p[2] + p[3] * sin(w * t + p[5]), ve = p[3] * w * cos(w * t + p[5]);
                    D ax = C + p[1] * (hh + 0.6), ay = p[0] - 0.6 * SLANT, zx = C + p[1] * (hh - e), zy = p[0] + e * SLANT, lx = zx - ax, ly = zy - ay;
                    D s1 = ((X[i] - ax) * lx + (y - ay) * ly) / (lx * lx + ly * ly); s1 = s1 < 0 ? 0 : (s1 > 1 ? 1 : s1);
                    D dx = X[i] - ax - s1 * lx, dy = y - ay - s1 * ly, rr = p[6] + R, d2 = dx * dx + dy * dy;
                    if (d2 < rr * rr) { D d = sqrt(d2) + 1e-9; bounce(i, dx / d, dy / d, rr - d, -p[1] * ve, SLANT * ve, EB * 0.6, t, 1000 + b); y = Y[i] - base; }
                }
                for (int b = 0; b < NT; b++) {
                    D *p = Q + 7 * b; D ex = X[i] - p[0], ey = y - p[1]; if (ex * ex + ey * ey > (p[2] + 1) * (p[2] + 1)) continue; D om = 2 * M_PI * p[4] / T;
                    for (int a = 0; a < (int)p[3]; a++) { D an = om * t + p[5] + 2 * M_PI * a / p[3], ux = cos(an), uy = sin(an), s1 = ex * ux + ey * uy; s1 = s1 < 0 ? 0 : (s1 > p[2] ? p[2] : s1);
                        D dx = ex - ux * s1, dy = ey - uy * s1, rr = p[6] + R, d2 = dx * dx + dy * dy; if (d2 < rr * rr) { D d = sqrt(d2) + 1e-9; bounce(i, dx / d, dy / d, rr - d, -om * uy * s1, om * ux * s1, EB * 0.6, t, 2000 + b); ex = X[i] - p[0]; y = Y[i] - base; ey = y - p[1]; } }
                }
                D C = prof(cx, Y[i]), h = prof(hw, Y[i]), sC = (prof(cx, Y[i] + 0.05) - prof(cx, Y[i] - 0.05)) / 0.1, sh = (prof(hw, Y[i] + 0.05) - prof(hw, Y[i] - 0.05)) / 0.1;
                for (int sd = -1; sd <= 1; sd += 2) { D sl = sC + sd * sh, l = sqrt(1 + sl * sl), d = (sd * (C + sd * h - X[i])) / l; if (d < R) bounce(i, -sd / l, sd * sl / l, R - d, 0, 0, EB * 0.7, t, 3000); }
            }
        }
    }
    return 0;
}
