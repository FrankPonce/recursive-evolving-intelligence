//! Bakes a hash of the crate's sources into the extension (rei_native.source_hash()), so a run can record which sources
//! its native build came from and whether they are the ones in its tree (rei/runinfo.py computes the same hash).
//! SHA-256 over, for every file in sorted path order: the path, a zero byte, the content without carriage returns, a zero byte.
use std::{env, fs, path::{Path, PathBuf}};

fn sha256(data: &[u8]) -> String {
    let primes: Vec<u64> = (2u64..).filter(|n| (2..*n).take_while(|d| d * d <= *n).all(|d| n % d != 0)).take(64).collect();
    // the first 32 bits of the fractional parts of the square / cube roots, by integer search (exact)
    let frac = |p: u64, cube: bool| -> u32 {
        let (mut lo, mut hi) = (0u128, 1u128 << 40);                 // root * 2^32 fits: the largest prime is 311
        while lo + 1 < hi {
            let m = (lo + hi) / 2;
            let ok = if cube { m * m * m <= (p as u128) << 96 } else { m * m <= (p as u128) << 64 };
            if ok { lo = m } else { hi = m }
        }
        lo as u32
    };
    let k: Vec<u32> = primes.iter().map(|p| frac(*p, true)).collect();
    let mut h: Vec<u32> = primes[..8].iter().map(|p| frac(*p, false)).collect();
    let mut m = data.to_vec(); m.push(0x80);
    while m.len() % 64 != 56 { m.push(0); }
    m.extend_from_slice(&((data.len() as u64) * 8).to_be_bytes());
    for c in m.chunks(64) {
        let mut w: Vec<u32> = c.chunks(4).map(|b| u32::from_be_bytes([b[0], b[1], b[2], b[3]])).collect();
        for i in 16..64 {
            let s0 = w[i - 15].rotate_right(7) ^ w[i - 15].rotate_right(18) ^ (w[i - 15] >> 3);
            let s1 = w[i - 2].rotate_right(17) ^ w[i - 2].rotate_right(19) ^ (w[i - 2] >> 10);
            w.push(w[i - 16].wrapping_add(s0).wrapping_add(w[i - 7]).wrapping_add(s1));
        }
        let mut v = h.clone();
        for i in 0..64 {
            let s1 = v[4].rotate_right(6) ^ v[4].rotate_right(11) ^ v[4].rotate_right(25);
            let t1 = v[7].wrapping_add(s1).wrapping_add((v[4] & v[5]) ^ (!v[4] & v[6])).wrapping_add(k[i]).wrapping_add(w[i]);
            let s0 = v[0].rotate_right(2) ^ v[0].rotate_right(13) ^ v[0].rotate_right(22);
            let t2 = s0.wrapping_add((v[0] & v[1]) ^ (v[0] & v[2]) ^ (v[1] & v[2]));
            v.rotate_right(1); v[4] = v[4].wrapping_add(t1); v[0] = t1.wrapping_add(t2);
        }
        for i in 0..8 { h[i] = h[i].wrapping_add(v[i]); }
    }
    h.iter().map(|x| format!("{x:08x}")).collect()
}

fn walk(d: &Path, out: &mut Vec<PathBuf>) {
    for e in fs::read_dir(d).unwrap() {
        let p = e.unwrap().path();
        if p.is_dir() { walk(&p, out) } else { out.push(p) }
    }
}

fn main() {
    let root = PathBuf::from(env::var("CARGO_MANIFEST_DIR").unwrap());
    let mut files = vec![];
    walk(&root.join("src"), &mut files);
    for f in ["Cargo.toml", "Cargo.lock", "build.rs"] { files.push(root.join(f)); }
    let mut named: Vec<(String, PathBuf)> = files.into_iter()
        .map(|p| (p.strip_prefix(&root).unwrap().to_string_lossy().replace('\\', "/"), p)).collect();
    named.sort();
    let mut data = vec![];
    for (name, p) in &named {
        println!("cargo:rerun-if-changed={name}");
        data.extend_from_slice(name.as_bytes()); data.push(0);
        data.extend(fs::read(p).unwrap().into_iter().filter(|b| *b != b'\r')); data.push(0);
    }
    println!("cargo:rerun-if-changed=src");
    println!("cargo:rustc-env=REI_SOURCE_HASH={}", sha256(&data));
}
