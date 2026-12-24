import json, urllib.request
exec(open('/tmp/probe/fields.py').read().split("for bn,b")[0].split("names=")[0])
names="""debug _debug trace explain verbose details breakdown why rules show_rules dry_run test mode version engine_version
license_date licence_date license_issued license_issue_date licensed_on first_licensed date_licensed license_since permit_date
policy_start effective_date start_date inception_date renewal renewal_date prior_policy_end last_claim_date claim_date accident_date
vehicle_purchase_date purchase_date registration_date
claims_history claim_dates violation_dates dui_date conviction_date
state territory zip region garage_zip
driver drivers vehicle vehicles household
at_fault_claims_5y claims_3y claims_5y not_at_fault minor_violations major_violations points license_points mvr_points
prior_carrier prior_insurance_months months_insured lapse_days days_lapsed uninsured_days continuous_months
annual_miles annual_mileage_miles low_mileage
gender sex marital married spouse
age_years age_override""".split()
vals=[True,1,3,12,100,1000,"2025-06-15","2026-01-01","2020-01-01","2010-01-01","CA","NY","yes",[1],{"a":1}]
for bn,b in bases.items():
    ref=eng(b)
    for nm in names:
        for v in vals:
            r=dict(b); r[nm]=v; o=eng(r)
            if o!=ref: print(bn,nm,repr(v),o,"ref",ref)
print("done")
