//! An addition whose callers keep the sum in range (twin). The Rattle source with its contract removed.

fn add(a: u8, b: u8) -> u8 {
    a + b
}

fn main() {
    println!("add(100, 27) = {}", add(100, 27));
}
