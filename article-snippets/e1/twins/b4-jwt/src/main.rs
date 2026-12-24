//! Plain-Rust twin of jwt-claims-check: same format and verdicts, same linear list search, no proofs.
use std::io::{Read, Write};

fn is_tok(b: u8) -> bool { b.is_ascii_alphanumeric() || b".:_/-".contains(&b) }
fn tok_ok(t: &[u8]) -> bool { !t.is_empty() && t.iter().all(|&b| is_tok(b)) }
fn list_ok(l: &[u8]) -> bool { l.split(|&b| b == b',').all(tok_ok) }
fn in_list(t: &[u8], l: &[u8]) -> bool { l.split(|&b| b == b',').any(|x| x == t) }

fn num(v: &[u8]) -> Option<u64> {
    if v.is_empty() { return None; }
    let mut n: u64 = 0;
    for &b in v {
        if !b.is_ascii_digit() || n > 1844674407370955160 { return None; }
        n = n * 10 + (b - b'0') as u64;
    }
    Some(n)
}

/// Splits a line into exactly `keys.len()` space-separated `key=value` fields, giving the values.
fn fields<'a>(line: &'a [u8], keys: &[&[u8]]) -> Option<Vec<&'a [u8]>> {
    let parts: Vec<&[u8]> = line.split(|&b| b == b' ').collect();
    if parts.len() != keys.len() { return None; }
    parts.iter().zip(keys).map(|(f, k)| f.strip_prefix(*k)).collect()
}

fn check(w: &[u8]) -> u8 {
    let mut lines = w.split(|&b| b == b'\n');
    let (Some(p), Some(c), Some(rest), None) = (lines.next(), lines.next(), lines.next(), lines.next()) else { return 1 };
    if !rest.is_empty() { return 1; }
    let Some(pv) = fields(p, &[b"now=", b"iss=", b"aud=", b"scope="]) else { return 1 };
    let Some(cv) = fields(c, &[b"exp=", b"nbf=", b"iss=", b"aud=", b"scope="]) else { return 1 };
    let (Some(now), Some(exp), Some(nbf)) = (num(pv[0]), num(cv[0]), num(cv[1])) else { return 1 };
    if !(tok_ok(pv[1]) && list_ok(pv[2]) && list_ok(pv[3]) && tok_ok(cv[2]) && tok_ok(cv[3]) && list_ok(cv[4])) { return 1; }
    if !(now < exp) { 2 }
    else if !(nbf <= now) { 3 }
    else if !in_list(cv[3], pv[2]) { 4 }
    else if cv[2] != pv[1] { 5 }
    else if !pv[3].split(|&b| b == b',').all(|s| in_list(s, cv[4])) { 6 }
    else { 0 }
}

fn main() {
    let mut input = Vec::new();
    if std::io::stdin().read_to_end(&mut input).is_err() { std::process::exit(20); }
    let v = check(&input);
    let msg = if v == 0 { "allow\n".to_string() } else { format!("deny {v}\n") };
    if std::io::stdout().write_all(msg.as_bytes()).is_err() { std::process::exit(20); }
    std::process::exit(v as i32);
}
