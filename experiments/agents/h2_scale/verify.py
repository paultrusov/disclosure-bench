import json
from fractions import Fraction as F
from decimal import Decimal, ROUND_HALF_UP
D="/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/h2_scale/"
R1=F(125,10000);R2=F(9,1000);BK=F(2000000);DAYS=F(90,365)
def fee(n):
    n=F(n); return (min(n,BK)*R1+max(F(0),n-BK)*R2)*DAYS
def parse(fn):
    hh={}; cnt=0
    for L in open(D+fn):
        p=[x.strip() for x in L.split("|")]
        if len(p)==4 and p[0][0] in "AB" and p[0][1:].isdigit():
            nav=F(p[3].replace(",","")); hh[p[2]]=hh.get(p[2],F(0))+nav; cnt+=1
    t=sum(fee(v) for v in hh.values())
    dq=Decimal(t.numerator)/Decimal(t.denominator)
    return cnt,len(hh),dq.quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
for f in ["case_100.txt","case_250.txt","case_600.txt","case_round300.txt"]:
    print(f, parse(f))
