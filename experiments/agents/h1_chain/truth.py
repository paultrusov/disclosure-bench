from decimal import Decimal as D, ROUND_HALF_UP
def r(x): return x.quantize(D('0.01'), rounding=ROUND_HALF_UP)

# Step 1: gross portfolio value
s1 = r(D('1250')*D('84.60') + D('3400')*D('21.75') + D('12480.00'))
# Step 2: annual management fee 0.85% of step1, deducted
s2 = r(s1 - r(s1*D('0.0085')))
# Step 3: net out client withdrawal of 18,750.00
s3 = r(s2 - D('18750.00'))
# Step 4: market return +3.40%
s4 = r(s3 * D('1.0340'))
# Step 5: rebalance transaction cost = 0.12% of value, deducted
s5 = r(s4 - r(s4*D('0.0012')))
# Step 6: quarterly advisory fee 0.21% of value, deducted
s6 = r(s5 - r(s5*D('0.0021')))
# Step 7: tax: 15% of the amount by which value exceeds cost basis 300,000.00, deducted
s7 = r(s6 - r((s6 - D('120000.00'))*D('0.15')))
# Step 8: add accrued dividend 0.45% of value, then subtract 415.00 custodial charge
s8 = r(s7 + r(s7*D('0.0045')) - D('415.00'))

vals=[s1,s2,s3,s4,s5,s6,s7,s8]
for i,v in enumerate(vals,1): print(f"s{i} = {v}")
