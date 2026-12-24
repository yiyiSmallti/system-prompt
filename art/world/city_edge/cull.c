/* 可见性剔除：从城内许多机位各画一张深度加编号图，记下真正露过面的三角形。
   只做最近深度和镂空测试，不着色；每个线程画一台相机。 */
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct { float x, y, w, u, v; } V;

/* 画一台相机。zb/id：最近的正面；z2/i2：第二近的正面（可空）；z0/i0：不分正反最近的面（可空），反面记成 -2-编号。
   P: nt*3*3，UV: nt*3*2，mk: 每个三角形用第几张镂空图（-1 不镂空），mw/mh/md: 镂空图，m: 行主序 3x4，e: 眼睛 */
static void draw(int nt, const float *P, const float *UV, const int *mk, const int *mw, const int *mh, const unsigned char *const *md,
                 const float *m, const float *e, float f, int W, int H, float nearz, float *zb, int *id, float *z2, int *i2, float *z0, int *i0)
{
    for (long i = 0; i < (long)W * H; i++) { zb[i] = 0; id[i] = -1; }
    if (z2) for (long i = 0; i < (long)W * H; i++) { z2[i] = 0; i2[i] = -1; }
    if (z0) for (long i = 0; i < (long)W * H; i++) { z0[i] = 0; i0[i] = -1; }
    for (int i = 0; i < nt; i++) {
        const float *q = P + i * 9;
        float ax = q[3] - q[0], ay = q[4] - q[1], az = q[5] - q[2], bx = q[6] - q[0], by = q[7] - q[1], bz = q[8] - q[2];
        float nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx;
        int back = nx * (e[0] - q[0]) + ny * (e[1] - q[1]) + nz * (e[2] - q[2]) <= 0;
        if (back && !z0) continue;
        float cx[3], cy[3], cz[3]; int in = 0;
        for (int k = 0; k < 3; k++) {
            const float *p = q + k * 3;
            cx[k] = m[0] * p[0] + m[1] * p[1] + m[2] * p[2] + m[3];
            cy[k] = m[4] * p[0] + m[5] * p[1] + m[6] * p[2] + m[7];
            cz[k] = m[8] * p[0] + m[9] * p[1] + m[10] * p[2] + m[11];
            in += cz[k] > nearz;
        }
        if (!in) continue;
        float hx = W * .5f / f, hy = H * .5f / f;
        if ((cx[0] > hx * cz[0] && cx[1] > hx * cz[1] && cx[2] > hx * cz[2]) || (cx[0] < -hx * cz[0] && cx[1] < -hx * cz[1] && cx[2] < -hx * cz[2]) ||
            (cy[0] > hy * cz[0] && cy[1] > hy * cz[1] && cy[2] > hy * cz[2]) || (cy[0] < -hy * cz[0] && cy[1] < -hy * cz[1] && cy[2] < -hy * cz[2])) continue;
        V po[4]; int np = 0;
        for (int k = 0; k < 3; k++) {
            int j = (k + 1) % 3, a = cz[k] > nearz, b = cz[j] > nearz;
            if (a) { V v = {cx[k], cy[k], cz[k], UV[i * 6 + k * 2], UV[i * 6 + k * 2 + 1]}; po[np++] = v; }
            if (a != b) {
                float t = (nearz - cz[k]) / (cz[j] - cz[k]);
                V v = {cx[k] + (cx[j] - cx[k]) * t, cy[k] + (cy[j] - cy[k]) * t, nearz, UV[i * 6 + k * 2] + (UV[i * 6 + j * 2] - UV[i * 6 + k * 2]) * t,
                       UV[i * 6 + k * 2 + 1] + (UV[i * 6 + j * 2 + 1] - UV[i * 6 + k * 2 + 1]) * t};
                po[np++] = v;
            }
        }
        for (int k = 0; k < np; k++) { float w = 1 / po[k].w; po[k].x = W * .5f + po[k].x * f * w; po[k].y = H * .5f - po[k].y * f * w; po[k].w = w; po[k].u *= w; po[k].v *= w; }
        const unsigned char *a8 = mk[i] >= 0 ? md[mk[i]] : 0;
        int tw = a8 ? mw[mk[i]] : 0, th = a8 ? mh[mk[i]] : 0;
        for (int k = 2; k < np; k++) {
            V *A = po, *B = po + k - 1, *C = po + k;
            float ar = (B->x - A->x) * (C->y - A->y) - (C->x - A->x) * (B->y - A->y);
            if (fabsf(ar) < 1e-9f) continue;
            float ia = 1 / ar;
            float x0 = fminf(A->x, fminf(B->x, C->x)), x1 = fmaxf(A->x, fmaxf(B->x, C->x)), y0 = fminf(A->y, fminf(B->y, C->y)), y1 = fmaxf(A->y, fmaxf(B->y, C->y));
            if (x1 < 0 || y1 < 0 || x0 >= W || y0 >= H) continue;
            int sx = x0 < 0 ? 0 : (int)x0, lx = x1 > W - 1 ? W - 1 : (int)x1, sy = y0 < 0 ? 0 : (int)y0, ly = y1 > H - 1 ? H - 1 : (int)y1;
            for (int y = sy; y <= ly; y++) {
                float py = y + .5f;
                float w0 = ((B->x - (sx + .5f)) * (C->y - py) - (C->x - (sx + .5f)) * (B->y - py)) * ia, w1 = ((C->x - (sx + .5f)) * (A->y - py) - (A->x - (sx + .5f)) * (C->y - py)) * ia;
                float d0 = -(C->y - B->y) * ia, d1 = -(A->y - C->y) * ia;
                long r = (long)y * W;
                for (int x = sx; x <= lx; x++, w0 += d0, w1 += d1) {
                    float w2 = 1 - w0 - w1;
                    if (w0 < 0 || w1 < 0 || w2 < 0) continue;
                    float iw = w0 * A->w + w1 * B->w + w2 * C->w;
                    if (z0) { if (iw <= z0[r + x] && (back || iw <= z2[r + x])) continue; }
                    else if (iw <= zb[r + x]) continue;
                    if (a8) {
                        float z = 1 / iw, u = (w0 * A->u + w1 * B->u + w2 * C->u) * z, v = (w0 * A->v + w1 * B->v + w2 * C->v) * z;
                        int tx = (int)((u - floorf(u)) * tw), ty = (int)((1 - (v - floorf(v))) * th);
                        if (tx >= tw) tx = tw - 1;
                        if (ty >= th) ty = th - 1;
                        if (ty < 0) ty = 0;
                        if (a8[(long)ty * tw + tx] < 128) continue;
                    }
                    if (z0 && iw > z0[r + x]) { z0[r + x] = iw; i0[r + x] = back ? -2 - i : i; }
                    if (back) continue;
                    if (iw > zb[r + x]) {
                        if (z2) { z2[r + x] = zb[r + x]; i2[r + x] = id[r + x]; }
                        zb[r + x] = iw; id[r + x] = i;
                    } else if (z2 && iw > z2[r + x]) { z2[r + x] = iw; i2[r + x] = i; }
                }
            }
        }
    }
}

