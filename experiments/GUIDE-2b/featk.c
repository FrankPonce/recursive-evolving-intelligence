/* GUIDE-2b native feature kernel (PLAN.md). For every value of a record against one target: the 14 property bits of
   guide2b.py (Feats._bits) and the 41 card relations of experiments/SMALL-GUIDE/cards.py (holds), as held / defined counts.
   Exactness is tested against the Python definitions on recorded values (tests/test_guide2b_kernel.py, and the run's own
   gate). Values the kernel cannot represent exactly (floats, nested or mixed lists, other kinds, integers beyond 2^62) are
   flagged and computed in Python by the caller.

   Encoding, per (value or target, example): kind 0 = int, 1 = bool, 2 = list of ints (flat), 3 = the caller's Python path
   (floats, bools or floats inside structures, integers beyond 2^62), 4 = a non-empty list with no numeric element (nested
   lists, records, text) and no bool or float anywhere inside, 5 = a non-list non-number (record, text, null; no bool or float
   inside), 6 = a list of ints and bools with at least one bool (stored as ints in `data`; equal to a flat list with the
   same numbers, as in Python; no card relation is defined on it). num = the int / bool value; off, len = the slice of `data` holding a flat list (len = the length for kind 4);
   hash = a hash of the canonical serialization for kinds 4 and 5 (equality between them). Kinds 4 and 5 are never equal to
   kinds 0-2 in Python, and no card relation is defined on them.
   Build: gcc -O2 -shared -fPIC -o featk.so featk.c
*/
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define NREL 41

/* relation ids, in this order (featk.py maps them to cards.RELATIONS by name) */
enum {
  LL_len_eq, LL_len_le, LL_len_ge, LL_len_minus_1, LL_len_plus_1, LL_len_half,
  LL_y_set_in_a, LL_a_set_in_y, LL_y_multi_in_a, LL_a_multi_in_y, LL_y_subseq_a, LL_a_subseq_y,
  LL_y_block_a, LL_a_block_y, LL_y_prefix_a, LL_a_prefix_y, LL_y_suffix_a, LL_a_suffix_y,
  LL_max_le, LL_min_ge, LL_pointwise_ge, LL_pointwise_le, LL_elementwise, LL_same_head, LL_same_last,
  LN_y_in_a, LN_y_le_max, LN_y_ge_min, LN_y_is_len, LN_y_le_len,
  NL_a_in_y, NL_a_is_head, NL_a_is_last, NL_len_is_a, NL_len_le_a,
  NN_num_ge, NN_num_le, NN_num_eq, NN_a_divides_y, NN_abs_le, NN_abs_ge
};

static int in_list(int64_t x, const int64_t *l, int64_t n) {
  for (int64_t i = 0; i < n; i++) if (l[i] == x) return 1;
  return 0;
}
static int set_in(const int64_t *s, int64_t ns, const int64_t *t, int64_t nt) {   /* set(s) <= set(t) */
  for (int64_t i = 0; i < ns; i++) if (!in_list(s[i], t, nt)) return 0;
  return 1;
}
static int count_of(int64_t x, const int64_t *l, int64_t n) {
  int c = 0; for (int64_t i = 0; i < n; i++) c += (l[i] == x); return c;
}
static int multi_in(const int64_t *s, int64_t ns, const int64_t *t, int64_t nt) {  /* Counter(s) - Counter(t) empty */
  for (int64_t i = 0; i < ns; i++) if (count_of(s[i], s, ns) > count_of(s[i], t, nt)) return 0;
  return 1;
}
static int subseq(const int64_t *s, int64_t ns, const int64_t *t, int64_t nt) {   /* greedy, as cards._subseq */
  int64_t j = 0;
  for (int64_t i = 0; i < ns; i++) {
    int found = 0;
    while (j < nt) { if (t[j++] == s[i]) { found = 1; break; } }
    if (!found) return 0;
  }
  return 1;
}
static int eq_slice(const int64_t *a, const int64_t *b, int64_t n) { return n == 0 || memcmp(a, b, n * sizeof(int64_t)) == 0; }
static int block(const int64_t *s, int64_t ns, const int64_t *t, int64_t nt) {    /* s contiguous in t */
  for (int64_t i = 0; i + ns <= nt; i++) if (eq_slice(t + i, s, ns)) return 1;
  return 0;
}
static int sorted_eq(const int64_t *a, int64_t na, const int64_t *b, int64_t nb) {
  if (na != nb) return 0;
  return multi_in(a, na, b, nb) && multi_in(b, nb, a, na);
}
static int64_t vmax(const int64_t *l, int64_t n) { int64_t m = l[0]; for (int64_t i = 1; i < n; i++) if (l[i] > m) m = l[i]; return m; }
static int64_t vmin(const int64_t *l, int64_t n) { int64_t m = l[0]; for (int64_t i = 1; i < n; i++) if (l[i] < m) m = l[i]; return m; }
static int functional(const int64_t *a, const int64_t *y, int64_t n) {         /* cards._function on equal lengths */
  for (int64_t i = 0; i < n; i++)
    for (int64_t j = 0; j < i; j++)
      if (a[j] == a[i] && y[j] != y[i]) return 0;
  return 1;
}
static int64_t iabs(int64_t x) { return x < 0 ? -x : x; }

