"""0/1 Knapsack Blitz solver — exact, stdlib only.

Reads the batch from /input/<id>.in, writes answers to /output/<id>.out.
One case at a time, the cheapest exact method for that case is chosen:

  * every usable item fits            -> sum of values
  * capacity DP via SWAR bitsets      -> n*W small (W up to ~2M cells)
  * value DP (list, at-least)         -> n*total_value small
  * value DP via class D&C (monge)    -> value DP with big same-value classes
  * meet in the middle                 -> n <= 34
  * plain capacity DP (comprehension)  -> safety fallback

The capacity DP packs the "max value for weight <= w" table into one
Python bigint: each weight gets a field of f bits (f = bits of the total
value + 1 guard bit).  Per item the transition is a handful of C-level
bigint ops (shift / add / fieldwise max via the guard-bit trick), so an
item costs O(W*f/wordsize) C work instead of O(W) Python loop steps.
No item is ever taken twice; all methods are exact.
"""

import os
from bisect import bisect_right
from itertools import accumulate

INF = 10 ** 30


# ---------------------------------------------------------------- parsing

def _dirs():
    """Input/output locations: under the local process driver the
    sandbox mounts arrive as env vars; on the server they are the
    literal /input and /output mounts.  Env values are read as paths
    (data), never executed."""
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR') or '/input'
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
    return in_dir, out_dir


def read_cases():
    in_dir, _ = _dirs()
    names = [n for n in os.listdir(in_dir)
             if os.path.isfile(os.path.join(in_dir, n))]
    name = names[0]
    with open(os.path.join(in_dir, name), 'rb') as fh:
        nums = list(map(int, fh.read().split()))
    pos = 0
    t = nums[pos]
    pos += 1
    cases = []
    for _ in range(t):
        n, w = nums[pos], nums[pos + 1]
        pos += 2
        items = []
        for _ in range(n):
            items.append((nums[pos], nums[pos + 1]))
            pos += 2
        cases.append((w, items))
    return name, cases


# ------------------------------------------------------- capacity DP (SWAR)

_SWAR_CONSTS = {}


def _swar_consts(w_cap, v_tot):
    """(rep, guard, low, f) for a case; cached because many batches
    repeat the same (capacity, total-value) shape."""
    f = v_tot.bit_length() + 1
    key = (w_cap, f)
    got = _SWAR_CONSTS.get(key)
    if got is None:
        rep = ((1 << (f * (w_cap + 1))) - 1) // ((1 << f) - 1)
        got = (rep, rep << (f - 1), (1 << f) - 1, f)
        if len(_SWAR_CONSTS) < 4096:
            _SWAR_CONSTS[key] = got
    return got


def cap_swar(w_cap, items, v_tot):
    """Max value, weight <= w_cap. items: usable, value > 0.
    One bigint holds the dp table, one field per weight."""
    rep, guard, low, f = _swar_consts(w_cap, v_tot)
    shift_bits = f - 1
    dp = 0
    for wt, val in items:
        s = (dp + val * rep) << (f * wt)
        m = (((s | guard) - dp) & guard) >> shift_bits
        exp = m * low
        dp = dp ^ ((dp ^ s) & exp)
    return (dp >> (f * w_cap)) & low


def cap_list(w_cap, items):
    """Plain comprehension capacity DP (fallback)."""
    dp = [0] * (w_cap + 1)
    for wt, val in items:
        if wt > w_cap:
            continue
        cand = [x + val for x in dp[:w_cap + 1 - wt]]
        dp = [a if a >= b else b for a, b in zip(dp, [0] * wt + cand)]
    return dp[w_cap]


# ---------------------------------------------------------- value DP (list)

def val_list(v_tot, items, w_cap):
    """dp[v] = min weight for total value >= v (nondecreasing in v).
    Answer = largest v with dp[v] <= w_cap."""
    dp = [0] + [INF] * v_tot
    for wt, val in items:
        if val > v_tot:
            continue
        cand = [wt] * val + [x + wt for x in dp[:v_tot + 1 - val]]
        dp = [a if a < b else b for a, b in zip(dp, cand)]
    return bisect_right(dp, w_cap) - 1


def val_dc(v_tot, items, w_cap):
    """Value DP where big same-value classes are handled by a
    divide-and-conquer min-plus convolution (monge: the class's prefix
    sums are convex, so the argmin is monotone).  Small classes fall
    back to plain item transitions.  Same at-least semantics as
    val_list."""
    by_val = {}
    for wt, val in items:
        by_val.setdefault(val, []).append(wt)
    dp = [0] + [INF] * v_tot
    for val, wts in by_val.items():
        if len(wts) < 40:
            for wt in wts:
                cand = [wt] * val + [x + wt for x in dp[:v_tot + 1 - val]]
                dp = [a if a < b else b for a, b in zip(dp, cand)]
            continue
        wts.sort()
        m = len(wts)
        pref = [0] * (m + 1)
        for i, w in enumerate(wts):
            pref[i + 1] = pref[i] + w
        ndp = dp[:]
        for r in range(val):
            top = (v_tot - r) // val
            if top < 0:
                continue
            g = [dp[r + s * val] for s in range(top + 1)]
            f = [INF] * (top + 1)
            stack = [(0, top, 0, top)]
            while stack:
                lo, hi, slo, shi = stack.pop()
                if lo > hi:
                    continue
                mid = (lo + hi) // 2
                s_lo = mid - m
                if s_lo < slo:
                    s_lo = slo
                if s_lo < 0:
                    s_lo = 0
                s_hi = shi if shi < mid else mid
                best = INF
                bs = s_lo
                for s in range(s_lo, s_hi + 1):
                    cur = g[s] + pref[mid - s]
                    if cur < best:
                        best = cur
                        bs = s
                f[mid] = best
                stack.append((mid + 1, hi, bs, shi))
                stack.append((lo, mid - 1, slo, bs))
            for t in range(top + 1):
                cur = f[t]
                if t + 1 <= m and pref[t + 1] < cur:
                    cur = pref[t + 1]
                ndp[r + t * val] = cur
        dp = ndp
    return bisect_right(dp, w_cap) - 1


