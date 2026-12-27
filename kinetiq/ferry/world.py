"""The Last Ferry v1. Pure one-second reducer in ENU metres. No I/O or provider."""
import math
from random import Random

from .intent import Observation, Option, fingerprint, rotation
from .study import RESIDENTS

ROUTES = {"west": -9, "east": 9, "loop": 36}
SOCKET = {"west": [-6,14], "east": [6,14]}
BOARD = [0,78]
GATE = [0,77]
START = [0,1]
WINDOWS = (1,36,76)
HAND_LIMIT = .05
CLEAR = .01


def stream(seed, *parts):
    return Random(fingerprint([seed, *parts]))


def scenario(seed, rig):
    bodies = list(range(8))
    stream(seed, "body").shuffle(bodies)
    travelers = {}
    for i, a in enumerate(RESIDENTS):
        r = stream(seed,"passenger",a)
        travelers[a] = dict(body=bodies[i], origin=[(i-3.5)*2, -r.randint(3,10)],
                            deadline=r.randint(80,118), available=1, destination=BOARD,
                            speed=round(r.uniform(1.15,1.56),3), care=round(r.uniform(.1,1.35),3))
    return dict(trips=travelers, tie=stream(seed,"tie").randrange(8), ordering=fingerprint([seed,"menu"]),
                rig=fingerprint(rig), sockets=SOCKET, stock=1, boarding=[74,120], threshold=.15)


def walk(pos, goal, distance):
    length = math.dist(pos, goal)
    if length <= distance:
        return list(goal)
    return [round(x+(y-x)*distance/length,6) for x,y in zip(pos,goal)]


def rehearsal(body, side, grip, load, tick):
    # East and west side rails, 5 cm of clothing on either shoulder.
    width = 2.18 if side == "west" else 2.36
    margin = width/2 - .86 - body["span"]/2 - .05
    contact = body["grips"][grip]["error"]
    cause = "grip" if contact>HAND_LIMIT else "turn" if margin<CLEAR else "clear"
    return dict(ok=cause=="clear", limit=cause, clearance=round(margin,6), revision=tick,
                seconds=math.ceil(math.dist(load,SOCKET[side])/.65)+6)


def route(pos, side, old):
    x,y = pos
    goal = ROUTES[side]
    if y>=52:
        return [GATE]
    nodes = []
    if y>15 and old and old!=side:
        nodes.append([x,15])
    if y < 15 or old != side:
        nodes.append([goal,15])
    if y < 52:
        nodes.append([goal,52])
    return nodes + [GATE]


def speed(trip, side, p, lit):
    if side in SOCKET and side != lit and 18<=p[1]<51:
        return trip["speed"]*.47
    return trip["speed"]


def eta(trip,pos,side,old,lit):
    seconds = 1.
    for node in route(pos,side,old):
        length = math.dist(pos,node)
        dark = 0.
        if side in SOCKET and side != lit and node[1]!=pos[1]:
            low,high=sorted((node[1],pos[1]))
            dark = length*max(0,min(51,high)-max(18,low))/(high-low)
        seconds += (length-dark+dark/.47)/trip["speed"]
        pos = node
    return round(seconds,2)


