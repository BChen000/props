// Host for render.ispc: loads a job folder, bakes per-vertex light, renders frames as raw RGB on stdout.
//   xr JOB bake            -> JOB/bake.bin
//   xr JOB render a b step W H aa
#include <embree4/rtcore.h>
#include <omp.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <string>
#include <vector>
#include <map>
#include <algorithm>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include "render_ispc.h"
using namespace std;
typedef vector<float> VF;

static string J;
static map<string, vector<float>> meta;
static float mf(const char* k, float d, int i = 0) { auto it = meta.find(k); return it == meta.end() || (int)it->second.size() <= i ? d : it->second[i]; }

template <class T> struct Arr { T* p = nullptr; size_t n = 0; };
template <class T> static Arr<T> load(const char* name, bool rw = false) {
  Arr<T> a; string f = J + "/" + name; int fd = open(f.c_str(), O_RDONLY); if (fd < 0) return a;
  struct stat st; fstat(fd, &st); if (st.st_size == 0) { close(fd); return a; }
  if (rw) { a.p = (T*)aligned_alloc(64, (st.st_size + 191) / 64 * 64); size_t got = 0; while (got < (size_t)st.st_size) { ssize_t r = read(fd, (char*)a.p + got, st.st_size - got); if (r <= 0) break; got += r; } }
  else a.p = (T*)mmap(0, st.st_size, PROT_READ, MAP_SHARED, fd, 0);
  a.n = st.st_size / sizeof(T); close(fd); return a;
}

static void err(void*, RTCError c, const char* s) { fprintf(stderr, "embree %d %s\n", c, s); }
static inline bool hidden(float x) { union { float f; unsigned u; } v; v.f = x; return (v.u & 0x7f800000) == 0x7f800000; }
static inline float okf(float x) { union { float f; unsigned u; } v; v.f = x; return (v.u & 0x7f800000) == 0x7f800000 ? 0.0f : x < 0 ? 0.0f : x > 400 ? 400.0f : x; }
static inline float rnd(unsigned x) { x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return (x >> 8) / 16777216.0f; }

static ispc::Scn S;
static int W = 1080, H = 1920;

static void boxblur(VF& a, VF& tmp, int w, int h, int r) {
  float k = 1.0f / (2 * r + 1);
  #pragma omp parallel for schedule(static)
  for (int y = 0; y < h; y++) {
    float* s = &a[y * w * 3]; float* d = &tmp[y * w * 3];
    for (int c = 0; c < 3; c++) {
      float acc = 0; for (int i = -r; i <= r; i++) acc += s[clamp(i, 0, w - 1) * 3 + c];
      for (int x = 0; x < w; x++) { d[x * 3 + c] = acc * k; acc += s[min(x + r + 1, w - 1) * 3 + c] - s[max(x - r, 0) * 3 + c]; }
    }
  }
  #pragma omp parallel for schedule(static)
  for (int b = 0; b < 8; b++) {
    int x0 = w * 3 * b / 8, x1 = w * 3 * (b + 1) / 8; vector<float> acc(x1 - x0, 0.0f);
    for (int i = -r; i <= r; i++) { float* s = &tmp[clamp(i, 0, h - 1) * w * 3]; for (int x = x0; x < x1; x++) acc[x - x0] += s[x]; }
    for (int y = 0; y < h; y++) {
      float *d = &a[y * w * 3], *p = &tmp[min(y + r + 1, h - 1) * w * 3], *q = &tmp[max(y - r, 0) * w * 3];
      for (int x = x0; x < x1; x++) { d[x] = acc[x - x0] * k; acc[x - x0] += p[x] - q[x]; }
    }
  }
}

