//! Plain-Rust twin of smuggling-guard: same rules, same exit codes, no proofs.
use std::io::{Read, Write};

const MAX: usize = 8192;
const LINES: usize = 100;

fn byte(w: &[u8], i: usize) -> u8 { w.get(i).copied().unwrap_or(0) }

/// Length of the line at p: bytes before the first CR or LF, at most MAX.
fn line_len(w: &[u8], p: usize) -> usize {
    let end = w.len().min(p.saturating_add(MAX));
    if p >= end { return MAX; }
    w[p..end].iter().position(|&b| b == b'\r' || b == b'\n').unwrap_or(MAX)
}

fn crlf_at(w: &[u8], p: usize) -> bool { byte(w, p) == b'\r' && byte(w, p + 1) == b'\n' }

fn value(v: &[u8]) -> &[u8] { if v.first() == Some(&b' ') { &v[1..] } else { v } }

fn line_ok(line: &[u8]) -> (bool, bool, bool) {
    let c = line.iter().position(|&b| b == b':').unwrap_or(line.len());
    let name = &line[..c];
    let is_cl = name.eq_ignore_ascii_case(b"content-length");
    let is_te = name.eq_ignore_ascii_case(b"transfer-encoding");
    let mut ok = !matches!(line.first(), Some(b' ') | Some(b'\t'))
        && c > 0 && c < line.len() && !name.iter().any(|&b| b == b' ' || b == b'\t');
    if ok {
        let v = value(&line[c + 1..]);
        if is_cl { ok = (1..=18).contains(&v.len()) && v.iter().all(u8::is_ascii_digit); }
        else if is_te { ok = v.eq_ignore_ascii_case(b"chunked"); }
    }
    (ok, is_cl, is_te)
}

fn verdict(w: &[u8]) -> u8 {
    let first = line_len(w, 0);
    if !(first > 0 && crlf_at(w, first) && first + 2 <= MAX) { return 2; }
    let (mut p, mut ok, mut cl, mut te) = (first + 2, true, 0usize, 0usize);
    let mut n = LINES;
    loop {
        if n == 0 { return 1; }
        let l = line_len(w, p);
        if !(p + l + 2 <= MAX && crlf_at(w, p + l)) { return 1; }
        if l == 0 { break; }
        let (o, c, t) = line_ok(&w[p..p + l]);
        ok &= o; cl += c as usize; te += t as usize;
        p += l + 2; n -= 1;
    }
    if !ok { 3 } else if cl >= 2 { 4 } else if cl >= 1 && te >= 1 { 5 } else if te >= 2 { 6 } else { 0 }
}

fn main() {
    let mut input = Vec::new();
    if std::io::stdin().read_to_end(&mut input).is_err() { std::process::exit(20); }
    let v = verdict(&input);
    if v != 0 { std::process::exit(v as i32); }
    if std::io::stdout().write_all(&input).is_err() { std::process::exit(20); }
}
