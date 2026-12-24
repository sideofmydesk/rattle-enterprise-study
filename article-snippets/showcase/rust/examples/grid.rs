// Prints quote() for a pseudo-random grid of applications, one CSV line each (for a differential check).
use quote::{quote, Application, Date};
fn main() {
    let mut x: u64 = 0x2545F4914F6CDD1D;
    let mut r = |n: u64| { x ^= x << 13; x ^= x >> 7; x ^= x << 17; x % n };
    for _ in 0..200000 {
        let qy = 2000 + r(130) as u32;
        let a = Application {
            birth: Date { year: qy - r(40) as u32, month: 1 + r(12) as u32, day: 1 + r(29) as u32 },
            quote_date: Date { year: qy, month: 1 + r(12) as u32, day: 1 + r(29) as u32 },
            financed: r(2) == 1, collision: r(2) == 1, comprehensive: r(2) == 1,
            deductible_cents: [0, 50000, 99999, 100000, 100001, 250000][r(6) as usize],
            at_fault_claims: r(3) as u32, full_time_student: r(2) == 1, gpa_tenths: 25 + r(10) as u32,
            monthly: r(2) == 1,
        };
        let q = quote(a);
        println!("{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{}", a.birth.year, a.birth.month, a.birth.day,
            a.quote_date.year, a.quote_date.month, a.quote_date.day, a.financed as u8, a.collision as u8, a.comprehensive as u8,
            a.deductible_cents, a.at_fault_claims, a.full_time_student as u8, a.gpa_tenths, a.monthly as u8,
            q.ok as u8, q.annual_cents, q.installment_cents, 0);
    }
}
