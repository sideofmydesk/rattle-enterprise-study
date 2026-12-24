import json, urllib.request
U="http://127.0.0.1:18091/quote"
def eng(r):
    req=urllib.request.Request(U,json.dumps(r).encode(),{"Content-Type":"application/json"})
    try: return json.load(urllib.request.urlopen(req))
    except Exception as ex: return {"exc":str(ex)}
bases={"adult":{"birth":"1980-06-15","quote_date":"2026-06-15","financed":False,"collision":True,"comprehensive":True,"deductible_cents":50000,"at_fault_claims":0,"full_time_student":False,"gpa_tenths":0,"monthly":True},
       "youth":{"birth":"2005-06-15","quote_date":"2026-06-15","financed":True,"collision":True,"comprehensive":True,"deductible_cents":50000,"at_fault_claims":1,"full_time_student":True,"gpa_tenths":35,"monthly":True},
       "senior":{"birth":"1940-06-15","quote_date":"2026-06-15","financed":False,"collision":False,"comprehensive":False,"deductible_cents":100000,"at_fault_claims":0,"full_time_student":False,"gpa_tenths":0,"monthly":False}}
names="""state zip zipcode postal_code territory region county city country vehicle_year vehicle_age model_year vehicle_value vehicle_type vehicle_use make model vin
annual_mileage mileage miles commute_miles usage business_use rideshare garaged garage
dui duis dwi violations moving_violations tickets speeding_tickets accidents not_at_fault_claims at_fault claims prior_claims comprehensive_claims
multi_car multi_vehicle multi_policy bundle homeowner home_owner renter married marital_status gender sex
credit_score credit_tier insurance_score prior_insurance continuous_coverage lapse coverage_lapse years_insured
license_date license_years years_licensed licensed_date license_age learner permit
paperless autopay e_signature pay_in_full paid_in_full payment_plan installments
defensive_driving defensive_driver_course driver_training drivers_ed driver_ed telematics safe_driver good_driver loyalty years_with_company
anti_theft antitheft airbags abs safety_features
senior retired military veteran employee occupation affinity group discount discount_code promo promo_code coupon
sr22 high_risk cancelled excluded_driver additional_drivers drivers num_drivers vehicles num_vehicles
liability_limit limits bodily_injury property_damage uninsured_motorist um medical_payments pip rental roadside towing gap
deductible collision_deductible comprehensive_deductible policy_term term months six_month effective_date
student gpa away_at_school distant_student good_student honor_roll age""".split()
vals=[True,1,2,5,100,"yes","CA",-1,0,False]
for bn,b in bases.items():
    ref=eng(b)
    for nm in names:
        for v in vals:
            r=dict(b); r[nm]=v; o=eng(r)
            if o!=ref: print(bn,nm,repr(v),o,"ref",ref)
print("done")
