// Grid kernels for route.py (compiled on demand with g++; not needed to regenerate the board).
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <queue>
#include <vector>

static const int DX[8] = {1, 1, 0, -1, -1, -1, 0, 1};
static const int DY[8] = {0, 1, 1, 1, 0, -1, -1, -1};

extern "C" {

// Nodes within `r` of segment (ax,ay)-(bx,by); all in grid units. Returns count.
int stamp_seg(int W, int H, double ax, double ay, double bx, double by, double r, int32_t *out, int cap) {
    int n = 0;
    int x0 = std::max(0, (int)std::floor(std::min(ax, bx) - r)), x1 = std::min(W - 1, (int)std::ceil(std::max(ax, bx) + r));
    int y0 = std::max(0, (int)std::floor(std::min(ay, by) - r)), y1 = std::min(H - 1, (int)std::ceil(std::max(ay, by) + r));
    double dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy, r2 = (r - 1e-6) * (r - 1e-6);
    for (int y = y0; y <= y1; y++)
        for (int x = x0; x <= x1; x++) {
            double t = L > 0 ? std::max(0.0, std::min(1.0, ((x - ax) * dx + (y - ay) * dy) / L)) : 0;
            double ex = x - ax - t * dx, ey = y - ay - t * dy;
            if (ex * ex + ey * ey < r2 && n < cap) out[n++] = y * W + x;
        }
    return n;
}

struct Q { float f, g; int s; bool operator<(const Q &o) const { return f > o.f || (f == o.f && s > o.s); } };

static std::vector<float> G;
static std::vector<int> P, Gen;
static int gen = 0;
static void reset(size_t n) {
    if (G.size() < n) { G.resize(n); P.resize(n); Gen.assign(n, 0); gen = 0; }
    gen++;
}
static inline bool better(int s, float g, int par) {
    if (Gen[s] == gen && G[s] <= g) return false;
    Gen[s] = gen; G[s] = g; P[s] = par; return true;
}
static inline float oct_box(int x, int y, const int *bb) {
    float dx = std::max({bb[0] - x, 0, x - bb[2]}), dy = std::max({bb[1] - y, 0, y - bb[3]});
    return dx + dy - 0.586f * std::min(dx, dy);
}

// Single-trace multi-source A*. state = layer*W*H + node.
// st/us/hist are per layer (NL*W*H); vst is the via legality map (W*H), vus/vhist via usage (NL*W*H).
int astar_single(int W, int H, int NL, int net, const uint8_t *allowed_layers,
                 const int32_t *st, const uint16_t *us, const float *hist,
                 const int32_t *vst, const uint16_t *vus, float pres, float via_cost,
                 const int32_t *src, int nsrc, const uint8_t *target, const uint8_t *tvia,
                 const int *tbb, const int *win, int *path, int cap) {
    int N = W * H;
    reset((size_t)NL * N + 1);
    std::priority_queue<Q> q;
    const int GOAL = NL * N;
    for (int i = 0; i < nsrc; i++)
        if (better(src[i], 0, -1)) q.push({oct_box(src[i] % W, (src[i] % N) / W, tbb), 0, src[i]});
    auto via_pen = [&](int node) {
        float c = via_cost;
        for (int l = 0; l < NL; l++) c += pres * 4.0f * vus[l * N + node] + hist[l * N + node];
        return c;
    };
    auto via_ok = [&](int node) { return vst[node] == 0 || vst[node] == net; };
    long iter = 0;
    while (!q.empty()) {
        Q c = q.top(); q.pop();
        if (c.g > G[c.s]) continue;
        if (c.s == GOAL) {
            int s = P[GOAL], n = 0;
            while (s >= 0 && n < cap) { path[n++] = s; s = P[s]; }
            return n;
        }
        if (++iter > 6000000) break;
        int l = c.s / N, node = c.s % N, x = node % W, y = node / W;
        if (target[c.s]) {
            float extra = 0;
            bool ok = true;
            if (tvia) { ok = via_ok(node); if (ok) extra = tvia[node] == 2 ? 0 : via_pen(node); }
            if (ok && better(GOAL, c.g + extra, c.s)) q.push({c.g + extra, c.g + extra, GOAL});
        }
        int pd = -1;
        if (P[c.s] >= 0 && P[c.s] / N == l) {
            int pn = P[c.s] % N, ux = x - pn % W, uy = y - pn / W;
            for (int d = 0; d < 8; d++) if (DX[d] == ux && DY[d] == uy) pd = d;
        }
        for (int d = 0; d < 8; d++) {
            int nx = x + DX[d], ny = y + DY[d];
            if (nx < win[0] || ny < win[1] || nx > win[2] || ny > win[3]) continue;
            int nn = ny * W + nx, s = l * N + nn;
            if (st[s] != 0 && st[s] != net) continue;
            float step = (d & 1) ? 1.4142f : 1.0f;
            float ng = c.g + step * (1 + hist[s]) * (1 + pres * us[s]);
            if (pd >= 0 && d != pd) ng += ((d - pd + 8) % 8 == 1 || (pd - d + 8) % 8 == 1) ? 0.2f : 2.0f;
            if (better(s, ng, c.s)) q.push({ng + 1.2f * oct_box(nx, ny, tbb), ng, s});
        }
        if (via_ok(node)) {
            float vp = via_pen(node);
            for (int m = 0; m < NL; m++) {
                if (m == l || !allowed_layers[m]) continue;
                int s = m * N + node;
                if (st[s] != 0 && st[s] != net) continue;
                if (better(s, c.g + vp, c.s)) q.push({c.g + vp + 1.2f * oct_box(x, y, tbb), c.g + vp, s});
            }
        }
    }
    return 0;
}

// Coupled-pair A* on one layer per search, direction-constrained. state = (layer*N + node)*8 + dir.
int astar_pair(int W, int H, int NL, const int32_t *st, int netkey, const uint16_t *us, const float *hist, float pres,
               int nstart, const int *ss /*layer,x,y,dir*/, const float *scost,
               int ngoal, const int *gs, const float *gcost, const int *win, int *path, int cap, int *which, float wh) {
    int N = W * H;
    size_t NS = (size_t)NL * N * 8;
    reset(NS + 1);
    static std::vector<uint8_t> run;
    if (run.size() < NS) run.resize(NS);
    static std::vector<int> gmap, smap;
    if (gmap.size() < NS) gmap.assign(NS, -1);
    const int GOAL = (int)NS;
    int bb[4] = {W, H, 0, 0};
    std::vector<int> touched;
    for (int i = 0; i < ngoal; i++) {
        int s = ((gs[4 * i] * N) + gs[4 * i + 2] * W + gs[4 * i + 1]) * 8 + gs[4 * i + 3];
        if (gmap[s] < 0 || gcost[i] < gcost[gmap[s]]) { if (gmap[s] < 0) touched.push_back(s); gmap[s] = i; }
        bb[0] = std::min(bb[0], gs[4 * i + 1]); bb[1] = std::min(bb[1], gs[4 * i + 2]);
        bb[2] = std::max(bb[2], gs[4 * i + 1]); bb[3] = std::max(bb[3], gs[4 * i + 2]);
    }
    std::priority_queue<Q> q;
    std::vector<std::pair<int, int>> startof;
    for (int i = 0; i < nstart; i++) {
        int s = ((ss[4 * i] * N) + ss[4 * i + 2] * W + ss[4 * i + 1]) * 8 + ss[4 * i + 3];
        if (better(s, scost[i], -2 - i)) { run[s] = 0; q.push({scost[i] + wh * oct_box(ss[4 * i + 1], ss[4 * i + 2], bb), scost[i], s}); }
    }
    long iter = 0;
    int result = 0;
    while (!q.empty()) {
        Q c = q.top(); q.pop();
        if (c.g > G[c.s]) continue;
        if (c.s == GOAL) {
            int s = P[GOAL], n = 0;
            which[1] = gmap[s];
            while (s >= 0 && n < cap) { path[n++] = s / 8; if (P[s] < -1) { which[0] = -2 - P[s]; break; } s = P[s]; }
            result = n;
            break;
        }
        if (++iter > 16000000) break;
        int sn = c.s / 8, d = c.s % 8, l = sn / N, node = sn % N, x = node % W, y = node / W;
        if (gmap[c.s] >= 0 && P[c.s] >= 0) {
            float ng = c.g + gcost[gmap[c.s]];
            if (better(GOAL, ng, c.s)) q.push({ng, ng, GOAL});
        }
        for (int turn = -1; turn <= 1; turn++) {
            if (turn && run[c.s] < 4) continue;
            int nd = (d + turn + 8) % 8, nx = x + DX[nd], ny = y + DY[nd];
            if (nx < win[0] || ny < win[1] || nx > win[2] || ny > win[3]) continue;
            int m = l * N + ny * W + nx;
            if (st[m] != 0 && st[m] != netkey) continue;
            float step = (nd & 1) ? 1.4142f : 1.0f;
            float ng = c.g + step * (1 + hist[m]) * (1 + pres * us[m]) + (turn ? 6 : 0);
            int s = m * 8 + nd;
            if (better(s, ng, c.s)) {
                run[s] = turn ? 0 : std::min(run[c.s] + 1, 200);
                q.push({ng + wh * oct_box(nx, ny, bb), ng, s});
            }
        }
    }
    for (int s : touched) gmap[s] = -1;
    return result;
}
}
