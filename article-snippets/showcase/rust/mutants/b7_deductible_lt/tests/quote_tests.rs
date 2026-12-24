//! Integration tests for `quote::quote`.
//!
//! Every expected premium below is worked out by hand from the rules in the
//! crate doc comment; the arithmetic is shown next to each value.
//!
//! Premium building blocks (rule 9):
//!   liability only                 = 61337
//!   liability + collision          = 61337 + 40013          = 101350
//!   liability + comprehensive      = 61337 + 14999          =  76336
//!   liability + both               = 61337 + 40013 + 14999  = 116349

use quote::{quote, Application, Date, Quote};

const QUOTE_DATE: Date = Date { year: 2026, month: 6, day: 15 };

fn d(year: u32, month: u32, day: u32) -> Date {
    Date { year, month, day }
}

/// A plain adult (46 on the quote date), liability only, paid in full,
/// not financed, no claims, not a student, deductible well under the cap.
fn adult() -> Application {
    Application {
        birth: d(1980, 1, 1),
        quote_date: QUOTE_DATE,
        financed: false,
        collision: false,
        comprehensive: false,
        deductible_cents: 50_000,
        at_fault_claims: 0,
        full_time_student: false,
        gpa_tenths: 0,
        monthly: false,
    }
}

/// A 20-year-old on the quote date, otherwise like `adult()`.
fn youth() -> Application {
    Application { birth: d(2006, 1, 1), ..adult() }
}

fn full_cover(app: Application) -> Application {
    Application { collision: true, comprehensive: true, ..app }
}

fn good_student(app: Application) -> Application {
    Application { full_time_student: true, gpa_tenths: 30, ..app }
}

fn paid_in_full(annual: u64) -> Quote {
    Quote { ok: true, annual_cents: annual, installment_cents: annual }
}

const DECLINED: Quote = Quote { ok: false, annual_cents: 0, installment_cents: 0 };

fn assert_declined(app: Application) {
    assert_eq!(quote(app), DECLINED, "expected no quote for {app:?}");
}

fn assert_quoted(app: Application) {
    assert!(quote(app).ok, "expected a quote for {app:?}");
}

// ---------------------------------------------------------------------------
// Rule 9: base premium and coverages (adult, no factors)
// ---------------------------------------------------------------------------

#[test]
fn adult_liability_only() {
    assert_eq!(quote(adult()), paid_in_full(61337));
}

#[test]
fn adult_liability_plus_collision() {
    let app = Application { collision: true, ..adult() };
    assert_eq!(quote(app), paid_in_full(101350));
}

#[test]
fn adult_liability_plus_comprehensive() {
    let app = Application { comprehensive: true, ..adult() };
    assert_eq!(quote(app), paid_in_full(76336));
}

#[test]
fn adult_full_coverage() {
    assert_eq!(quote(full_cover(adult())), paid_in_full(116349));
}

// ---------------------------------------------------------------------------
// Rule 3: youthful factor, rounding down (rule 9)
// ---------------------------------------------------------------------------

#[test]
fn youthful_liability_only_rounds_down() {
    // 61337 * 150 / 100 = 92005.5 -> 92005
    assert_eq!(quote(youth()), paid_in_full(92005));
}

#[test]
fn youthful_full_coverage_rounds_down() {
    // 116349 * 150 / 100 = 174523.5 -> 174523
    assert_eq!(quote(full_cover(youth())), paid_in_full(174523));
}

#[test]
fn youthful_liability_plus_comprehensive_exact() {
    // 76336 * 150 / 100 = 114504 exactly
    let app = Application { comprehensive: true, ..youth() };
    assert_eq!(quote(app), paid_in_full(114504));
}

// ---------------------------------------------------------------------------
// Rule 4: good-student discount
// ---------------------------------------------------------------------------

#[test]
fn good_student_discount_applied_after_youthful_factor() {
    // 116349 * 150 / 100 = 174523 (rounded down)
    // 174523 *  90 / 100 = 157070.7 -> 157070
    // (A single combined factor 116349 * 135 / 100 = 157071 would be wrong.)
    assert_eq!(quote(good_student(full_cover(youth()))), paid_in_full(157070));
}

#[test]
fn good_student_discount_liability_only() {
    // 61337 * 1.5 -> 92005; 92005 * 0.9 = 82804.5 -> 82804
    assert_eq!(quote(good_student(youth())), paid_in_full(82804));
}

