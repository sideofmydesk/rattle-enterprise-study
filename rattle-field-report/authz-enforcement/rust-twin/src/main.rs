//! Plain-Rust twin of authz-enforcement: same format, same algorithm, no proofs.
use std::io::{Read, Write};

fn parse_id(field: &[u8]) -> Option<u64> {
    if field.is_empty() {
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

fn field_end(line: &[u8], start: usize, stop: u8) -> usize {
    let mut i = start;
    while i < line.len() && line[i] != stop {
        i += 1;
    }
    i
}

enum Line { Caller(u64), Rule(u64, u64, bool), Record(u64, u64), Blank, Bad }

fn parse_line(line: &[u8]) -> Line {
    if line.is_empty() { return Line::Blank; }
    if line.len() < 3 || line[1] != b' ' { return Line::Bad; }
    let kind = line[0];
    let tenant_end = field_end(line, 2, b' ');
    let Some(tenant) = parse_id(&line[2..tenant_end]) else { return Line::Bad };
    if kind == b'C' {
        return if tenant_end == line.len() { Line::Caller(tenant) } else { Line::Bad };
    }
    if tenant_end >= line.len() { return Line::Bad; }
    let rs = tenant_end + 1;
    let re = field_end(line, rs, b' ');
    let Some(resource) = parse_id(&line[rs..re]) else { return Line::Bad };
    if kind == b'A' && re == line.len() { Line::Rule(tenant, resource, false) }
    else if kind == b'D' && re == line.len() { Line::Rule(tenant, resource, true) }
    else if kind == b'R' && re < line.len() { Line::Record(tenant, resource) }
    else { Line::Bad }
}

fn denies(c: u64, r: u64, rules: &[(u64, u64, bool)]) -> bool {
    rules.iter().any(|x| x.0 == c && x.1 == r && x.2)
}
fn allows(c: u64, r: u64, rules: &[(u64, u64, bool)]) -> bool {
    rules.iter().any(|x| x.0 == c && x.1 == r && !x.2)
}
fn allowed(c: u64, r: u64, rules: &[(u64, u64, bool)]) -> bool {
    !denies(c, r, rules) && allows(c, r, rules)
}

fn main() {
    let mut input = Vec::new();
    if std::io::stdin().read_to_end(&mut input).is_err() { std::process::exit(2); }
    let bytes = &input[..];
    let mut caller = None;
    let mut rules = Vec::new();
    let mut records = Vec::new();
    let mut spans = Vec::new();
    let mut pos = 0;
    while pos < bytes.len() {
        let end = field_end(bytes, pos, b'\n');
        match parse_line(&bytes[pos..end]) {
            Line::Caller(c) => { if caller.is_some() { std::process::exit(1); } caller = Some(c); }
            Line::Rule(t, r, d) => rules.push((t, r, d)),
            Line::Record(t, r) => { records.push((t, r)); spans.push((pos, end)); }
            Line::Blank => {}
            Line::Bad => std::process::exit(1),
        }
        if end >= bytes.len() { break; }
        pos = end + 1;
    }
    let Some(caller) = caller else { std::process::exit(1) };
    let mut out = Vec::new();
    for (i, rec) in records.iter().enumerate() {
        if rec.0 == caller && allowed(caller, rec.1, &rules) {
            let (s, e) = spans[i];
            out.extend_from_slice(&bytes[s..e]);
            out.push(b'\n');
        }
    }
    if std::io::stdout().write_all(&out).is_err() { std::process::exit(2); }
}
