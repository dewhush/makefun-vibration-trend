# Vibration Trend Classification and Onset Estimation
# Reads {"timestamps": [...], "values": [...]} JSON lines from .in files and
# writes {"label": ..., "onset_time": ...} to matching .out files.
# Approach: drop inactive floor readings, median-smooth glitches, scan for the
# best upward level split on log values, then classify the post-change shape.
import json
import math
import os
import statistics


def percentile(sorted_vals, q):
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * q
    lo = int(math.floor(k))
    hi = int(math.ceil(k))
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def median_filter(vals, k=5):
    n = len(vals)
    half = k // 2
    out = []
    for i in range(n):
        lo = max(0, i - half)
        hi = min(n, i + half + 1)
        out.append(statistics.median(vals[lo:hi]))
    return out


def classify(t, v):
    n = len(t)
    if n == 0:
        return "insufficient_data", None
    # Active readings: exclude low inactive floor readings. The floor forms a
    # cluster far below the operating baseline, split at the largest ratio gap
    # in sorted values; without a clear gap, fall back to a quartile fraction.
    sv = sorted(v)
    thr = percentile(sv, 0.75) / 5.0
    med_all = percentile(sv, 0.5)
    # A gap only marks the inactive floor when the low cluster sits near zero
    # relative to the series level; a genuine pre-change baseline must not be
    # mistaken for the floor on a large step with no inactive readings.
    floor_cap = min(0.5 * med_all, max(0.2, med_all / 20.0))
    best_gap, gap_thr = 2.5, None
    for i in range(len(sv) - 1):
        if sv[i] > 0 and sv[i] <= floor_cap and sv[i + 1] / sv[i] > best_gap \
                and 0.02 <= (i + 1) / len(sv) <= 0.6:
            best_gap, gap_thr = sv[i + 1] / sv[i], (sv[i] + sv[i + 1]) / 2.0
    if gap_thr is not None:
        thr = gap_thr
    act = [(tt, vv) for tt, vv in zip(t, v) if vv > thr]
    if len(act) < 15:  # Rule A
        return "insufficient_data", None
    at = [x[0] for x in act]
    av = [x[1] for x in act]
    if at[-1] - at[0] < 14:  # Rule B
        return "insufficient_data", None
    sm = median_filter(av, 5)
    m = len(sm)
    logs = [math.log(max(x, 1e-12)) for x in sm]
    # Prefix sums for an O(n) upward split scan on log values.
    pref = [0.0]
    for x in logs:
        pref.append(pref[-1] + x)
    total = pref[-1]
    best_i, best_diff = None, 0.0
    for i in range(6, m - 6):
        if at[i - 1] - at[0] < 10:  # >=6 readings before onset spanning >=10d
            continue
        if at[-1] - at[i] < 14:  # >=7 readings at/after onset spanning >=14d
            continue
        diff = (total - pref[i]) / (m - i) - pref[i] / i
        if diff > best_diff:
            best_diff, best_i = diff, i
    confirmed = False
    if best_i is not None and best_diff > math.log(1.15):
        pre_med = statistics.median(sm[:best_i])
        post_med = statistics.median(sm[best_i:])
        if pre_med > 0 and post_med / pre_med >= 1.15:
            confirmed = True
    if not confirmed:
        # Rule C: clear upward departure only at the very end, 2-5 elevated
        # active readings (glitches smoothed out), short tail span.
        if m >= 10:
            base = statistics.median(sm[:-5])
            for k in (5, 4, 3, 2):
                tail = sm[-k:]
                before = sm[-k - 5:-k]
                if base > 0 and all(x > base * 1.4 for x in tail) and \
                        statistics.median(before) <= base * 1.2:
                    mid = (at[-k - 1] + at[-k]) / 2.0
                    if at[-1] - mid < 7:
                        return "insufficient_data", None
        return "no_change", None
    pre = sm[:best_i]
    post = sm[best_i:]
    pre_med = statistics.median(pre)
    # Post shape in time thirds.
    pt = at[best_i:]
    span = pt[-1] - pt[0] or 1.0
    thirds = []
    for s in range(3):
        a = pt[0] + span * s / 3.0
        b = pt[0] + span * (s + 1) / 3.0
        seg = [x for tt, x in zip(pt, post) if a <= tt < b or (s == 2 and tt == pt[-1])]
        thirds.append(statistics.median(seg) if seg else post[-1])
    p1, p2, p3 = thirds
    peak = max(thirds)
    if peak > pre_med * 1.3 and p3 < peak * 0.8:
        label = "spike_recovery"
        level = peak
    elif p3 >= peak * 0.98 and p3 > p1 * 1.3 and p3 > pre_med * 1.3:
        label = "sustained_rise"
        level = p1
    else:
        label = "step_stable"
        level = statistics.median(post)
    # Onset: baseline from the earliest readings (clean of any change, since a
    # confirmed onset needs >=6 readings spanning >=10d before it), then the
    # first sustained crossing of a threshold above that baseline.
    k = max(6, sum(1 for tt in at if tt < at[0] + 10))
    k = min(k, best_i)
    base = statistics.median(sm[:k])
    mad = statistics.median([abs(x - base) for x in sm[:k]]) or base * 0.05
    if label == "sustained_rise":
        cross = base + max(0.25 * base, 4 * mad)
    elif label == "spike_recovery":
        cross = base + 0.4 * (level - base)
    else:
        cross = base + 0.5 * (level - base)
    onset = (at[best_i - 1] + at[best_i]) / 2.0
    for i in range(6, m):
        if at[i - 1] - at[0] < 10:  # onset needs >=6 readings spanning >=10d before it
            continue
        if sm[i] <= cross:
            continue
        # Sustained: the above-threshold run (one glitch dip allowed) must span
        # at least 3 days (restart transients decay sooner), or reach the end.
        j, dips = i, 0
        while j + 1 < m and (sm[j + 1] > cross or dips == 0):
            if sm[j + 1] <= cross:
                dips += 1
            j += 1
        while j > i and sm[j] <= cross:
            j -= 1
        if at[j] - at[i] >= 3 or j == m - 1:
            onset = (at[i - 1] + at[i]) / 2.0
            break
    onset = min(max(onset, t[0]), t[-1])
    return label, onset


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name), encoding="utf-8") as f:
            data = json.loads(f.read().strip())
        label, onset = classify(data["timestamps"], data["values"])
        out_name = name[:-3] + ".out"
        with open(os.path.join(out_dir, out_name), "w", encoding="utf-8") as f:
            f.write(json.dumps({"label": label, "onset_time": onset}) + "\n")


if __name__ == "__main__":
    main()
