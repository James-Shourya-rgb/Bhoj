"""Synthetic check at 7:30 PM. No observed weddings are used."""
import random
from statistics import mean
from model import CURVE, attendance

rng=random.Random(42)
old,new,covered=[],[],[]
for _ in range(500):
    turnout=rng.uniform(.60,.99)
    shift=rng.uniform(-.8,.8)
    times=[]
    for family in range(125):
        if rng.random()<turnout:
            times.extend([rng.gauss(4.8+shift,2.05)]*4)
    h=[0]+[sum(x<=i for x in times) for i in range(1,7)]
    total,(lo,hi),_=attendance(h,500)
    p=CURVE[6]
    weight=.25*(1-p)
    previous=min(500,max(h[-1],round((h[-1]+425*weight)/(p+weight))))
    old.append(abs(previous-len(times)))
    new.append(abs(total-len(times)))
    covered.append(lo<=len(times)<=hi)
print(f'500 synthetic events, mean absolute error in guests: previous {mean(old):.2f}, current {mean(new):.2f}. Range coverage {mean(covered):.1%}.')
