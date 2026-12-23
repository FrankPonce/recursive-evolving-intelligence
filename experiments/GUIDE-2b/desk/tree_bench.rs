// Stand-in microbenchmark (laptop, one thread): score candidates with 200 depth-3 boosted trees over GUIDE-2b's binary
// features, read lazily from per-value bit words already computed by the feature kernel. Random trees and data of the same
// shape: an order of magnitude only.
use std::time::Instant;

const NX: usize = 60; const NR: usize = 41; const NDESC: usize = 130; const SLOTS: usize = 3;
const F_X: usize = 0; const F_DESC: usize = F_X + SLOTS * NX; const F_HELD: usize = F_DESC + NDESC;
const F_VIOL: usize = F_HELD + SLOTS * NR; const NFEAT: usize = F_VIOL + SLOTS * NR;

struct Rng(u64);
impl Rng { fn next(&mut self) -> u64 { self.0 ^= self.0 << 13; self.0 ^= self.0 >> 7; self.0 ^= self.0 << 17; self.0 }
           fn below(&mut self, n: u64) -> u64 { self.next() % n } }

#[derive(Clone, Copy)] struct Val { x: u64, held: u64, viol: u64 }
struct Op { desc: [u64; 3], req: [u64; SLOTS] }

#[inline(always)]
fn feat(i: usize, op: &Op, args: &[i32; SLOTS], vals: &[Val]) -> bool {
    if i < F_DESC { let s = i / NX; let a = args[s]; return a >= 0 && (vals[a as usize].x >> (i % NX)) & 1 == 1; }
    if i < F_HELD { let j = i - F_DESC; return (op.desc[j / 64] >> (j % 64)) & 1 == 1; }
    if i < F_VIOL { let j = i - F_HELD; let (s, r) = (j / NR, j % NR); let a = args[s];
                    return a >= 0 && (op.req[s] >> r) & 1 == 1 && (vals[a as usize].held >> r) & 1 == 1; }
    let j = i - F_VIOL; let (s, r) = (j / NR, j % NR); let a = args[s];
    a >= 0 && (op.req[s] >> r) & 1 == 1 && (vals[a as usize].viol >> r) & 1 == 1
}

fn main() {
    let mut g = Rng(0x9E3779B97F4A7C15);
    let nv = 50_000usize; let nop = 134usize; let ntrees = 200usize; let m = 2_000_000usize;
    let vals: Vec<Val> = (0..nv).map(|_| Val { x: g.next(), held: g.next(), viol: g.next() }).collect();
    let ops: Vec<Op> = (0..nop).map(|_| Op { desc: [g.next(), g.next(), g.next()], req: [g.next(), g.next(), g.next()] }).collect();
    // depth-3 trees as arrays: 7 internal nodes (feature ids) and 8 leaves
    let feats: Vec<[u16; 7]> = (0..ntrees).map(|_| { let mut f = [0u16; 7]; for k in 0..7 { f[k] = g.below(NFEAT as u64) as u16; } f }).collect();
    let leaves: Vec<[f32; 8]> = (0..ntrees).map(|_| { let mut l = [0f32; 8]; for k in 0..8 { l[k] = (g.below(1000) as f32 - 500.0) / 1000.0; } l }).collect();
    let cands: Vec<(u16, [i32; SLOTS])> = (0..m).map(|_| { let op = g.below(nop as u64) as u16;
        let n = 1 + g.below(3) as usize; let mut a = [-1i32; SLOTS]; for s in 0..n { a[s] = g.below(nv as u64) as i32; } (op, a) }).collect();
    // variant 2: gather the choice's features into a local bitset once, then branchless tree walks
    for trees in [200usize, 50] {
        let t0 = Instant::now(); let mut acc = 0f64;
        for (op, args) in &cands {
            let o = &ops[*op as usize]; let mut fb = [0u64; (NFEAT + 63) / 64];
            let mut set = |i: usize, w: u64, n: usize| { let w = if n == 64 { w } else { w & ((1u64 << n) - 1) };
                let (q, r) = (i / 64, i % 64); fb[q] |= w << r; if r != 0 && r + n > 64 { fb[q + 1] |= w >> (64 - r); } };
            for sl in 0..SLOTS { let a = args[sl]; if a >= 0 { let v = vals[a as usize];
                set(F_X + sl * NX, v.x, NX); set(F_HELD + sl * NR, o.req[sl] & v.held, NR); set(F_VIOL + sl * NR, o.req[sl] & v.viol, NR); } }
            set(F_DESC, o.desc[0], 64); set(F_DESC + 64, o.desc[1], 64); set(F_DESC + 128, o.desc[2], NDESC - 128);
            let mut s = 0f32;
            for t in 0..trees {
                let f = &feats[t]; let mut node = 0usize;
                for _ in 0..3 { let i = f[node] as usize; node = 2 * node + 1 + ((fb[i / 64] >> (i % 64)) & 1) as usize; }
                s += leaves[t][node - 7];
            }
            acc += s as f64;
        }
        let ns = t0.elapsed().as_nanos() as f64 / m as f64;
        println!("gathered bitset, trees {trees}: {:.1} ns per scored choice (checksum {:.3})", ns, acc);
    }
    for trees in [200usize, 50] {
        let t0 = Instant::now(); let mut acc = 0f64;
        for (op, args) in &cands {
            let o = &ops[*op as usize]; let mut s = 0f32;
            for t in 0..trees {
                let f = &feats[t]; let mut node = 0usize;
                for _ in 0..3 { node = 2 * node + 1 + feat(f[node] as usize, o, args, &vals) as usize; }
                s += leaves[t][node - 7];
            }
            acc += s as f64;
        }
        let ns = t0.elapsed().as_nanos() as f64 / m as f64;
        println!("trees {trees}: {:.1} ns per scored choice (checksum {:.3})", ns, acc);
    }
}