int main(int argc, char** argv) {
  J = argv[1]; string mode = argv[2];
  { FILE* f = fopen((J + "/meta.txt").c_str(), "r"); char ln[4096]; while (fgets(ln, 4096, f)) { char* t = strtok(ln, " \n"); if (!t) continue; auto& v = meta[t]; while ((t = strtok(0, " \n"))) v.push_back(atof(t)); } fclose(f); }
  auto V = load<float>("V.f32", true), N = load<float>("N.f32", true), UV = load<float>("UV.f32"), VC = load<float>("VC.f32");
  auto T = load<int>("T.i32"), TM = load<int>("TM.i32"), TG = load<int>("TG.i32"); auto mats = load<float>("mats.f32"); auto bulbs = load<float>("bulbs.f32");
  memset(&S, 0, sizeof S);
  S.V = V.p; S.N = N.p; S.UV = UV.p; S.VC = VC.p; S.T = T.p; S.TM = TM.p; S.TG = TG.p; S.mats = mats.p; S.bulbs = bulbs.p; S.nb = bulbs.n / 8;
  S.nv = V.n / 3; S.nt = T.n / 3; S.nsV = mf("nsV", S.nv); S.nsT = mf("nsT", S.nt); S.G = mf("groups", 1);
  for (int g = 0; g < 4; g++) S.gain[g] = 1;
  float kd[3] = {mf("key", 0, 0), mf("key", 0, 1), mf("key", 1, 2)}; float kl = sqrtf(kd[0]*kd[0] + kd[1]*kd[1] + kd[2]*kd[2]);
  for (int i = 0; i < 3; i++) { S.kd[i] = kd[i] / kl; S.kc[i] = mf("keycol", 0, i); }
  { float* L = S.kd; float a[3]; if (fabsf(L[2]) < 0.9f) { a[0] = -L[1]; a[1] = L[0]; a[2] = 0; } else { a[0] = 0; a[1] = -L[2]; a[2] = L[1]; }
    float l = sqrtf(a[0]*a[0] + a[1]*a[1] + a[2]*a[2]); for (int i = 0; i < 3; i++) S.ku[i] = a[i] / l;
    S.kv[0] = L[1]*S.ku[2] - L[2]*S.ku[1]; S.kv[1] = L[2]*S.ku[0] - L[0]*S.ku[2]; S.kv[2] = L[0]*S.ku[1] - L[1]*S.ku[0]; }
  S.ktan = mf("keytan", 0.08f); S.hl = mf("hl", 1.6f);
  S.skymode = mf("skymode", 0); for (int i = 0; i < 3; i++) { S.sky0[i] = mf("sky0", 0.02f, i); S.sky1[i] = mf("sky1", 0.02f, i); S.aur[i] = mf("aurora", 0, i); S.fogc[i] = mf("fogcol", 0, i); }
  S.stars = mf("stars", 0); S.moon = mf("moon", 0); S.fogd = mf("fog", 0); S.fogz0 = mf("fogz", 0, 0); S.fogzh = mf("fogz", 0, 1);
  S.aoR = mf("aor", 3.2f); S.aostr = mf("aostr", 0.85f); S.tmaxk = mf("keymax", 26); S.dynkey = (int)mf("dynkey", 0); S.glassm = 0; S.dynoff = mf("dynoff", 0.003f);
  auto texa = load<float>("tex.f32"); if (texa.p) { S.tw = mf("tex", 0, 0); S.th = mf("tex", 0, 1); S.tex = texa.p; }
  vector<float> amb((size_t)S.nv * S.G * 3 + 16), key(S.nv + 16), tmp((size_t)S.nv * S.G * 3 + 16);
  S.amb = amb.data(); S.key = key.data(); S.tmp = tmp.data();

  RTCDevice dev = rtcNewDevice("threads=2,set_affinity=0"); rtcSetDeviceErrorFunction(dev, err, 0);
  RTCScene st = rtcNewScene(dev); rtcSetSceneBuildQuality(st, mode == "bake" || S.nsT < 3000000 ? RTC_BUILD_QUALITY_HIGH : RTC_BUILD_QUALITY_MEDIUM);
  RTCGeometry g = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_TRIANGLE);
  rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, V.p, 0, 12, S.nv);
  rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, T.p, 0, 12, S.nsT);
  rtcCommitGeometry(g); rtcAttachGeometryByID(st, g, 0); rtcCommitScene(st); S.st = st;

  if (mode == "bake") {
    int ng = 0; for (size_t i = 0; i < TG.n; i++) ng = max(ng, TG.p[i] + 1); vector<float> dark(ng + 1, 0.0f); S.glow = dark.data();   // fixed parts that light up later are dark in the bake
    double t0 = omp_get_wtime(); int chunk = 512; int nc = (S.nv + chunk - 1) / chunk; int ks = mf("bake", 32, 0), gs = mf("bake", 128, 1), np = mf("bake", 2, 2); float bk = mf("bulbk", 1);
    #pragma omp parallel for schedule(dynamic, 4)
    for (int c = 0; c < nc; c++) ispc::bake_direct((ispc::Scn*)&S, c * chunk, min(S.nv, (c + 1) * chunk), ks, bk);
    vector<float> dir = amb; fprintf(stderr, "direct %.1fs\n", omp_get_wtime() - t0);
    for (int p = 0; p < np; p++) {
      #pragma omp parallel for schedule(dynamic, 4)
      for (int c = 0; c < nc; c++) ispc::bake_gather((ispc::Scn*)&S, c * chunk, min(S.nv, (c + 1) * chunk), p == np - 1 ? gs : max(32, gs / 3), p);
      size_t nbad = 0; for (size_t i = 0; i < (size_t)S.nv * S.G * 3; i++) { if (hidden(tmp[i])) { nbad++; tmp[i] = i >= (size_t)S.G * 3 ? tmp[i - S.G * 3] : 0.05f; } amb[i] = dir[i] + tmp[i]; }
      if (nbad) fprintf(stderr, "patched %zu values\n", nbad);
    }
    // smooth the gathered light along mesh edges (vertices are split at hard edges, so this never crosses them)
    int sm = mf("bakesmooth", 2);
    vector<float> ind = tmp; vector<float> w(S.nv);
    for (int q = 0; q < sm; q++) {
      vector<float> a(ind.size(), 0.0f); fill(w.begin(), w.end(), 0.0f); int C = S.G * 3;
      for (int t = 0; t < S.nt; t++) for (int e = 0; e < 3; e++) { int i = T.p[3*t+e], j = T.p[3*t+(e+1)%3]; for (int c = 0; c < C; c++) { a[(size_t)i*C+c] += ind[(size_t)j*C+c]; a[(size_t)j*C+c] += ind[(size_t)i*C+c]; } w[i]++; w[j]++; }
      #pragma omp parallel for
      for (int i = 0; i < S.nv; i++) if (w[i] > 0) for (int c = 0; c < C; c++) ind[(size_t)i*C+c] = 0.35f * ind[(size_t)i*C+c] + 0.65f * a[(size_t)i*C+c] / w[i];
    }
    for (size_t i = 0; i < (size_t)S.nv * S.G * 3; i++) amb[i] = dir[i] + ind[i];
    FILE* f = fopen((J + "/bake.tmp").c_str(), "wb"); fwrite(amb.data(), 4, (size_t)S.nv * S.G * 3, f); fwrite(key.data(), 4, S.nv, f); fclose(f);
    rename((J + "/bake.tmp").c_str(), (J + "/bake.bin").c_str());
    fprintf(stderr, "bake %d verts %d tris %d bulbs %.1fs\n", S.nv, S.nt, S.nb, omp_get_wtime() - t0);
    return 0;
  }
  { FILE* f = fopen((J + "/bake.bin").c_str(), "rb"); if (!f) { fprintf(stderr, "no bake\n"); return 1; }
    size_t a = fread(amb.data(), 4, (size_t)S.nv * S.G * 3, f), b = fread(key.data(), 4, S.nv, f); if (a + b != (size_t)S.nv * (S.G * 3 + 1)) { fprintf(stderr, "bake mismatch\n"); return 1; } fclose(f); }

  int fa = atoi(argv[3]), fb = atoi(argv[4]), step = atoi(argv[5]); W = atoi(argv[6]); H = atoi(argv[7]); int aa = argc > 8 ? atoi(argv[8]) : 4; S.W = W; S.H = H;
  auto cams = load<float>("cams.f32"); int CF = 16; int F = cams.n / CF;     // pos3 fwd3 up3 tanhalf(vertical) exposure fade vig time bloom snowgain
  auto MP = load<float>("mp.f32"); auto MQ = load<short>("mq.i16"); auto MS = load<float>("ms.f32"); int M = MS.n / 10; for (int i = 0; i < M; i++) if (MS.p[i*10+8] == 7) S.glassm = 1;
  auto DO = load<int>("DO.i32"); auto DX = load<float>("DX.f32"); int K = DO.n / 2;
  auto GN = load<float>("gains.f32"); auto GL = load<float>("glow.f32"); S.nglow = F ? GL.n / F : 0;
  auto FO = load<float>("focus.f32");                    // per frame: distance in focus, blur far away and close up (share of the picture width)
  VF blr, blw, blt; vector<float> coc;
  auto PL = load<float>("pl.f32"); S.npl = F ? PL.n / F / 8 : 0;
  auto SP = load<float>("sprites.f32"); int nsp = SP.n / 8; auto PO = load<int>("poff.i32"); auto PD = load<float>("pdat.f32");
  VF V0(V.p, V.p + V.n), N0(N.p, N.p + N.n);

  RTCScene dy = nullptr; RTCGeometry gd = nullptr, gs = nullptr; int ndT = S.nt - S.nsT;
  vector<float> mp((M + 8) * 4), msv((M + 1) * 10), mq((M + 8) * 4), cube((M + 1) * 18), mkey(M + 1), keep(M + 1);
  vector<float> Pcube((M + 1) * 18, 0.0f), Pkey(M + 1, 0.0f), last((M + 1) * 3, 1e9f); vector<int> seen(M + 1, -100000), idx(M + 1), todo(M + 1);
  float cube0 = mf("cube0", 0.15f);
  if (ndT > 0 || M > 0) {
    dy = rtcNewScene(dev); rtcSetSceneFlags(dy, RTC_SCENE_FLAG_DYNAMIC); rtcSetSceneBuildQuality(dy, RTC_BUILD_QUALITY_LOW);
    if (ndT > 0) { gd = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_TRIANGLE); rtcSetGeometryBuildQuality(gd, RTC_BUILD_QUALITY_LOW);
      rtcSetSharedGeometryBuffer(gd, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, V.p, 0, 12, S.nv); rtcSetSharedGeometryBuffer(gd, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, T.p, (size_t)S.nsT * 12, 12, ndT);
      if (S.dynkey > 0) rtcSetGeometryMask(gd, 1); rtcCommitGeometry(gd); rtcAttachGeometryByID(dy, gd, 0); }
    if (M > 0) { gs = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_SPHERE_POINT); rtcSetGeometryBuildQuality(gs, RTC_BUILD_QUALITY_LOW);
      rtcSetSharedGeometryBuffer(gs, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT4, mp.data(), 0, 16, M); if (S.dynkey > 0) rtcSetGeometryMask(gs, 2); rtcCommitGeometry(gs); rtcAttachGeometryByID(dy, gs, 1); }
  }
  S.dy = dy; S.mp = mp.data(); S.ms = msv.data(); S.mq = mq.data(); S.cube = cube.data(); S.mkey = mkey.data();
  int nd = mf("mrays", 64); vector<float> dirs(nd * 3); for (int i = 0; i < nd; i++) { float z = 1 - (i + 0.5f) * 2 / nd, r = sqrtf(1 - z*z), a = i * 2.39996323f; dirs[3*i] = r * cosf(a); dirs[3*i+1] = r * sinf(a); dirs[3*i+2] = z; }
  vector<int> gst, git, hst, hit; vector<float> hdr((size_t)W * H * 4), dep((size_t)W * H); vector<int> ids((size_t)W * H); vector<unsigned char> flag((size_t)W * H), out((size_t)W * H * 3);
  int bw = (W + 3) / 4, bh = (H + 3) / 4; VF bl((size_t)bw * bh * 3), b2(bl.size()), b3(bl.size()), bt(bl.size());
  int nsn = mf("snow", 0, 0); float sL = mf("snow", 16, 1), sr = mf("snow", 0.012f, 2), sv = mf("snow", 0.7f, 3), swx = mf("snow", 0.2f, 4), swy = mf("snow", 0, 5); float snc[3] = {mf("snowcol", 0.8f, 0), mf("snowcol", 0.85f, 1), mf("snowcol", 1.0f, 2)};
  double acc[6] = {0}; int nf = 0;
  setvbuf(stdout, 0, _IOFBF, 1 << 22);
  int warm = M > 0 ? 3 : 0;
  for (int fi = -warm; fa + fi * step < fb; fi++) {
    int f = max(0, min(F - 1, fa + fi * step)); bool lightonly = fi < 0; if (fi < 0 && fa + fi < 0) f = fa; else if (fi < 0) f = max(0, fa + fi);
    double t0 = omp_get_wtime();
    const float* c = cams.p + (size_t)f * CF;
    for (int i = 0; i < 3; i++) { S.cam[i] = c[i]; }
    { float fw[3] = {c[3], c[4], c[5]}, up[3] = {c[6], c[7], c[8]}; float l = sqrtf(fw[0]*fw[0]+fw[1]*fw[1]+fw[2]*fw[2]); for (float& x : fw) x /= l;
      float r[3] = {fw[1]*up[2]-fw[2]*up[1], fw[2]*up[0]-fw[0]*up[2], fw[0]*up[1]-fw[1]*up[0]}; l = sqrtf(r[0]*r[0]+r[1]*r[1]+r[2]*r[2]); for (float& x : r) x /= l;
      float u[3] = {r[1]*fw[2]-r[2]*fw[1], r[2]*fw[0]-r[0]*fw[2], r[0]*fw[1]-r[1]*fw[0]}; for (int i = 0; i < 3; i++) { S.fw[i] = fw[i]; S.rt[i] = r[i]; S.up[i] = u[i]; } }
    S.tany = c[9]; S.tanx = c[9] * W / H; S.t = c[13]; float ex = c[10], fade = c[11], vig = c[12], blm = c[14], sng = c[15];
    if (GN.p) for (int q = 0; q < S.G; q++) S.gain[q] = GN.p[(size_t)f * S.G + q];
    if (GL.p) S.glow = GL.p + (size_t)f * S.nglow;
    if (PL.p) S.pl = PL.p + (size_t)f * S.npl * 8;
    if (K > 0) {
      #pragma omp parallel for schedule(dynamic, 4)
      for (int k = 0; k < K; k++) { const float* m = DX.p + ((size_t)f * K + k) * 12;
        for (int i = DO.p[2*k]; i < DO.p[2*k+1]; i++) { float* p = &V0[3*i]; float* n = &N0[3*i];
          for (int a = 0; a < 3; a++) { V.p[3*i+a] = m[4*a]*p[0] + m[4*a+1]*p[1] + m[4*a+2]*p[2] + m[4*a+3]; N.p[3*i+a] = m[4*a]*n[0] + m[4*a+1]*n[1] + m[4*a+2]*n[2]; } } }
      rtcUpdateGeometryBuffer(gd, RTC_BUFFER_TYPE_VERTEX, 0); rtcCommitGeometry(gd);
    }
    int m = 0; float rm = 0;
    if (M > 0) {
      const float* P = MP.p + (size_t)f * M * 3; const short* Q = MQ.p ? MQ.p + (size_t)f * M * 4 : nullptr;
      for (int i = 0; i < M; i++) { if (hidden(P[3*i])) continue;
        idx[m] = i; mp[4*m] = P[3*i]; mp[4*m+1] = P[3*i+1]; mp[4*m+2] = P[3*i+2]; mp[4*m+3] = MS.p[i*10]; rm = max(rm, MS.p[i*10]); memcpy(&msv[m*10], MS.p + i*10, 40);
        for (int a = 0; a < 4; a++) mq[4*m+a] = Q ? Q[4*i+a] / 32767.0f : (a == 3);
        if (seen[i] < -1000) { for (int a = 0; a < 18; a++) Pcube[i*18+a] = cube0; Pkey[i] = 1; }
        memcpy(&cube[m*18], &Pcube[i*18], 72); mkey[m] = Pkey[i]; m++; }
      rtcSetSharedGeometryBuffer(gs, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT4, mp.data(), 0, 16, max(m, 1)); if (m == 0) { mp[0] = mp[1] = mp[2] = 1e5; mp[3] = 1e-3; }
      rtcUpdateGeometryBuffer(gs, RTC_BUFFER_TYPE_VERTEX, 0); rtcCommitGeometry(gs);
    }
    S.nm = m;
    if (dy) rtcCommitScene(dy);
    if (m > 0) {   // grids
      float lo[3] = {1e9,1e9,1e9}, hi[3] = {-1e9,-1e9,-1e9};
      for (int i = 0; i < m; i++) for (int a = 0; a < 3; a++) { float R = mp[4*i+3]*S.aoR; lo[a] = min(lo[a], mp[4*i+a]-R); hi[a] = max(hi[a], mp[4*i+a]+R); }
      float cs = rm * 1.7f; int gd3[3]; for (;;) { double tot = 1; for (int a = 0; a < 3; a++) { gd3[a] = (int)((hi[a]-lo[a])/cs) + 1; tot *= gd3[a]; } if (tot < 6e6) break; cs *= 1.25f; }
      S.gx = gd3[0]; S.gy = gd3[1]; S.gz = gd3[2]; S.gcs = cs; for (int a = 0; a < 3; a++) S.gmin[a] = lo[a];
      size_t nc = (size_t)gd3[0]*gd3[1]*gd3[2]; gst.assign(nc + 1, 0);
      auto each = [&](auto fn) { for (int i = 0; i < m; i++) { float R = mp[4*i+3]*S.aoR; int a0[3], a1[3]; for (int a = 0; a < 3; a++) { a0[a] = max(0, (int)((mp[4*i+a]-R-lo[a])/cs)); a1[a] = min(gd3[a]-1, (int)((mp[4*i+a]+R-lo[a])/cs)); }
        for (int z = a0[2]; z <= a1[2]; z++) for (int y = a0[1]; y <= a1[1]; y++) for (int x = a0[0]; x <= a1[0]; x++) {
          float dx = max(0.0f, max(lo[0]+x*cs - mp[4*i], mp[4*i] - lo[0]-(x+1)*cs)), dy2 = max(0.0f, max(lo[1]+y*cs - mp[4*i+1], mp[4*i+1] - lo[1]-(y+1)*cs)), dz = max(0.0f, max(lo[2]+z*cs - mp[4*i+2], mp[4*i+2] - lo[2]-(z+1)*cs));
          if (dx*dx+dy2*dy2+dz*dz < R*R) fn(((size_t)z*gd3[1]+y)*gd3[0]+x, i); } } };
      each([&](size_t q, int) { gst[q+1]++; }); for (size_t q = 0; q < nc; q++) gst[q+1] += gst[q]; git.resize(gst[nc] + 16); vector<int> cur(gst.begin(), gst.end()-1); each([&](size_t q, int i) { git[cur[q]++] = i; });
      S.gst = gst.data(); S.git = git.data();
      if (S.kc[0]+S.kc[1]+S.kc[2] > 0) {
        float l2[2] = {1e9,1e9}, h2[2] = {-1e9,-1e9}; vector<float> uv(m*2); float ext = 1 + S.tmaxk * S.ktan;
        for (int i = 0; i < m; i++) { uv[2*i] = mp[4*i]*S.ku[0]+mp[4*i+1]*S.ku[1]+mp[4*i+2]*S.ku[2]; uv[2*i+1] = mp[4*i]*S.kv[0]+mp[4*i+1]*S.kv[1]+mp[4*i+2]*S.kv[2]; for (int a = 0; a < 2; a++) { float R = mp[4*i+3]*ext; l2[a] = min(l2[a], uv[2*i+a]-R); h2[a] = max(h2[a], uv[2*i+a]+R); } }
        float hc = rm * 1.5f; while ((h2[0]-l2[0])/hc*((h2[1]-l2[1])/hc) > 2e6) hc *= 1.25f; S.hx = (h2[0]-l2[0])/hc+1; S.hy = (h2[1]-l2[1])/hc+1; S.hcs = hc; S.hmin[0] = l2[0]; S.hmin[1] = l2[1];
        hst.assign((size_t)S.hx*S.hy+1, 0);
        auto ea = [&](auto fn) { for (int i = 0; i < m; i++) { float R = mp[4*i+3]*ext; int x0 = max(0,(int)((uv[2*i]-R-l2[0])/hc)), x1 = min(S.hx-1,(int)((uv[2*i]+R-l2[0])/hc)), y0 = max(0,(int)((uv[2*i+1]-R-l2[1])/hc)), y1 = min(S.hy-1,(int)((uv[2*i+1]+R-l2[1])/hc)); for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) fn((size_t)y*S.hx+x, i); } };
        ea([&](size_t q, int) { hst[q+1]++; }); for (size_t q = 0; q+1 < hst.size(); q++) hst[q+1] += hst[q]; hit.resize(hst.back()+16); vector<int> cu(hst.begin(), hst.end()-1); ea([&](size_t q, int i) { hit[cu[q]++] = i; });
        S.hst = hst.data(); S.hit_ = hit.data();
      }
      int nt = 0;
      for (int i = 0; i < m; i++) { int o = idx[i]; float dx = mp[4*i]-last[3*o], dy2 = mp[4*i+1]-last[3*o+1], dz = mp[4*i+2]-last[3*o+2]; float mv = sqrtf(dx*dx+dy2*dy2+dz*dz)/mp[4*i+3];
        bool fresh = seen[o] < -1000 || seen[o] != fi - 1 || lightonly;
        if (fresh || mv > 0.03f || (fi + o) % 5 == 0) { todo[nt++] = i; keep[i] = fresh ? 0.0f : mv > 1.0f ? 0.35f : 0.6f; for (int a = 0; a < 3; a++) last[3*o+a] = mp[4*i+a]; }
        seen[o] = fi; }
      #pragma omp parallel for schedule(dynamic, 1)
      for (int q = 0; q < (nt + 15) / 16; q++) ispc::light_marbles((ispc::Scn*)&S, q*16, min(nt, q*16+16), dirs.data(), nd, todo.data(), keep.data());
      for (int i = 0; i < m; i++) { for (int a = 0; a < 18; a++) if (hidden(cube[i*18+a])) cube[i*18+a] = cube0; if (hidden(mkey[i])) mkey[i] = 1; memcpy(&Pcube[idx[i]*18], &cube[i*18], 72); Pkey[idx[i]] = mkey[i]; }
    }
    double t1 = omp_get_wtime(); acc[0] += t1 - t0;
    if (lightonly) { continue; }
    const int TX = 64, TY = 32; int ntx = (W + TX - 1) / TX, nty = (H + TY - 1) / TY;
    #pragma omp parallel for schedule(dynamic, 1)
    for (int q = 0; q < ntx * nty; q++) {
      float px[TX*TY], py[TX*TY]; static thread_local float o[TX*TY*4]; int id[TX*TY]; int x0 = q % ntx * TX, y0 = q / ntx * TY, x1 = min(W, x0+TX), y1 = min(H, y0+TY), n = 0; int pos[TX*TY];
      for (int by = y0; by < y1; by += 4) for (int bx = x0; bx < x1; bx += 4) for (int y = by; y < min(by+4, y1); y++) for (int x = bx; x < min(bx+4, x1); x++) { px[n] = x+0.5f; py[n] = y+0.5f; pos[n++] = y*W+x; }
      ispc::shade((ispc::Scn*)&S, n, px, py, o, id);
      for (int i = 0; i < n; i++) { float* h = &hdr[(size_t)pos[i]*4]; for (int a = 0; a < 3; a++) h[a] = okf(o[4*i+a]); dep[pos[i]] = o[4*i+3]; ids[pos[i]] = id[i]; }
    }
    double t2 = omp_get_wtime(); acc[1] += t2 - t1; long nflag = 0;
    if (aa > 1) {
      memset(flag.data(), 0, flag.size()); float thr = mf("aathr", 0.055f);
      #pragma omp parallel for schedule(static)
      for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { size_t i = (size_t)y*W+x; auto tm = [&](size_t j, int a) { float v = hdr[j*4+a]*ex; return v/(1+v); };
        for (int e = 0; e < 2; e++) { if (e ? y+1 >= H : x+1 >= W) continue; size_t j = e ? i+W : i+1; float d = max(fabsf(tm(i,0)-tm(j,0)), max(fabsf(tm(i,1)-tm(j,1)), fabsf(tm(i,2)-tm(j,2)))); if (d > thr || (ids[i] != ids[j] && d > 0.018f)) { flag[i] = 1; flag[j] = 1; } } }
      static const float ox[8] = {-0.125f,0.375f,-0.375f,0.125f,0.25f,-0.25f,0.44f,-0.44f}, oy[8] = {-0.375f,-0.125f,0.125f,0.375f,-0.44f,0.44f,0.25f,-0.25f};
      int ns = min(8, aa);
      #pragma omp parallel for schedule(dynamic, 1) reduction(+:nflag)
      for (int q = 0; q < ntx * nty; q++) {
        vector<float> px, py, o; vector<int> pos, id; int x0 = q % ntx * TX, y0 = q / ntx * TY, x1 = min(W, x0+TX), y1 = min(H, y0+TY);
        for (int by = y0; by < y1; by += 4) for (int bx = x0; bx < x1; bx += 4) for (int y = by; y < min(by+4, y1); y++) for (int x = bx; x < min(bx+4, x1); x++) if (flag[(size_t)y*W+x]) { pos.push_back(y*W+x); for (int k = 0; k < ns; k++) { px.push_back(x+0.5f+ox[k]); py.push_back(y+0.5f+oy[k]); } }
        if (pos.empty()) continue; o.resize(px.size()*4+64); id.resize(px.size()+16); nflag += pos.size();
        ispc::shade((ispc::Scn*)&S, px.size(), px.data(), py.data(), o.data(), id.data());
        for (size_t i = 0; i < pos.size(); i++) { float s[3] = {0,0,0}, w = 0; for (int k = 0; k < ns; k++) { float* p = &o[(i*ns+k)*4]; for (int a = 0; a < 3; a++) p[a] = okf(p[a]); float l = 1/(1+max(p[0],max(p[1],p[2]))*ex); for (int a = 0; a < 3; a++) s[a] += p[a]*l; w += l; } float* h = &hdr[(size_t)pos[i]*4]; for (int a = 0; a < 3; a++) h[a] = s[a]/w; }
      }
    }
    double t3 = omp_get_wtime(); acc[2] += t3 - t2;
    // sprites and snow over the depth buffer
    float foc = H * 0.5f / S.tany;
    auto disc = [&](const float* p, float r, const float* col, int type, float a0) {
      float d[3] = {p[0]-S.cam[0], p[1]-S.cam[1], p[2]-S.cam[2]}; float z = d[0]*S.fw[0]+d[1]*S.fw[1]+d[2]*S.fw[2]; if (z < 0.12f) return;
      float x = (d[0]*S.rt[0]+d[1]*S.rt[1]+d[2]*S.rt[2])/z*foc + W*0.5f, y = H*0.5f - (d[0]*S.up[0]+d[1]*S.up[1]+d[2]*S.up[2])/z*foc; float R = r/z*foc; float al = a0; if (R < 0.9f) { al *= R*R/0.81f; R = 0.9f; }
      if (type == 1 && z < 1.2f) al *= max(0.0f, (z-0.35f)/0.85f); if (al < 0.003f) return;
      if (type == 1 && R > 14) { al *= 14/R; }
      int x0 = max(0,(int)floorf(x-R)), x1 = min(W-1,(int)ceilf(x+R)), y0 = max(0,(int)floorf(y-R)), y1 = min(H-1,(int)ceilf(y+R));
      for (int yy = y0; yy <= y1; yy++) for (int xx = x0; xx <= x1; xx++) { size_t i = (size_t)yy*W+xx; if (dep[i] < z) continue; float dx = (xx+0.5f-x)/R, dy2 = (yy+0.5f-y)/R, q = dx*dx+dy2*dy2; if (q >= 1) continue; float* h = &hdr[i*4];
        if (type == 0) { float k = (1-q)*(1-q)*al; for (int a = 0; a < 3; a++) h[a] += col[a]*k; }
        else if (type == 1) { float k = min(1.0f, (1-q)*(1-q)*1.6f)*al; for (int a = 0; a < 3; a++) h[a] += (col[a]-h[a])*k; }
        else if (type == 2) { float s = max(0.0f, 1-sqrtf(q)); float k = (s*s*s*s*0.8f + s*s*(0.0035f/(fabsf(dx*dy2)+0.004f)))*al; for (int a = 0; a < 3; a++) h[a] += col[a]*k; }
        else if (type == 3) { float e = sqrtf(q); float k = min(1.0f,(1-e)*R*0.35f)*(0.75f+0.5f*e*e*e)*al; for (int a = 0; a < 3; a++) h[a] += col[a]*k; }
        else { float k = q < 0.8f ? al : al*(1-q)*5; for (int a = 0; a < 3; a++) h[a] += (col[a]-h[a])*k; } } };
    for (int i = 0; i < nsp; i++) { const float* p = SP.p + 8*i; float tw = 0.75f + 0.25f*sinf(S.t*(0.8f+rnd(i)*1.5f) + rnd(i+999)*6.28f); disc(p, p[3], p+4, 3, tw); }
    if (PO.p) for (int i = PO.p[f]; i < PO.p[f+1]; i++) { const float* p = PD.p + 8*(size_t)i; disc(p, p[3], p+4, (int)p[7], 1.0f); }
    if (nsn > 0 && sng > 0) for (int i = 0; i < nsn; i++) {
      float b[3] = {rnd(i*3+1)*sL, rnd(i*3+2)*sL, rnd(i*3+3)*sL}; float s = 0.7f + 0.6f*rnd(i+70001); float ph = rnd(i+90001)*6.28f; float p[3];
      float q[3] = {b[0] + swx*S.t*s + 0.22f*sinf(S.t*0.9f*s+ph), b[1] + swy*S.t*s + 0.22f*cosf(S.t*0.7f*s+ph*2), b[2] - sv*S.t*s};
      for (int a = 0; a < 3; a++) { float u = q[a] - S.cam[a] + sL*0.5f; u -= floorf(u/sL)*sL; p[a] = S.cam[a] + u - sL*0.5f; }
      disc(p, sr*(0.6f+0.8f*rnd(i+50021)), snc, 1, sng); }
    double t4 = omp_get_wtime(); acc[3] += t4 - t3;
    // depth of field: the far part of the picture, blurred without letting the sharp part bleed into it, then the near part over everything
    if (FO.p) {
      const float* fo = FO.p + 3*(size_t)f; const int Q = 2; int w = (W+Q-1)/Q, h = (H+Q-1)/Q; coc.resize((size_t)W*H);
      #pragma omp parallel for schedule(static)
      for (long i = 0; i < (long)W*H; i++) { float z = max(0.05f, dep[i]); float c0 = 1 - fo[0]/z; coc[i] = c0 > 0 ? min(1.0f, max(0.0f, c0 - 0.03f)*fo[1])*1.0f : -min(1.0f, max(0.0f, -c0 - 0.06f)*fo[2]); }
      for (int side = 0; side < 2; side++) {
        if ((side == 0 ? fo[1] : fo[2]) <= 0) continue;
        const int NL = 4; static const float lv[NL] = {0.12f, 0.30f, 0.60f, 1.0f}; vector<VF> L(NL); float Rm = W*mf("dofmax", 0.016f)/Q;
        for (int l = 0; l < NL; l++) {
          VF a((size_t)w*h*3, 0.0f), b((size_t)w*h*3, 0.0f), t2((size_t)w*h*3);
          #pragma omp parallel for schedule(static)
          for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { float s[3] = {0,0,0}, sw = 0; int n = 0; for (int yy = y*Q; yy < min(H, y*Q+Q); yy++) for (int xx = x*Q; xx < min(W, x*Q+Q); xx++) { size_t i = (size_t)yy*W+xx; float c0 = side == 0 ? coc[i] : -coc[i]; float wt = min(1.0f, max(0.0f, (c0 - 0.35f*lv[l])/(0.3f*lv[l]) )); if (side == 0 && l == 0) wt = c0 > 0.02f; for (int a_ = 0; a_ < 3; a_++) s[a_] += min(hdr[i*4+a_], 12.0f)*wt; sw += wt; n++; }
            size_t j = ((size_t)y*w+x)*3; for (int a_ = 0; a_ < 3; a_++) a[j+a_] = s[a_]/n; b[j] = sw/n; }
          int r = max(1, (int)lroundf(Rm*lv[l]*0.62f)); for (int k = 0; k < 3; k++) { boxblur(a, t2, w, h, r); boxblur(b, t2, w, h, r); }
          L[l].resize((size_t)w*h*4); for (size_t j = 0; j < (size_t)w*h; j++) { float q = max(1e-4f, b[j*3]); for (int a_ = 0; a_ < 3; a_++) L[l][j*4+a_] = a[j*3+a_]/q; L[l][j*4+3] = min(1.0f, b[j*3]); }
        }
        #pragma omp parallel for schedule(static)
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { size_t i = (size_t)y*W+x; float c0 = side == 0 ? coc[i] : -coc[i];
          float u = min((float)w-1.001f, max(0.0f, (x+0.5f)/Q-0.5f)), v = min((float)h-1.001f, max(0.0f, (y+0.5f)/Q-0.5f)); int ix = (int)u, iy = (int)v; float fx = u-ix, fy = v-iy; size_t j = (size_t)iy*w+ix;
          auto sm = [&](int l, float* o) { const float* p = &L[l][j*4]; const float* q = &L[l][min((size_t)w*h-2, j+w)*4]; for (int a_ = 0; a_ < 4; a_++) { float t0_ = p[a_]+(p[a_+4]-p[a_])*fx, t1_ = q[a_]+(q[a_+4]-q[a_])*fx; o[a_] = t0_+(t1_-t0_)*fy; } };
          float* hh = &hdr[i*4];
          if (side == 0) { if (c0 <= 0.02f) continue; float o0[4], o1[4]; int l = 0; while (l < NL-1 && c0 > lv[l+1]) l++; if (c0 < lv[0]) { sm(0, o0); float k = c0/lv[0]; for (int a_ = 0; a_ < 3; a_++) hh[a_] += (o0[a_]-hh[a_])*k; } else { sm(l, o0); sm(min(l+1, NL-1), o1); float k = l == NL-1 ? 0 : (c0-lv[l])/(lv[l+1]-lv[l]); if (o1[3] < 0.02f) k = 0; for (int a_ = 0; a_ < 3; a_++) hh[a_] = o0[a_]+(o1[a_]-o0[a_])*k; } }
          else for (int l = 0; l < NL; l++) { float o0[4]; sm(l, o0); float k = min(1.0f, o0[3]*1.6f)*(l == 0 ? min(1.0f, max(0.0f, c0)/lv[0]) : 1.0f); if (k > 0.002f) for (int a_ = 0; a_ < 3; a_++) hh[a_] += (o0[a_]-hh[a_])*k; } }
      }
    }
    // bloom
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < bh; y++) for (int x = 0; x < bw; x++) { float s[3] = {0,0,0}; int n = 0; for (int yy = y*4; yy < min(H,y*4+4); yy++) for (int xx = x*4; xx < min(W,x*4+4); xx++) { float* h = &hdr[((size_t)yy*W+xx)*4]; float l = max(h[0],max(h[1],h[2]))*ex; float k = l > 0.75f ? min(1.0f,(l-0.75f)*0.7f)*min(1.0f, 14.0f/l) : 0; for (int a = 0; a < 3; a++) s[a] += h[a]*k; n++; } for (int a = 0; a < 3; a++) bl[((size_t)y*bw+x)*3+a] = s[a]/n; }
    int sc = max(1, (int)lroundf(min(W,H)/1080.0f*2)); for (int k = 0; k < 2; k++) boxblur(bl, bt, bw, bh, sc); b2 = bl; for (int k = 0; k < 2; k++) boxblur(b2, bt, bw, bh, sc*4); b3 = b2; for (int k = 0; k < 2; k++) boxblur(b3, bt, bw, bh, sc*13);
    for (size_t i = 0; i < bl.size(); i++) bl[i] = (bl[i]*0.34f + b2[i]*0.42f + b3[i]*0.50f) * blm;
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < H; y++) { vector<float> r(W), g2(W), b(W); float v = (y+0.5f)/4-0.5f; int iy = clamp((int)floorf(v),0,bh-2); float fy = clamp(v-iy,0.0f,1.0f);
      for (int x = 0; x < W; x++) { float u = (x+0.5f)/4-0.5f; int ix = max(0, min((int)u, bw-2)); float fx = max(0.0f, min(u-ix, 1.0f)); const float* p = &bl[((size_t)iy*bw+ix)*3]; const float* q = p + bw*3; float s[3]; for (int a = 0; a < 3; a++) { float t0_ = p[a]+(p[a+3]-p[a])*fx, t1_ = q[a]+(q[a+3]-q[a])*fx; s[a] = t0_+(t1_-t0_)*fy; }
        float* h = &hdr[((size_t)y*W+x)*4]; r[x] = h[0]+s[0]; g2[x] = h[1]+s[1]; b[x] = h[2]+s[2]; }
      ispc::tonemap(W, r.data(), g2.data(), b.data(), &out[(size_t)y*W*3], ex, 0, y, W, H, vig, fade, f*131); }
    fwrite(out.data(), 1, out.size(), stdout); fflush(stdout);
    double t5 = omp_get_wtime(); acc[4] += t5 - t4; acc[5] += (double)nflag/W/H; nf++;
    if (getenv("XV") || nf % 60 == 0) fprintf(stderr, "f%d light %.3f prim %.3f aa %.3f (%.0f%%) snow %.3f post %.3f | m=%d\n", f, acc[0]/nf, acc[1]/nf, acc[2]/nf, acc[5]/nf*100, acc[3]/nf, acc[4]/nf, m);
  }
  return 0;
}