/* r = relation result: 1 true, 0 false, -1 undefined */
static void relations(int ka, int64_t na, const int64_t *la, int64_t lna,
                      int ky, int64_t ny, const int64_t *ly, int64_t lny, int *r) {
  for (int i = 0; i < NREL; i++) r[i] = -1;
  if (ka == 2 && ky == 2) {                       /* list a, list y */
    const int64_t *a = la, *y = ly; int64_t A = lna, Y = lny;
    r[LL_len_eq] = Y == A; r[LL_len_le] = Y <= A; r[LL_len_ge] = Y >= A;
    r[LL_len_minus_1] = Y == (A - 1 > 0 ? A - 1 : 0); r[LL_len_plus_1] = Y == A + 1; r[LL_len_half] = Y == (A + 1) / 2;
    r[LL_y_set_in_a] = set_in(y, Y, a, A); r[LL_a_set_in_y] = set_in(a, A, y, Y);
    r[LL_y_multi_in_a] = multi_in(y, Y, a, A); r[LL_a_multi_in_y] = multi_in(a, A, y, Y);
    r[LL_y_subseq_a] = subseq(y, Y, a, A); r[LL_a_subseq_y] = subseq(a, A, y, Y);
    r[LL_y_block_a] = block(y, Y, a, A); r[LL_a_block_y] = block(a, A, y, Y);
    r[LL_y_prefix_a] = (Y <= A) && eq_slice(a, y, Y);           /* a[:len(y)] == y */
    r[LL_a_prefix_y] = (A <= Y) && eq_slice(y, a, A);           /* y[:len(a)] == a */
    r[LL_y_suffix_a] = (Y <= A) && eq_slice(a + (A - Y), y, Y);
    r[LL_a_suffix_y] = (A <= Y) && eq_slice(y + (Y - A), a, A);
    if (A && Y) { r[LL_max_le] = vmax(y, Y) <= vmax(a, A); r[LL_min_ge] = vmin(y, Y) >= vmin(a, A); }
    if (A == Y) {
      int ge = 1, le = 1; for (int64_t i = 0; i < A; i++) { ge &= y[i] >= a[i]; le &= y[i] <= a[i]; }
      r[LL_pointwise_ge] = ge; r[LL_pointwise_le] = le; r[LL_elementwise] = functional(a, y, A);
    }
    if (A && Y) { r[LL_same_head] = a[0] == y[0]; r[LL_same_last] = a[A - 1] == y[Y - 1]; }
  } else if (ka == 2 && ky == 0) {                /* list a, number y */
    const int64_t *a = la; int64_t A = lna;
    r[LN_y_in_a] = in_list(ny, a, A);
    if (A) { r[LN_y_le_max] = ny <= vmax(a, A); r[LN_y_ge_min] = ny >= vmin(a, A); }
    r[LN_y_is_len] = ny == A; r[LN_y_le_len] = ny <= A;
  } else if (ka == 0 && ky == 2) {                /* number a, list y */
    const int64_t *y = ly; int64_t Y = lny;
    r[NL_a_in_y] = in_list(na, y, Y); r[NL_a_is_head] = Y > 0 && y[0] == na; r[NL_a_is_last] = Y > 0 && y[Y - 1] == na;
    r[NL_len_is_a] = Y == na; r[NL_len_le_a] = Y <= (na > 0 ? na : 0);
  } else if (ka == 0 && ky == 0) {                /* number a, number y */
    r[NN_num_ge] = ny >= na; r[NN_num_le] = ny <= na; r[NN_num_eq] = ny == na;
    r[NN_a_divides_y] = na == 0 ? ny == 0 : (ny % na == 0);
    r[NN_abs_le] = iabs(ny) <= iabs(na); r[NN_abs_ge] = iabs(ny) >= iabs(na);
  }
}