/* cams: nc*12，eyes: nc*3，grp: 每个三角形属于哪个连通件；tb、gb: 每个三角形、每个连通件在单个机位里最多露出多少像素 */
void see(int nt, const float *P, const float *UV, const int *mk, const int *mw, const int *mh, const unsigned char *const *md,
         int nc, const float *cams, const float *eyes, float f, int W, int H, float nearz, int ng, const int *grp, int *tb, int *gb)
{
#pragma omp parallel
    {
        float *zb = malloc(sizeof(float) * W * H);
        int *id = malloc(sizeof(int) * W * H);
        int *cnt = calloc(nt, sizeof(int)), *gc = calloc(ng, sizeof(int)), *tm = calloc(nt, sizeof(int)), *gm = calloc(ng, sizeof(int));
#pragma omp for schedule(dynamic, 1)
        for (int c = 0; c < nc; c++) {
            draw(nt, P, UV, mk, mw, mh, md, cams + c * 12, eyes + c * 3, f, W, H, nearz, zb, id, 0, 0, 0, 0);
            for (long i = 0; i < (long)W * H; i++) if (id[i] >= 0) { cnt[id[i]]++; gc[grp[id[i]]]++; }
            for (long i = 0; i < (long)W * H; i++) if (id[i] >= 0) {
                int t = id[i], g = grp[t];
                if (cnt[t] > tm[t]) tm[t] = cnt[t];
                if (gc[g] > gm[g]) gm[g] = gc[g];
            }
            for (long i = 0; i < (long)W * H; i++) if (id[i] >= 0) { cnt[id[i]] = 0; gc[grp[id[i]]] = 0; }
        }
#pragma omp critical
        {
            for (int i = 0; i < nt; i++) if (tm[i] > tb[i]) tb[i] = tm[i];
            for (int i = 0; i < ng; i++) if (gm[i] > gb[i]) gb[i] = gm[i];
        }
        free(zb); free(id); free(cnt); free(gc); free(tm); free(gm);
    }
}

