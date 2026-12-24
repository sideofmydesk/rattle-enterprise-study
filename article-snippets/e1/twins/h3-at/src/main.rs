//! An accessor (twin). The Rattle source with its contract removed; Rust checks the index at run time.

fn at(items: &[u32], index: usize) -> u32 {
    items[index]
}

fn last_or_zero(items: &[u32]) -> u32 {
    let n = items.len();
    if n > 0 { at(items, n - 1) } else { 0 }
}

fn main() {
    let items = [10, 20, 30];
    println!("at(items, 1) = {}", at(&items, 1));
    println!("last_or_zero(items) = {}", last_or_zero(&items));
}
