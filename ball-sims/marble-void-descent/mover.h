// Moving set pieces shared by sim.c and render.c. A mover's pose is a pure function of time.
// type 1 spin:  p = omega (rad/s), t0, ramp-up seconds
// type 2 slide: p = distance, t0, seconds          (along ax, eased)
// type 3 hinge: p = angle (rad), t0, seconds       (about ax through piv, eased)
// type 4 swing: p = amplitude (rad), phase time, period
#ifndef MOVER_H
#define MOVER_H
#include <math.h>
typedef struct { int type; double piv[3], ax[3], p[3]; } Mover;
typedef struct { double ang, om, d[3], v[3]; } MPose;

static void mover_pose(const Mover *m, double t, MPose *o) {
    o->ang = o->om = 0; for (int k = 0; k < 3; k++) o->d[k] = o->v[k] = 0;
    if (m->type == 1) {
        double u = t - m->p[1], r = m->p[2];
        if (u <= 0) return;
        if (u < r) { o->ang = m->p[0] * u * u / (2 * r); o->om = m->p[0] * u / r; }
        else { o->ang = m->p[0] * (u - r / 2); o->om = m->p[0]; }
    } else if (m->type == 2 || m->type == 3) {
        double u = (t - m->p[1]) / m->p[2], e, de;
        if (u <= 0) { e = 0; de = 0; } else if (u >= 1) { e = 1; de = 0; }
        else { e = u * u * (3 - 2 * u); de = 6 * u * (1 - u) / m->p[2]; }
        if (m->type == 2) for (int k = 0; k < 3; k++) { o->d[k] = m->ax[k] * m->p[0] * e; o->v[k] = m->ax[k] * m->p[0] * de; }
        else { o->ang = m->p[0] * e; o->om = m->p[0] * de; }
    } else if (m->type == 4) {
        double w = 2 * M_PI / m->p[2];
        o->ang = m->p[0] * sin(w * (t - m->p[1])); o->om = m->p[0] * w * cos(w * (t - m->p[1]));
    }
}
static void rot_axis(const double *a, double s, double c, const double *v, double *o) {
    double d = (a[0] * v[0] + a[1] * v[1] + a[2] * v[2]) * (1 - c);
    double x = a[1] * v[2] - a[2] * v[1], y = a[2] * v[0] - a[0] * v[2], z = a[0] * v[1] - a[1] * v[0];
    double r0 = v[0] * c + x * s + a[0] * d, r1 = v[1] * c + y * s + a[1] * d, r2 = v[2] * c + z * s + a[2] * d;
    o[0] = r0; o[1] = r1; o[2] = r2;
}
static void mover_pt(const Mover *m, const MPose *q, const double *p, double *o) {
    double r[3] = {p[0] - m->piv[0], p[1] - m->piv[1], p[2] - m->piv[2]};
    rot_axis(m->ax, sin(q->ang), cos(q->ang), r, r);
    for (int k = 0; k < 3; k++) o[k] = m->piv[k] + r[k] + q->d[k];
}
static void mover_vel(const Mover *m, const MPose *q, const double *p, double *v) {  // surface velocity at world point p
    double r[3]; for (int k = 0; k < 3; k++) r[k] = p[k] - m->piv[k] - q->d[k];
    const double *a = m->ax; double w = q->om;
    v[0] = q->v[0] + w * (a[1] * r[2] - a[2] * r[1]); v[1] = q->v[1] + w * (a[2] * r[0] - a[0] * r[2]); v[2] = q->v[2] + w * (a[0] * r[1] - a[1] * r[0]);
}
#endif