#[test]
fn good_student_gpa_exactly_3_0_qualifies() {
    let app = Application { gpa_tenths: 30, ..good_student(full_cover(youth())) };
    assert_eq!(quote(app).annual_cents, 157070);
}

#[test]
fn good_student_gpa_4_0_qualifies() {
    let app = Application { gpa_tenths: 40, ..good_student(full_cover(youth())) };
    assert_eq!(quote(app).annual_cents, 157070);
}

#[test]
fn gpa_2_9_gets_no_discount() {
    let app = Application { gpa_tenths: 29, ..good_student(full_cover(youth())) };
    assert_eq!(quote(app), paid_in_full(174523));
}

#[test]
fn part_time_student_gets_no_discount() {
    let app = Application { full_time_student: false, gpa_tenths: 40, ..full_cover(youth()) };
    assert_eq!(quote(app), paid_in_full(174523));
}

#[test]
fn adult_student_gets_no_discount() {
    // The discount is only for youthful drivers.
    let app = good_student(full_cover(adult()));
    assert_eq!(quote(app), paid_in_full(116349));
}

#[test]
fn good_student_with_a_claim_gets_no_discount_but_gets_surcharge() {
    // 174523 * 125 / 100 = 218153.75 -> 218153 (no 90/100 step)
    let app = Application { at_fault_claims: 1, ..good_student(full_cover(youth())) };
    assert_eq!(quote(app), paid_in_full(218153));
}

// ---------------------------------------------------------------------------
// Rule 5: one at-fault claim surcharge
// ---------------------------------------------------------------------------

#[test]
fn adult_one_claim_full_coverage() {
    // 116349 * 125 / 100 = 145436.25 -> 145436
    let app = Application { at_fault_claims: 1, ..full_cover(adult()) };
    assert_eq!(quote(app), paid_in_full(145436));
}

#[test]
fn adult_one_claim_liability_only() {
    // 61337 * 125 / 100 = 76671.25 -> 76671
    let app = Application { at_fault_claims: 1, ..adult() };
    assert_eq!(quote(app), paid_in_full(76671));
}

#[test]
fn youthful_one_claim_surcharge_after_youthful_factor() {
    // 61337 * 150 / 100 = 92005; 92005 * 125 / 100 = 115006.25 -> 115006
    let app = Application { at_fault_claims: 1, ..youth() };
    assert_eq!(quote(app), paid_in_full(115006));
}

// ---------------------------------------------------------------------------
// Rule 8: two or more at-fault claims
// ---------------------------------------------------------------------------

#[test]
fn two_claims_declined() {
    assert_declined(Application { at_fault_claims: 2, ..full_cover(adult()) });
}

#[test]
fn many_claims_declined() {
    assert_declined(Application { at_fault_claims: 3, ..adult() });
    assert_declined(Application { at_fault_claims: u32::MAX, ..adult() });
}

#[test]
fn two_claims_declined_even_for_good_student() {
    assert_declined(Application { at_fault_claims: 2, ..good_student(youth()) });
}

// ---------------------------------------------------------------------------
// Rule 6: financed vehicle needs collision and comprehensive
// ---------------------------------------------------------------------------

#[test]
fn financed_with_both_coverages_is_quoted() {
    let app = Application { financed: true, ..full_cover(adult()) };
    assert_eq!(quote(app), paid_in_full(116349));
}

#[test]
fn financed_without_physical_damage_declined() {
    assert_declined(Application { financed: true, ..adult() });
}

#[test]
fn financed_with_collision_only_declined() {
    assert_declined(Application { financed: true, collision: true, ..adult() });
}

#[test]
fn financed_with_comprehensive_only_declined() {
    assert_declined(Application { financed: true, comprehensive: true, ..adult() });
}

#[test]
fn not_financed_needs_no_physical_damage_coverage() {
    assert_quoted(Application { financed: false, ..adult() });
}

// ---------------------------------------------------------------------------
// Rule 7: deductible cap
// ---------------------------------------------------------------------------

#[test]
fn deductible_exactly_1000_dollars_is_allowed() {
    let app = Application { deductible_cents: 100_000, ..adult() };
    assert_eq!(quote(app), paid_in_full(61337));
}

#[test]
fn deductible_one_cent_over_cap_declined() {
    assert_declined(Application { deductible_cents: 100_001, ..adult() });
}

#[test]
fn huge_deductible_declined() {
    assert_declined(Application { deductible_cents: u64::MAX, ..full_cover(adult()) });
}

