//! Plain-Rust twin of egress-scrubber: same per-position algorithm, no proofs.
use std::io::{Read, Write};

#[inline] fn byte(w: &[u8], i: usize) -> u8 { if i < w.len() { w[i] } else { 0 } }
#[inline] fn is_digit(b: u8) -> bool { b.is_ascii_digit() }
#[inline] fn is_key(b: u8) -> bool { is_digit(b) || (b'A'..=b'Z').contains(&b) }

fn left_run(w: &[u8], i: usize, cap: usize) -> usize {
    let mut n = 0;
    while n < cap && n < i && is_digit(byte(w, i - n - 1)) { n += 1; }
    n
}
fn right_run(w: &[u8], i: usize, cap: usize) -> usize {
    let mut n = 0;
    while n < cap && is_digit(byte(w, i + n)) { n += 1; }
    n
}
fn luhn_double(d: usize) -> usize { if d >= 5 { d * 2 - 9 } else { d * 2 } }
fn luhn_ok(w: &[u8], s: usize, n: usize) -> bool {
    let mut sum = 0;
    for j in 0..n {
        let b = byte(w, s + j) as usize;
        let d = b.saturating_sub(48);
        sum += if (n - j) % 2 == 0 { luhn_double(d) } else { d };
    }
    sum % 10 == 0
}
fn card_mask(w: &[u8], i: usize) -> bool {
    if !is_digit(byte(w, i)) { return false; }
    let l = left_run(w, i, 20);
    let r = right_run(w, i, 20);
    let n = l + r;
    n >= 13 && n <= 19 && luhn_ok(w, i - l, n) && l >= 6 && l + 4 < n
}
fn ssn_at(w: &[u8], s: usize) -> bool {
    (s == 0 || !is_digit(byte(w, s - 1)))
        && is_digit(byte(w, s)) && is_digit(byte(w, s + 1)) && is_digit(byte(w, s + 2)) && byte(w, s + 3) == b'-'
        && is_digit(byte(w, s + 4)) && is_digit(byte(w, s + 5)) && byte(w, s + 6) == b'-'
        && is_digit(byte(w, s + 7)) && is_digit(byte(w, s + 8)) && is_digit(byte(w, s + 9)) && is_digit(byte(w, s + 10))
        && !is_digit(byte(w, s + 11))
}
fn ssn_mask(w: &[u8], i: usize) -> bool {
    if !is_digit(byte(w, i)) { return false; }
    let mut found = ssn_at(w, i);
    for k in 1..=10 { if k <= i && ssn_at(w, i - k) { found = true; } }
    found
}
fn keys_from(w: &[u8], p: usize, c: usize) -> bool { (0..c).all(|j| is_key(byte(w, p + j))) }
fn akia_at(w: &[u8], s: usize) -> bool {
    byte(w, s) == b'A' && byte(w, s + 1) == b'K' && byte(w, s + 2) == b'I' && byte(w, s + 3) == b'A' && keys_from(w, s + 4, 16)
}
fn akia_mask(w: &[u8], i: usize) -> bool {
    if !is_key(byte(w, i)) { return false; }
    let mut found = false;
    for k in 1..=19 { if k >= 4 && k <= i && akia_at(w, i - k) { found = true; } }
    found
}
fn masked(w: &[u8], i: usize) -> bool { card_mask(w, i) || ssn_mask(w, i) || akia_mask(w, i) }

fn main() {
    let mut input = Vec::new();
    if std::io::stdin().read_to_end(&mut input).is_err() { std::process::exit(2); }
    let mut out = Vec::new();
    for (i, &b) in input.iter().enumerate() { out.push(if masked(&input, i) { b'*' } else { b }); }
    if std::io::stdout().write_all(&out).is_err() { std::process::exit(2); }
}
