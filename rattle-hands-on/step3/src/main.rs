//! Hello, Rattle in the Rust dialect: a `.rs` root, no contracts, no specs or proofs.

fn max(x: u8, y: u8) -> u8 {
    if x < y { y } else { x }
}

fn main() {
    println!("Hello, Rattle!");
    println!("max(3, 7) = {}", max(3, 7));
}