#[test]
fn zero_deductible_allowed() {
    assert_quoted(Application { deductible_cents: 0, ..adult() });
}

#[test]
fn deductible_does_not_change_premium() {
    let low = quote(Application { deductible_cents: 0, ..full_cover(adult()) });
    let high = quote(Application { deductible_cents: 100_000, ..full_cover(adult()) });
    assert_eq!(low, high);
}

// ---------------------------------------------------------------------------
// Rules 1 & 2: age, minimum age 16
// ---------------------------------------------------------------------------

#[test]
fn sixteenth_birthday_on_quote_date_is_quoted() {
    // Age 16, youthful: 61337 -> 92005
    let app = Application { birth: d(2010, 6, 15), ..adult() };
    assert_eq!(quote(app), paid_in_full(92005));
}

#[test]
fn day_before_sixteenth_birthday_declined() {
    assert_declined(Application { birth: d(2010, 6, 16), ..adult() });
}

#[test]
fn sixteenth_birthday_next_month_declined() {
    assert_declined(Application { birth: d(2010, 7, 1), ..adult() });
}

#[test]
fn sixteenth_birthday_last_month_is_quoted() {
    assert_quoted(Application { birth: d(2010, 5, 31), ..adult() });
}

#[test]
fn infant_born_this_year_declined() {
    assert_declined(Application { birth: d(2026, 1, 1), ..adult() });
}

#[test]
fn born_on_quote_date_declined() {
    assert_declined(Application { birth: QUOTE_DATE, ..adult() });
}

#[test]
fn under_16_declined_regardless_of_other_fields() {
    let app = Application { birth: d(2012, 1, 1), monthly: true, ..good_student(full_cover(adult())) };
    assert_declined(app);
}

// Rule 3 boundary at 25.

#[test]
fn twenty_fifth_birthday_on_quote_date_is_not_youthful() {
    let app = Application { birth: d(2001, 6, 15), ..full_cover(adult()) };
    assert_eq!(quote(app), paid_in_full(116349));
}

#[test]
fn day_before_twenty_fifth_birthday_is_youthful() {
    let app = Application { birth: d(2001, 6, 16), ..full_cover(adult()) };
    assert_eq!(quote(app), paid_in_full(174523));
}

#[test]
fn year_boundary_birthday_on_dec_31() {
    // Born 2001-12-31, quoted 2026-12-30: still 24. Quoted 2026-12-31: 25.
    let base = Application { birth: d(2001, 12, 31), ..full_cover(adult()) };
    let before = Application { quote_date: d(2026, 12, 30), ..base };
    let on = Application { quote_date: d(2026, 12, 31), ..base };
    assert_eq!(quote(before).annual_cents, 174523);
    assert_eq!(quote(on).annual_cents, 116349);
}

#[test]
fn quote_on_jan_1_after_dec_31_birthday() {
    // Born 2001-12-31, quoted 2027-01-01: 25, not youthful.
    let app = Application { birth: d(2001, 12, 31), quote_date: d(2027, 1, 1), ..full_cover(adult()) };
    assert_eq!(quote(app).annual_cents, 116349);
}

// Rule 1: Feb 29 birthdays.

#[test]
fn feb29_birthday_in_leap_year_falls_on_feb29() {
    // Born 2008-02-29; 2024 is a leap year, so the 16th birthday is 2024-02-29.
    let base = Application { birth: d(2008, 2, 29), ..adult() };
    assert_declined(Application { quote_date: d(2024, 2, 28), ..base });
    assert_eq!(quote(Application { quote_date: d(2024, 2, 29), ..base }), paid_in_full(92005));
}

#[test]
fn feb29_birthday_in_non_leap_year_falls_on_mar1() {
    // Born 2000-02-29; 2025 is not a leap year, so the 25th birthday is 2025-03-01.
    let base = Application { birth: d(2000, 2, 29), ..full_cover(adult()) };
    let feb28 = Application { quote_date: d(2025, 2, 28), ..base };
    let mar1 = Application { quote_date: d(2025, 3, 1), ..base };
    assert_eq!(quote(feb28), paid_in_full(174523), "still 24 on Feb 28");
    assert_eq!(quote(mar1), paid_in_full(116349), "25 on Mar 1");
}

