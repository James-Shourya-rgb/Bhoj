"""Adapt Phase 4 station assignment to plan backwards from a shared deadline."""
DEFAULTS = dict(temp=9, fog=1, delay=0, stations=2, deadline=135)
# Batch size, minutes per batch, preferred maximum wait in minutes.
RECIPES = [(35,20,25),(50,25,60),(40,30,45),(60,15,75)]

def schedule(dishes,settings,elapsed):
    due=settings['deadline']-elapsed
    lanes=[[] for _ in range(settings['stations'])]
    loads=[0]*len(lanes)
    order=sorted(range(len(dishes)),key=lambda i:(RECIPES[i][2],-dishes[i]['need'],i))
    for i in order:
        size,duration,hold=RECIPES[i]
        remaining=dishes[i]['need']
        while remaining:
            station=min(range(len(lanes)),key=loads.__getitem__)
            qty=min(size,remaining)
            lanes[station].append((i,qty,duration,hold))
            loads[station]+=duration
            remaining-=qty
    tasks=[]
    for station,lane in enumerate(lanes):
        start=max(0,due-loads[station])
        for i,qty,duration,hold in reversed(lane):
            finish=max(start+duration,due-hold)
            tasks.append(dict(dish=i,qty=qty,station=station+1,start=finish-duration,
                              end=finish,late=max(0,finish-due)))
            start=finish
    return sorted(tasks,key=lambda t:(t['start'],t['station']))