/* code[v] = the 14 property bits; kind0[v] = kind of example 0 (0 int, 1 bool, 2 list); T, D [v*NREL] if want_rel.
   Only values with flag[v] == 0 are computed (the caller computes flagged ones in Python). */
void featk(int64_t nv, int64_t nex,
           const int8_t *vk, const int64_t *vnum, const int64_t *voff, const int64_t *vlen, const int64_t *vdata,
           const int64_t *vhash,
           const int8_t *tk, const int64_t *tnum, const int64_t *toff, const int64_t *tlen, const int64_t *tdata,
           const int64_t *thash,
           const int8_t *flag, int want_rel, int32_t *code, uint8_t *T, uint8_t *D) {
  int r[NREL];
  for (int64_t v = 0; v < nv; v++) {
    if (flag[v]) continue;
    int b[14]; for (int i = 0; i < 14; i++) b[i] = 1;
    int k0 = vk[v * nex], t0 = tk[0];
    /* Python _kind of example 0: number, bool, list (kinds 2 and 4), other (kind 5) */
    int kv = k0 == 0 ? 0 : k0 == 1 ? 1 : (k0 == 2 || k0 == 4 || k0 == 6) ? 2 : 3;
    int kt = t0 == 0 ? 0 : t0 == 1 ? 1 : (t0 == 2 || t0 == 4 || t0 == 6) ? 2 : 3;
    if (want_rel) { memset(T + v * NREL, 0, NREL); memset(D + v * NREL, 0, NREL); }
    for (int64_t e = 0; e < nex; e++) {
      int ka = vk[v * nex + e], ky = tk[e];
      int64_t na = vnum[v * nex + e], ny = tnum[e];
      const int64_t *la = vdata + voff[v * nex + e], *ly = tdata + toff[e];
      int64_t A = vlen[v * nex + e], Y = tlen[e];
      int al = ka == 2 || ka == 4 || ka == 6, yl = ky == 2 || ky == 4 || ky == 6, an = ka == 0, yn = ky == 0;
      int ai = ka == 2 || ka == 6, yi = ky == 2 || ky == 6;      /* lists stored in data */
      /* bit 0: a == y (Python equality; bool equals the int with the same value) */
      int eq;
      if (ai && yi) eq = A == Y && eq_slice(la, ly, A);
      else if ((ka == 0 || ka == 1) && (ky == 0 || ky == 1)) eq = na == ny;
      else if ((ka == 4 && ky == 4) || (ka == 5 && ky == 5)) eq = vhash[v * nex + e] == thash[e];
      else eq = 0;
      b[0] &= eq;
      b[1] &= kv == kt;
      b[2] &= al && yl && A == Y; b[3] &= al && yl && A < Y; b[4] &= al && yl && A > Y;
      int flat = ka == 2 && ky == 2;
      b[5] &= flat && sorted_eq(la, A, ly, Y);
      b[6] &= flat && set_in(la, A, ly, Y);
      b[7] &= flat && set_in(ly, Y, la, A);
      b[8] &= flat && (A <= Y) && eq_slice(ly, la, A);
      b[9] &= flat && (A <= Y) && (A == 0 || eq_slice(ly + (Y - A), la, A));
      b[10] &= an && yl && na == Y;
      b[11] &= an && yi && in_list(na, ly, Y);   /* kind 4 lists hold no number; True == 1 */
      b[12] &= an && yn && na < ny;
      b[13] &= an && yn && na > ny;
      if (want_rel) {
        relations(ka, na, la, A, ky, ny, ly, Y, r);
        for (int i = 0; i < NREL; i++) if (r[i] >= 0) { D[v * NREL + i]++; if (r[i]) T[v * NREL + i]++; }
      }
    }
    int c = 0; for (int i = 0; i < 14; i++) if (b[i]) c |= 1 << i;
    code[v] = c;
  }
}
