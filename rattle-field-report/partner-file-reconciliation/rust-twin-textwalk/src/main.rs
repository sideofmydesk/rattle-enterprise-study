//! Rust port of the Rattle code itself (contracts removed), to separate language cost from design cost.
//! partner-file-reconciliation: classifies each row of a partner's file against our ledger and
//! checks the file's trailer (see specs/Lib.antt). Prints one line per partner row,
//! `<row> M|F|R` (matched, flagged, rejected), then a summary, and exits with the verdict.


use std::io::Read;

/// Where the first b is in xs, or the length of xs.
fn index_of(b: u8, xs: &[u8]) -> usize
{
    let mut i: usize = 0;
    for &x in xs {
        if x == b {
            return i;
        }
        i += 1;
    }
    i
}

fn has(b: u8, xs: &[u8]) -> bool
{
    index_of(b, xs) < xs.len()
}

/// The bytes before the first b.
fn upto(b: u8, xs: &[u8]) -> &[u8]
{
    &xs[..index_of(b, xs)]
}

/// The bytes after the first b, or none.
fn past(b: u8, xs: &[u8]) -> &[u8]
{
    let i = index_of(b, xs);
    if i < xs.len() {
        &xs[i + 1..]
    } else {
        &xs[xs.len()..]
    }
}

/// Does f start with k?
fn starts(k: &[u8], f: &[u8]) -> bool
{
    let mut i: usize = 0;
    for &x in k {
        if i >= f.len() || f[i] != x {
            return false;
        }
        i += 1;
    }
    true
}

fn same(a: &[u8], b: &[u8]) -> bool
{
    a.len() == b.len() && starts(a, b)
}

fn is_tok(b: u8) -> bool
{
    (b >= b'0' && b <= b'9') || (b >= b'A' && b <= b'Z') || (b >= b'a' && b <= b'z')
        || b == b'.' || b == b'_' || b == b':' || b == b'/' || b == b'-'
}

fn all_tok(t: &[u8]) -> bool
{
    for &x in t {
        if !is_tok(x) {
            return false;
        }
    }
    true
}

fn tok_ok(t: &[u8]) -> bool
{
    t.len() > 0 && all_tok(t)
}

/// One or more digits, refused if it would not fit (see `specs.num_limit`).
fn parse_num(field: &[u8]) -> Option<u64>
{
    if field.len() == 0 {
        return None;
    }
    let mut value: u64 = 0;
    for &b in field {
        if b < b'0' || b > b'9' || value > 1844674407370955160 {
            return None;
        }
        value = value * 10 + (b - b'0') as u64;
    }
    Some(value)
}

fn num_ok(v: &[u8]) -> bool
{
    match parse_num(v) {
        Some(_) => true,
        None => false,
    }
}

fn num(v: &[u8]) -> u64
{
    match parse_num(v) {
        Some(n) => n,
        None => 0,
    }
}

/// The byte at i, or 0 past the end.
fn byte(w: &[u8], i: usize) -> u8
{
    if i < w.len() {
        w[i]
    } else {
        0
    }
}

/// The second field of a line.
fn fld1(l: &[u8]) -> &[u8]
{
    upto(b' ', past(b' ', l))
}

/// The line from its third field on.
fn from2(l: &[u8]) -> &[u8]
{
    past(b' ', past(b' ', l))
}

fn kind_is(k: u8, l: &[u8]) -> bool
{
    index_of(b' ', l) == 1 && byte(l, 0) == k
}

fn row_ok(k: u8, l: &[u8]) -> bool
{
    kind_is(k, l) && tok_ok(fld1(l)) && num_ok(from2(l))
}

fn cents_of(l: &[u8]) -> u64
{
    num(from2(l))
}

/// The length of the leading lines that start with k.
fn run_len(k: u8, w: &[u8], n: usize) -> usize
{
    let mut r: &[u8] = w;
    let mut f = n;
    let mut acc: usize = 0;
    'lines: loop {
        if f == 0 {
            return acc;
        }
        if !(has(b'\n', r) && byte(r, 0) == k) {
            return acc;
        }
        acc = acc + index_of(b'\n', r) + 1;
        r = past(b'\n', r);
        f -= 1;
    }
}

fn lines_n(s: &[u8], n: usize) -> usize
{
    let mut r: &[u8] = s;
    let mut f = n;
    let mut c: usize = 0;
    'lines: loop {
        if f == 0 || !has(b'\n', r) {
            return c;
        }
        c += 1;
        r = past(b'\n', r);
        f -= 1;
    }
}

fn all_ok_n(k: u8, s: &[u8], n: usize) -> bool
{
    let mut r: &[u8] = s;
    let mut f = n;
    'lines: loop {
        if f == 0 {
            return false;
        }
        if !has(b'\n', r) {
            return true;
        }
        if !row_ok(k, upto(b'\n', r)) {
            return false;
        }
        r = past(b'\n', r);
        f -= 1;
    }
}