class World:
    def __init__(self, layout, rig, shock=None):
        if layout["rig"]!=fingerprint(rig) or shock not in [None,*SOCKET]:
            raise ValueError("Scenario binding")
        self.layout, self.rig, self.shock = layout, rig, shock
        self.t = 0
        self.people = {a:dict(pos=list(t["origin"]), body=t["body"], goal=None, path=[], arrived=None,
                              uses=[], mail=[], queue=None, helped=False) for a,t in layout["trips"].items()}
        self.light = dict(pos=list(START), status="stock", crew=[], side=None, age=0, owners=[], paid=0)
        self.closed = None

    @property
    def lit(self):
        return self.light["side"] if self.light["paid"] else None

    def begin(self, tick):
        if tick != self.t+1 or tick>120:
            raise ValueError("Clock violation")
        self.t=tick
        if tick==36:
            self.closed=self.shock
        return {a:self.see(a) for a,p in self.people.items()
                if tick in WINDOWS and not p["arrived"] and p["queue"] is None}

    def order(self):
        return [RESIDENTS[i] for i in rotation(8,self.t+self.layout["tie"])]

    def see(self, a):
        p,l = self.people[a],self.light
        trip=self.layout["trips"][a]
        choices=[]
        signs=list(p["mail"])
        if self.closed:
            signs.append("posted closure "+self.closed)
        if self.lit:
            signs.append("beacon "+self.lit)
        if a in l["crew"]:
            remaining=math.ceil(math.dist(l["pos"],SOCKET[l["side"]])/.65)+4
            choices.append(Option("keep",l["side"],remaining+eta(trip,SOCKET[l["side"]],l["side"],None,l["side"]),3,32))
        for side in ROUTES:
            if side==self.closed:
                continue
            travel=eta(trip,p["pos"],side,p["goal"],self.lit)
            choices.append(Option("withdraw" if a in l["crew"] else "go",side,travel))
            if side in SOCKET and not l["crew"] and not l["paid"] and math.dist(p["pos"],l["pos"])<=16:
                body=self.rig["bodies"][p["body"]]
                test=rehearsal(body,side,0,l["pos"],self.t)
                signs.append(side+" grip "+test["limit"])
                if test["ok"]:
                    approach=math.dist(p["pos"],l["pos"])/trip["speed"]
                    duration=approach+test["seconds"]+eta(trip,SOCKET[side],side,None,side)
                    # Nearby public presence only. Deadlines and preferences stay private.
                    near=sum(math.dist(q["pos"],p["pos"])<15 for q in self.people.values() if not q["arrived"])-1
                    choices.append(Option("offer",side,round(duration,2),6,5*min(7,near)))
        if a not in l["crew"]:
            choices.append(Option("wait","here",135-self.t+32))
            if self.t < 76 and math.dist(p["pos"],l["pos"])<=16 and not l["paid"]:
                choices.append(Option("invite","nearby",138-self.t,1,9))
        stream(self.layout["ordering"],a,self.t).shuffle(choices)
        return Observation(fingerprint([a,p,self.t,l["status"],self.closed]),
                           trip["deadline"]-self.t+1,trip["care"],tuple(choices),tuple(signs[-8:]))

    def dispatch(self,a,side):
        p=self.people[a]
        p.update(path=route(p["pos"],side,p["goal"]),goal=side)

    def release(self,notes,reason):
        l=self.light
        notes.append([reason,*l["crew"]])
        for a in l["crew"]:
            self.people[a]["mail"]=[reason]
        l.update(crew=[],status="stock",side=None,age=0)

    def carry(self,notes):
        l=self.light
        crew=l["crew"]
        samples=[]
        if not crew:
            return samples
        side=l["side"]
        crew_bodies=[self.rig["bodies"][self.people[a]["body"]] for a in crew]
        if side==self.closed or any(not rehearsal(b,side,i,l["pos"],self.t)["ok"] for i,b in enumerate(crew_bodies)):
            self.release(notes,"obstruction")
            return samples
        def stance(i, pos):
            return [round(pos[0]+(2*i-1)*.86,6),round(pos[1]-.24,6)]
        if l["status"]=="approach":
            for i,a in enumerate(crew):
                p=self.people[a]
                p["pos"]=walk(p["pos"],stance(i,l["pos"]),self.layout["trips"][a]["speed"])
            if all(self.people[a]["pos"]==stance(i,l["pos"]) for i,a in enumerate(crew)):
                l.update(status="grip",age=0)
                notes.append(["grip",*crew])
            return samples
        if any(self.people[a]["pos"]!=stance(i,l["pos"]) for i,a in enumerate(crew)):
            self.release(notes,"lost-contact")
            return samples
        goal=SOCKET[side]
        old=l["pos"]
        next_pos=walk(old,goal,.65) if l["status"]=="carry" else old
        # Continuous widths for rectangular proxies, conservatively applied for the whole sweep.
        for i in range(2):
            body=crew_bodies[i]
            radius=body["span"]/2+.05
            if .86-radius-.52<CLEAR:
                self.release(notes,"collision")
                return []
            # Swept against current bystanders. A passenger never moves into the
            # transport lane during a lift. Include a quarter-step guard band.
            for part in range(9):
                center=[x+(y-x)*part/8 for x,y in zip(old,next_pos)]
                for a,p in self.people.items():
                    if a not in crew and not p["arrived"] and (
                        math.dist(p["pos"],center)<.86 or math.dist(p["pos"],stance(i,center))<.61):
                        self.release(notes,"occupied")
                        return []
                hand=body["grips"][1-i]["palm"]
                foot=stance(i,center)
                palm=[foot[0]-hand[0],foot[1]+hand[2],hand[1]]
                handle=[center[0]+(2*i-1)*.52,center[1],1.06]
                err=math.dist(palm,handle)
                if err>HAND_LIMIT:
                    self.release(notes,"grip-failed")
                    return []
                samples.append(round(err,7))
        l["pos"]=next_pos
        l["age"]+=1
        for i,a in enumerate(crew):
            self.people[a]["pos"]=stance(i,next_pos)
        if l["status"]=="grip" and l["age"]>=2:
            l.update(status="carry",age=0)
        elif l["status"]=="carry" and next_pos==goal:
            l.update(status="align",age=0)
        elif l["status"]=="align" and l["age"]>=2:
            l.update(status="install",age=0)
        elif l["status"]=="install" and l["age"]>=2:
            l.update(status="placed",owners=list(crew),paid=1,crew=[])
            notes.append(["settle",side,*crew])
            for a in crew:
                self.dispatch(a,side)
        return samples

    def step(self, choices, revoked=(), change=None):
        notes=[]
        l=self.light
        if change:
            a,form=change
            self.people[a]["body"]=form
            notes.append(["rebind",a,form])
        if l["crew"] and any(a in revoked or (a in choices and choices[a].action=="withdraw") for a in l["crew"]):
            self.release(notes,"withdraw")
        offers={s:[] for s in SOCKET}
        for a in self.order():
            if a not in choices or a in revoked:
                continue
            o=choices[a]
            p=self.people[a]
            p["mail"].clear()
            if o.action=="keep":
                continue
            if o.action in ("go","withdraw"):
                self.dispatch(a,o.target)
            else:
                p.update(goal=None,path=[])
                if o.action=="offer":
                    offers[o.target].append(a)
                if o.action=="invite":
                    for b,q in self.people.items():
                        if b!=a and math.dist(q["pos"],p["pos"])<=15:
                            q["mail"]=["invitation"]
        for a in self.order():
            o=choices.get(a)
            if o and o.action=="offer" and len(offers[o.target])>=2 and not l["crew"] and not l["paid"]:
                crew=sorted(offers[o.target][:2],key=lambda k:self.people[k]["pos"][0])
                l.update(crew=crew,side=o.target,status="approach")
                for k in crew:
                    self.people[k]["helped"]=True
                notes.append(["reserve",o.target,*crew])
        for side,group in offers.items():
            for a in group:
                if a not in l["crew"]:
                    self.people[a]["mail"]=["no match"]
                    # An offer includes taking that route if unpaired.
                    self.dispatch(a,side)
        carriers=set(l["crew"])
        contact=self.carry(notes)
        for a in self.order():
            p=self.people[a]
            if a in carriers or p["arrived"] or not p["path"] or a in revoked:
                continue
            if p["goal"]==self.closed and p["pos"][1]<52:
                p["path"]=[]
                notes.append(["blocked",a])
                continue
            trip=self.layout["trips"][a]
            v=speed(trip,p["goal"],p["pos"],self.lit)
            if (a not in l["owners"] and p["goal"]==self.lit and not p["uses"]
                    and 18<=p["pos"][1]<51 and v>speed(trip,p["goal"],p["pos"],None)):
                lit=eta(trip,p["pos"],p["goal"],p["goal"],self.lit)
                dark=eta(trip,p["pos"],p["goal"],p["goal"],None)
                if dark>lit:
                    p["uses"]=[self.t,round(dark-lit,2)]
                    notes.append(["dependent",a,p["goal"],p["uses"][1]])
            to=walk(p["pos"],p["path"][0],v)
            if l["crew"] and any(math.dist(walk(p["pos"],to,v*k/8),l["pos"])<1.65 for k in range(9)):
                continue
            p["pos"]=to
            if p["pos"]==p["path"][0]:
                p["path"].pop(0)
            if p["pos"]==GATE:
                p.update(queue=self.t,path=[])
        queue=[a for a in self.order() if self.people[a]["queue"] and self.people[a]["queue"]<self.t and not self.people[a]["arrived"]]
        if queue and 74<=self.t<=120:
            a=min(queue,key=lambda k:self.people[k]["queue"])
            self.people[a]["pos"]=walk(self.people[a]["pos"],BOARD,1)
            self.people[a]["arrived"]=self.t
            notes.append(["board",a])
        return dict(notes=notes,contact=contact,light={k:v for k,v in l.items() if k!="age"},
                    closed=self.closed,people={a:[p["pos"],p["body"],p["goal"],p["arrived"]] for a,p in self.people.items()},
                    state=fingerprint([self.people,l,self.t,self.closed]))