#[test]
fn feb29_birthday_sixteenth_in_non_leap_year_declined_on_feb28() {
    // A 16th birthday of a Feb 29 baby normally lands in a leap year, except
    // across a century: born 2084-02-29, and 2100 is not a leap year
    // (divisible by 100, not by 400), so the 16th birthday is 2100-03-01.
    let base = Application { birth: d(2084, 2, 29), ..adult() };
    assert_declined(Application { quote_date: d(2100, 2, 28), ..base });
    assert_eq!(quote(Application { quote_date: d(2100, 3, 1), ..base }), paid_in_full(92005));
}

#[test]
fn feb29_birthday_in_year_2000_is_leap() {
    // 2000 is a leap year (divisible by 400): born 1984-02-29, 16 on 2000-02-29.
    let base = Application { birth: d(1984, 2, 29), ..adult() };
    assert_declined(Application { quote_date: d(2000, 2, 28), ..base });
    assert_quoted(Application { quote_date: d(2000, 2, 29), ..base });
}

#[test]
fn feb28_birthday_not_moved_in_non_leap_year() {
    // Only Feb 29 moves; a Feb 28 birthday is Feb 28.
    let app = Application { birth: d(2000, 2, 28), quote_date: d(2025, 2, 28), ..full_cover(adult()) };
    assert_eq!(quote(app).annual_cents, 116349);
}

// ---------------------------------------------------------------------------
// Rule 10: payment plans
// ---------------------------------------------------------------------------

#[test]
fn monthly_adult_liability_rounds_up_and_adds_fee() {
    // 61337 / 12 = 5111.42 -> 5112; + 300 = 5412
    let app = Application { monthly: true, ..adult() };
    assert_eq!(quote(app), Quote { ok: true, annual_cents: 61337, installment_cents: 5412 });
}

#[test]
fn monthly_adult_full_coverage() {
    // 116349 / 12 = 9695.75 -> 9696; + 300 = 9996
    let app = Application { monthly: true, ..full_cover(adult()) };
    assert_eq!(quote(app), Quote { ok: true, annual_cents: 116349, installment_cents: 9996 });
}

#[test]
fn monthly_exactly_divisible_does_not_round_up() {
    // Youthful liability + comprehensive: 114504 = 12 * 9542 exactly; + 300 = 9842
    let app = Application { monthly: true, comprehensive: true, ..youth() };
    assert_eq!(quote(app), Quote { ok: true, annual_cents: 114504, installment_cents: 9842 });
}

#[test]
fn monthly_with_good_student_discount() {
    // 116349 -> 174523 -> 157070; 157070 / 12 = 13089.17 -> 13090; + 300 = 13390
    let app = Application { monthly: true, ..good_student(full_cover(youth())) };
    assert_eq!(quote(app), Quote { ok: true, annual_cents: 157070, installment_cents: 13390 });
}

#[test]
fn monthly_with_surcharge() {
    // 218153 / 12 = 18179.42 -> 18180; + 300 = 18480
    let app = Application { monthly: true, at_fault_claims: 1, ..full_cover(youth()) };
    assert_eq!(quote(app), Quote { ok: true, annual_cents: 218153, installment_cents: 18480 });
}

#[test]
fn payment_plan_does_not_change_annual_premium() {
    for base in [adult(), full_cover(adult()), youth(), good_student(full_cover(youth()))] {
        let full = quote(Application { monthly: false, ..base });
        let monthly = quote(Application { monthly: true, ..base });
        assert_eq!(full.annual_cents, monthly.annual_cents, "{base:?}");
        assert_eq!(full.installment_cents, full.annual_cents, "{base:?}");
    }
}

#[test]
fn declined_monthly_quote_has_no_fee() {
    assert_declined(Application { monthly: true, at_fault_claims: 2, ..adult() });
    assert_declined(Application { monthly: true, deductible_cents: 100_001, ..adult() });
    assert_declined(Application { monthly: true, financed: true, ..adult() });
}

// ---------------------------------------------------------------------------
// Everything combined
// ---------------------------------------------------------------------------

#[test]
fn financed_youthful_good_student_monthly_at_max_deductible() {
    let app = Application {
        birth: d(2008, 2, 29),
        quote_date: d(2026, 3, 1), // 2026 not leap: 18th birthday on Mar 1
        financed: true,
        collision: true,
        comprehensive: true,
        deductible_cents: 100_000,
        at_fault_claims: 0,
        full_time_student: true,
        gpa_tenths: 35,
        monthly: true,
    };
    assert_eq!(quote(app), Quote { ok: true, annual_cents: 157070, installment_cents: 13390 });
}