/// The sum of the well-formed P rows' cents, or None if it doesn't fit in 64 bits.
fn cents_n(s: &[u8], n: usize) -> Option<u64>
{
    let mut r: &[u8] = s;
    let mut f = n;
    let mut total: u64 = 0;
    'lines: loop {
        if f == 0 || !has(b'\n', r) {
            return Some(total);
        }
        let l = upto(b'\n', r);
        if row_ok(b'P', l) {
            let c = cents_of(l);
            if c > 18446744073709551615 - total {
                return None;
            }
            total += c;
        }
        r = past(b'\n', r);
        f -= 1;
    }
}

fn ref_count_n(rf: &[u8], s: &[u8], n: usize) -> usize
{
    let mut r: &[u8] = s;
    let mut f = n;
    let mut c: usize = 0;
    'lines: loop {
        if f == 0 || !has(b'\n', r) {
            return c;
        }
        let l = upto(b'\n', r);
        if same(rf, fld1(l)) && row_ok(b'P', l) {
            c += 1;
        }
        r = past(b'\n', r);
        f -= 1;
    }
}

fn in_ledger_n(rf: &[u8], cents: u64, s: &[u8], n: usize) -> bool
{
    let mut r: &[u8] = s;
    let mut f = n;
    'lines: loop {
        let e = index_of(b'\n', r);
        if f == 0 || !(e < r.len()) {
            return false;
        }
        let l = &r[..e];
        if same(rf, fld1(l)) && cents == cents_of(l) {
            return true;
        }
        r = &r[e + 1..];
        f -= 1;
    }
}

/// 0 matched, 1 flagged, 2 rejected.
fn class_of(l: &[u8], prows: &[u8], led: &[u8]) -> u8
{
    if !row_ok(b'P', l) {
        2
    } else if ref_count_n(fld1(l), prows, prows.len() + 1) >= 2 {
        1
    } else if in_ledger_n(fld1(l), cents_of(l), led, led.len() + 1) {
        0
    } else {
        1
    }
}

fn classes_n(s: &[u8], prows: &[u8], led: &[u8], n: usize) -> Vec<u8>
{
    let mut out = Vec::new();
    let mut r: &[u8] = s;
    let mut f = n;
    'lines: loop {
        if f == 0 || !has(b'\n', r) {
            return out;
        }
        out.push(class_of(upto(b'\n', r), prows, led));
        r = past(b'\n', r);
        f -= 1;
    }
}

fn trailer_ok(t: &[u8]) -> bool
{
    let l = upto(b'\n', t);
    has(b'\n', t) && past(b'\n', t).len() == 0 && kind_is(b'T', l) && num_ok(fld1(l)) && num_ok(from2(l))
}

/// The class of each partner row, in order.
fn classes(w: &[u8]) -> Vec<u8>
{
    let a = run_len(b'L', w, w.len() + 1);
    let led = &w[..a];
    let aft = &w[a..];
    let b = run_len(b'P', aft, aft.len() + 1);
    let prows = &aft[..b];
    classes_n(prows, prows, led, prows.len() + 1)
}

/// The verdict on the file: 0 reconciles to its trailer.
fn verdict(w: &[u8]) -> u8
{
    let a = run_len(b'L', w, w.len() + 1);
    let led = &w[..a];
    let aft = &w[a..];
    let b = run_len(b'P', aft, aft.len() + 1);
    let prows = &aft[..b];
    let t = &aft[b..];
    if !(all_ok_n(b'L', led, led.len() + 1) && trailer_ok(t)) {
        return 1;
    }
    let total = match cents_n(prows, prows.len() + 1) {
        None => return 4,
        Some(x) => x,
    };
    let tl = upto(b'\n', t);
    if lines_n(prows, prows.len() + 1) as u64 != num(fld1(tl)) {
        return 2;
    }
    if total != num(from2(tl)) {
        return 3;
    }
    0
}

/// How many of the classes are k.
fn count_of(cs: &[u8], k: u8) -> usize
{
    let mut c: usize = 0;
    for &x in cs {
        if x == k {
            c += 1;
        }
    }
    c
}

fn real_main() -> u8 {
    let mut input = Vec::new();
    if std::io::stdin().read_to_end(&mut input).is_err() {
        return 20;
    }
    let v = verdict(input.as_slice());
    if v != 1 {
        let cs = classes(input.as_slice());
        let mut i: usize = 0;
        while i < cs.len() {
            let c = cs[i];
            if c == 0 {
                println!("{} M", i + 1);
            } else if c == 1 {
                println!("{} F", i + 1);
            } else {
                println!("{} R", i + 1);
            }
            i += 1;
        }
        let counts = [count_of(cs.as_slice(), 0), count_of(cs.as_slice(), 1), count_of(cs.as_slice(), 2)];
        println!("matched {} flagged {} rejected {}", counts[0], counts[1], counts[2]);
    }
    println!("verdict {}", v);
    v
}

fn main() {
    std::process::exit(real_main() as i32);
}
