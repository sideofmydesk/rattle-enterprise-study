//! One auto quote with ten rules that depend on each other.
//! (Synthetic example: invented rules and rates, no real insurer.)
//!
//!  1 Age is whole years on the quote date; a Feb 29 birthday falls on Mar 1 in a year that is not a leap year.
//!  2 A driver under 16 gets no quote.
//!  3 A driver under 25 is youthful: the premium is multiplied by 150/100.
//!  4 Good-student discount: a youthful driver who is a full-time student with a GPA of 3.0 or more
//!    (30 in tenths) and no at-fault claims gets 90/100, applied after the youthful factor.
//!  5 Surcharge: exactly one at-fault claim multiplies the premium by 125/100, applied after the discount.
//!  6 A financed vehicle needs both collision and comprehensive coverage, or there is no quote.
//!  7 The deductible is at most $1,000 (100000 cents), or there is no quote.
//!  8 Two or more at-fault claims: no quote.
//!  9 The premium is in whole cents: base liability 61337, collision +40013, comprehensive +14999;
//!    each factor rounds down.
//! 10 Monthly plan: each installment is the annual premium divided by 12, rounded up, plus a 300-cent fee.
//!    Paid in full, the one installment is the annual premium.

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Date {
    pub year: u32,
    pub month: u32,
    pub day: u32,
}

/// What the applicant filled in.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Application {
    pub birth: Date,
    pub quote_date: Date,
    pub financed: bool,
    pub collision: bool,
    pub comprehensive: bool,
    pub deductible_cents: u64,
    pub at_fault_claims: u32,
    pub full_time_student: bool,
    pub gpa_tenths: u32,
    pub monthly: bool,
}

/// The answer. With `ok` false there is no quote and both amounts are 0.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Quote {
    pub ok: bool,
    pub annual_cents: u64,
    pub installment_cents: u64,
}

fn is_leap(y: u32) -> bool {
    (y % 4 == 0 && y % 100 != 0) || y % 400 == 0
}

/// Rule 1: the driver's age on the quote date, in whole years. Needs birth.year <= quote.year.
fn age_on(birth: Date, quote: Date) -> u32 {
    let feb29_moves = birth.month == 2 && birth.day == 29 && !is_leap(quote.year);
    let (bm, bd) = if feb29_moves { (3, 1) } else { (birth.month, birth.day) };
    let had_birthday = quote.month > bm || (quote.month == bm && quote.day >= bd);
    let years = quote.year - birth.year;
    if had_birthday || years == 0 {
        years
    } else {
        years - 1
    }
}

/// The quote: given if and only if every rule holds, and then for exactly the premium the rules say.
pub fn quote(app: Application) -> Quote {
    let declined = Quote { ok: false, annual_cents: 0, installment_cents: 0 };

    // Rule 1: age on the quote date.
    let age = age_on(app.birth, app.quote_date);
    // Rule 2: under 16, no quote.
    if age <= 16 {
        return declined;
    }
    // Rule 6: a financed vehicle needs collision and comprehensive.
    if app.financed && !(app.collision && app.comprehensive) {
        return declined;
    }
    // Rule 7: deductible at most $1,000.
    if app.deductible_cents > 100000 {
        return declined;
    }
    // Rule 8: two or more at-fault claims, no quote.
    if app.at_fault_claims >= 2 {
        return declined;
    }

    // Rule 9: the premium in cents.
    let mut premium: u64 = 61337;
    if app.collision {
        premium += 40013;
    }
    if app.comprehensive {
        premium += 14999;
    }
    // Rule 3: youthful under 25.
    let youthful = age < 25;
    if youthful {
        premium = premium * 150 / 100;
    }
    // Rule 4: good-student discount, after the youthful factor.
    if youthful && app.full_time_student && app.gpa_tenths >= 30 && app.at_fault_claims == 0 {
        premium = premium * 90 / 100;
    }
    // Rule 5: one at-fault claim, surcharge after the discount.
    if app.at_fault_claims == 1 {
        premium = premium * 125 / 100;
    }

    // Rule 10: monthly plan.
    let installment = if app.monthly { (premium + 11) / 12 + 300 } else { premium };
    Quote { ok: true, annual_cents: premium, installment_cents: installment }
}