# ------------------------------------------------------- meet in the middle

def pairs_fallback(items, w_cap):
    """Exact Pareto-pairs DP. Only a safety net for inputs that meet
    none of the four bounds (the rules say that cannot happen); its
    cost follows the frontier size, never 2**n."""
    pairs = [(0, 0)]
    for wt, val in items:
        if wt > w_cap:
            continue
        new = [(w + wt, v + val) for w, v in pairs if w + wt <= w_cap]
        merged = sorted(pairs + new)
        keep = []
        best = -1
        for w, v in merged:
            if v > best:
                keep.append((w, v))
                best = v
        pairs = keep
    return max(v for _, v in pairs)


def mitm(items, w_cap):
    """Exact meet in the middle for n <= 34."""
    n = len(items)
    half = n // 2
    left, right = items[:half], items[half:]

    def subsets(part):
        subs = [(0, 0)]
        for wt, val in part:
            shifted = [(w + wt, v + val) for w, v in subs if w + wt <= w_cap]
            subs = sorted(subs + shifted)
        return subs

    bsubs = subsets(right)
    bw = [w for w, _ in bsubs]
    bv = list(accumulate((v for _, v in bsubs), max))
    asubs = subsets(left)
    av = [v for _, v in asubs]
    runmax = list(accumulate(av, max))
    best = 0
    prev = -1
    for (w, v), _ in zip(asubs, runmax):
        if v > prev:
            prev = v
            j = bisect_right(bw, w_cap - w) - 1
            if j >= 0:
                tot = v + bv[j]
                if tot > best:
                    best = tot
    return best


# ---------------------------------------------------------------- per case

def solve_case(w_cap, items):
    free = 0
    usable = []
    for wt, val in items:
        if wt == 0:
            free += val
        elif wt <= w_cap and val > 0:
            usable.append((wt, val))
    n = len(usable)
    if n == 0:
        return free
    w_tot = 0
    v_tot = 0
    for wt, val in usable:
        w_tot += wt
        v_tot += val
    if w_tot <= w_cap:
        return free + v_tot
    if n == 1:
        return free + usable[0][1]
    if n == 2:
        (w1, v1), (w2, v2) = usable
        if w1 + w2 <= w_cap:
            return free + v1 + v2
        return free + (v1 if v1 >= v2 else v2)

    # Many items sharing few weights: keep only the top W//w values per
    # weight class (a feasible set holds at most W//w of them, so the
    # optimum never needs the rest).
    if n > 2000 and n > 6 * w_cap and w_cap <= 10000:
        by_w = {}
        for wt, val in usable:
            by_w.setdefault(wt, []).append(val)
        kept = []
        for wt, vals in by_w.items():
            vals.sort(reverse=True)
            lim = w_cap // wt
            kept.extend((wt, v) for v in vals[:lim])
        usable = kept
        n = len(usable)
        w_tot = 0
        v_tot = 0
        for wt, val in usable:
            w_tot += wt
            v_tot += val
        if w_tot <= w_cap:
            return free + v_tot

    f = v_tot.bit_length() + 1
    # Estimated nanoseconds for each exact method; pick the cheapest.
    best_cost = None
    best_fn = None
    if w_cap * f <= 8000000:
        c = n * (w_cap * f * 0.7 + 2500) + w_cap * f * 0.2 + 3000
        best_cost, best_fn = c, 'swar'
    c = n * (w_cap * 75 + 1500)
    if w_cap <= 500000 and (best_cost is None or c < best_cost):
        best_cost, best_fn = c, 'caplist'
    if v_tot <= 2000000:
        c = n * (v_tot * 85 + 1500)
        if best_cost is None or c < best_cost:
            best_cost, best_fn = c, 'vallist'
        by_val = {}
        for _, val in usable:
            by_val[val] = by_val.get(val, 0) + 1
        if len(by_val) <= 16 and max(by_val.values()) >= 40:
            c = v_tot * 1500 + n * 100 + 10000
            if c < best_cost:
                best_cost, best_fn = c, 'valdc'
    if n <= 34:
        c = (1 << (n // 2)) * 250 + (1 << (n - n // 2)) * 250 + 10000
        if best_cost is None or c < best_cost:
            best_cost, best_fn = c, 'mitm'

    if best_fn == 'swar':
        return free + cap_swar(w_cap, usable, v_tot)
    if best_fn == 'caplist':
        return free + cap_list(w_cap, usable)
    if best_fn == 'vallist':
        return free + val_list(v_tot, usable, w_cap)
    if best_fn == 'valdc':
        return free + val_dc(v_tot, usable, w_cap)
    if best_fn == 'mitm':
        return free + mitm(usable, w_cap)
    return free + pairs_fallback(usable, w_cap)


def main():
    _, out_dir = _dirs()
    name, cases = read_cases()
    out_id = name[:-3] if name.endswith('.in') else name
    answers = [str(solve_case(w, items)) for w, items in cases]
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, out_id + '.out')
    with open(out_path, 'w') as fh:
        fh.write('\n'.join(answers) + '\n')
    os.chmod(out_path, 0o644)


if __name__ == '__main__':
    main()
