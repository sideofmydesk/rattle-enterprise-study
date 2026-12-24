//! A clamp (twin). The Rattle source with its contract removed.

fn clamp(v: u8, lo: u8, hi: u8) -> u8 {
    if v < lo {
        lo
    } else if hi < v {
        hi
    } else {
        v
    }
}

fn main() {
    println!("clamp(5, 10, 20) = {}", clamp(5, 10, 20));
    println!("clamp(15, 10, 20) = {}", clamp(15, 10, 20));
    println!("clamp(25, 10, 20) = {}", clamp(25, 10, 20));
}