/* 质检。bk：每个三角形以反面示人的像素总数；fz：和后面一层贴得太近（会闪）的像素总数，pz 是后面那层的编号；
   bc、fc：看得最清楚的机位号；vs：露出的像素总数；hole：每台相机里低于地平线却什么都没画到的像素数。
   eps(z) = max(e0, e1*z*z)，对应 24 位深度、近裁剪 0.3 米。 */
void probe(int nt, const float *P, const float *UV, const int *mk, const int *mw, const int *mh, const unsigned char *const *md,
           int nc, const float *cams, const float *eyes, float f, int W, int H, float nearz, float e0, float e1,
           int *bk, int *bc, int *fz, int *fc, int *pz, int *vs, int *hole)
{
    int *bm = calloc(nt, sizeof(int)), *fm = calloc(nt, sizeof(int));
#pragma omp parallel
    {
        float *zb = malloc(sizeof(float) * W * H), *z2 = malloc(sizeof(float) * W * H), *z0 = malloc(sizeof(float) * W * H);
        int *id = malloc(sizeof(int) * W * H), *i2 = malloc(sizeof(int) * W * H), *i0 = malloc(sizeof(int) * W * H);
        int *cb = calloc(nt, sizeof(int)), *cf = calloc(nt, sizeof(int)), *cp = calloc(nt, sizeof(int)), *cv = calloc(nt, sizeof(int));
#pragma omp for schedule(dynamic, 1)
        for (int c = 0; c < nc; c++) {
            const float *m = cams + c * 12;
            draw(nt, P, UV, mk, mw, mh, md, m, eyes + c * 3, f, W, H, nearz, zb, id, z2, i2, z0, i0);
            int h = 0;
            for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
                long i = (long)y * W + x;
                if (i0[i] <= -2) cb[-2 - i0[i]]++;
                if (id[i] >= 0) cv[id[i]]++;
                if (id[i] >= 0 && i2[i] >= 0) {
                    float a = 1 / zb[i], b = 1 / z2[i];
                    if (b - a < fmaxf(e0, e1 * a * a)) { cf[id[i]]++; cp[id[i]] = i2[i]; }
                }
                if (i0[i] == -1) {                            /* 视线的竖直分量 */
                    float dx = (x + .5f - W * .5f) / f, dy = -(y + .5f - H * .5f) / f;
                    float vz = m[2] * dx + m[6] * dy + m[10], n = sqrtf(dx * dx + dy * dy + 1);
                    if (vz / n < -fmaxf(.006f, (eyes[c * 3 + 2] + 3) / 1000)) h++;   /* 地和海的远边在一千多米外，再往上是天 */
                }
            }
            hole[c] = h;
#pragma omp critical
            for (int t = 0; t < nt; t++) {
                if (cb[t]) { bk[t] += cb[t]; if (cb[t] > bm[t] || (cb[t] == bm[t] && c < bc[t])) { bm[t] = cb[t]; bc[t] = c; } cb[t] = 0; }
                if (cf[t]) { fz[t] += cf[t]; if (cf[t] > fm[t] || (cf[t] == fm[t] && c < fc[t])) { fm[t] = cf[t]; fc[t] = c; pz[t] = cp[t]; } cf[t] = 0; }
            }
        }
#pragma omp critical
        for (int t = 0; t < nt; t++) vs[t] += cv[t];
        free(zb); free(id); free(z2); free(i2); free(z0); free(i0); free(cb); free(cf); free(cp); free(cv);
    }
    free(bm); free(fm);
}

/* 连通件：v 是每个三角形三个焊接后的顶点号；out 写连通件号（按首次出现编号），返回个数 */
static int root(int *p, int i) { while (p[i] != i) { p[i] = p[p[i]]; i = p[i]; } return i; }
int parts(int nt, int nv, const int *v, int *out)
{
    int *p = malloc(sizeof(int) * nv), *lab = malloc(sizeof(int) * nv), n = 0;
    for (int i = 0; i < nv; i++) { p[i] = i; lab[i] = -1; }
    for (int i = 0; i < nt; i++) {
        int a = root(p, v[i * 3]), b = root(p, v[i * 3 + 1]), c = root(p, v[i * 3 + 2]);
        if (b != a) p[b] = a;
        if (c != a) p[root(p, c)] = a;
    }
    for (int i = 0; i < nt; i++) { int r = root(p, v[i * 3]); if (lab[r] < 0) lab[r] = n++; out[i] = lab[r]; }
    free(p); free(lab);
    return n;
}
