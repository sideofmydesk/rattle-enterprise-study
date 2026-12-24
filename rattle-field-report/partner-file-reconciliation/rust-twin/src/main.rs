//! Plain-Rust twin of partner-file-reconciliation: same format, classes and verdicts,
//! same linear searches (no hash map), no proofs.
use std::io::{Read, Write};

fn tok_ok(t: &[u8]) -> bool { !t.is_empty() && t.iter().all(|&b| b.is_ascii_alphanumeric() || b".:_/-".contains(&b)) }
fn num(v: &[u8]) -> Option<u64> {
    if v.is_empty() { return None; }
    let mut n: u64 = 0;
    for &b in v {
        if !b.is_ascii_digit() || n > 1844674407370955160 { return None; }
        n = n * 10 + (b - b'0') as u64;
    }
    Some(n)
}
/// `K <tok> <num>`: the ref and the number.
fn row(k: u8, l: &[u8]) -> Option<(&[u8], u64)> {
    let mut f = l.splitn(3, |&b| b == b' ');
    let (kind, r, c) = (f.next()?, f.next()?, f.next()?);
    if kind != [k] || !tok_ok(r) { return None; }
    Some((r, num(c)?))
}
fn verdict_and_classes(w: &[u8]) -> (u8, Vec<u8>) {
    // lines ended by LF; a trailing piece without LF is not a line of any section
    let mut lines: Vec<&[u8]> = w.split(|&b| b == b'\n').collect();
    let complete = lines.last() == Some(&&b""[..]);
    let tail_piece = lines.pop().unwrap_or(b"");
    let mut i = 0;
    while i < lines.len() && lines[i].first() == Some(&b'L') { i += 1; }
    let mut j = i;
    while j < lines.len() && lines[j].first() == Some(&b'P') { j += 1; }
    let (led, prows, rest) = (&lines[..i], &lines[i..j], &lines[j..]);
    let ledger: Vec<Option<(&[u8], u64)>> = led.iter().map(|l| row(b'L', l)).collect();
    let good: Vec<Option<(&[u8], u64)>> = prows.iter().map(|l| row(b'P', l)).collect();
    let classes: Vec<u8> = good.iter().map(|g| match g {
        None => 2,
        Some((r, c)) => {
            let dup = good.iter().filter(|h| matches!(h, Some((r2, _)) if r2 == r)).count() >= 2;
            if !dup && ledger.iter().any(|e| matches!(e, Some((r2, c2)) if r2 == r && c2 == c)) { 0 } else { 1 }
        }
    }).collect();
    let trailer = if complete && rest.len() == 1 && rest[0].first() == Some(&b'T') {
        let f: Vec<&[u8]> = rest[0].split(|&b| b == b' ').collect();
        if f.len() == 3 && f[0] == b"T" { num(f[1]).zip(num(f[2])) } else { None }
    } else { let _ = tail_piece; None };
    let Some((count, cents)) = trailer else { return (1, classes) };
    if ledger.iter().any(|e| e.is_none()) { return (1, classes); }
    let mut total: u64 = 0;
    for g in good.iter().flatten() {
        match total.checked_add(g.1) { Some(t) => total = t, None => return (4, classes) }
    }
    if prows.len() as u64 != count { return (2, classes); }
    if total != cents { return (3, classes); }
    (0, classes)
}
fn main() {
    let mut input = Vec::new();
    if std::io::stdin().read_to_end(&mut input).is_err() { std::process::exit(20); }
    let (v, cs) = verdict_and_classes(&input);
    let mut out = std::io::BufWriter::new(std::io::stdout().lock());
    if v != 1 {
        for (i, c) in cs.iter().enumerate() { let _ = writeln!(out, "{} {}", i + 1, ["M", "F", "R"][*c as usize]); }
        let n = |k: u8| cs.iter().filter(|&&c| c == k).count();
        let _ = writeln!(out, "matched {} flagged {} rejected {}", n(0), n(1), n(2));
    }
    let _ = writeln!(out, "verdict {v}");
    drop(out);
    std::process::exit(v as i32);
}
