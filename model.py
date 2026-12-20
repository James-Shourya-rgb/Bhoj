"""Discrete Bayesian arrival model and portion accounting."""
import math
from planner import schedule,DEFAULTS as SETTINGS
from inference import predict
MENU_INPUTS=[('Paneer Tikka','starter',.80),('Dal Makhani','main_course',.78),
             ('Veg Biryani','rice',.76),('Gulab Jamun','dessert',.91)]

def dish_baseline(i,invited,settings):
    name,category,popularity=MENU_INPUTS[i]
    size=max(150,invited)
    row=dict(guest_count=size,expected_attendance_rate=.85,dish_popularity=popularity,
             is_vegetarian=1,event_start_hour=18,temperature_c=settings['temp'],
             fog_level=settings['fog'],baraat_delay_min=settings['delay'],
             dish_name=name,dish_category=category,meal_type='dinner')
    return predict(row)*invited/size


CURVE = [0,.04,.12,.25,.42,.60,.74,.84,.91,.95,.98,.99,1]
# Tilt arrival odds earlier or later. Keep the same opening and closing.
PROFILES = [[p/(p+k*(1-p)) for p in CURVE] for k in (.55,1,1.8)]
DEFAULTS = [(65,120),(28,150),(45,200),(18,50)]

def attendance(history, invited):
    t=len(history)-1
    seen=history[-1]
    if t==12 or seen==invited:
        return seen,[seen,seen],history+[seen]*(12-t)
    # Opening check-ins are already certain. Model the remaining invitations.
    opening=history[0]

    counts=[b-a for a,b in zip(history,history[1:])]
    samples=[]
    for profile,prior in zip(PROFILES,[.25,.5,.25]):
        timing=sum(c*math.log(profile[i+1]-profile[i]) for i,c in enumerate(counts))
        for j in range(40,101):
            q=j/100
            unseen=1-q*profile[t]
            loglike=timing+sum(counts)*math.log(q)+(invited-seen)*math.log(unseen)
            # Temper the likelihood for guests arriving in family groups.
            score=math.log(prior)-.5*((q-.85)/.10)**2+loglike/3
            prob=q*(1-profile[t])/unseen
            mean=seen+(invited-seen)*prob
            samples.append((score,mean,(invited-seen)*prob*(1-prob),profile))
    peak=max(x[0] for x in samples)
    weights=[math.exp(x[0]-peak) for x in samples]
    norm=sum(weights)
    mean=sum(w*x[1] for w,x in zip(weights,samples))/norm
    var=sum(w*((m-mean)**2+v) for w,(_,m,v,_) in zip(weights,samples))/norm
    margin=1.645*math.sqrt(var)
    projected=history[:]
    for i in range(t+1,13):
        gain=sum(w*(m-seen)*(p[i]-p[t])/(1-p[t]) for w,(_,m,_,p) in zip(weights,samples))/norm
        projected.append(round(seen+gain))
    return round(mean),[max(seen,math.floor(mean-margin)),min(invited,math.ceil(mean+margin))],projected

def forecast(s):
    total,band,projected=attendance(s['history'],s['invited'])
    closed='discarded' in s
    if closed:
        total=s['history'][-1]
        band=[total,total]
        projected=s['history']+[total]*(13-len(s['history']))
    impact=dict(plan=0,expected=0,grams=0,unserved=0,discarded=0,discardCost=0,short=0)
    settings=s.get('settings',SETTINGS).copy()
    elapsed=15*(len(s['history'])-1)
    dishes=[]
    for i,raw in enumerate(s['dishes']):
        d=raw.copy()
        d.setdefault('cost',DEFAULTS[i][0])
        d.setdefault('grams',DEFAULTS[i][1])
        d.setdefault('plan',math.ceil(s['invited']*d['rate']))
        baseline=dish_baseline(i,s['invited'],settings)
        d['baseline']=round(baseline)
        prior=min(1,baseline/(.85*s['invited']))
        rate=(d['served']+80*prior)/(s['diners']+80)
        demand=d['served'] if closed else d['served']+math.ceil(rate*(total-s['diners']))
        d['target']=demand
        d['need']=max(0,demand-d['made'])
        qty=d['made']+d['need']
        impact['plan']+=d['plan']*d['cost']
        impact['expected']+=qty*d['cost']
        impact['grams']+=(max(0,d['plan']-demand)-(qty-demand))*d['grams']
        impact['unserved']+=(qty-demand)*d['grams']
        impact['short']+=max(0,demand-d['plan'])
        if closed:
            impact['discarded']+=s['discarded'][i]*d['grams']
            impact['discardCost']+=s['discarded'][i]*d['cost']
        dishes.append(d)
    return {**s,'tasks':schedule(dishes,settings,elapsed),'settings':settings,'dishes':dishes,'total':total,'band':band,'projected':projected,'impact':impact}
