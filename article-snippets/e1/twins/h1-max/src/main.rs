//! Hello, Rattle (twin): prints a greeting and a maximum. The Rattle source with its contract removed.

fn max(x: u8, y: u8) -> u8 {
    if x < y { y } else { x }
}

fn main() {
    println!("Hello, Rattle!");
    println!("max(3, 7) = {}", max(3, 7));
}
