"""Spear stance keys: long-shaft carry family and diagonal back holster."""
from functools import partial


def register(core):
    grip = core.GRIP_TWO
    length = 2.0
    point = (1.15, 0.48, -0.65)
    axis = (-0.65, 0.64, -0.41)
    edge = (0.7340937672745251, 0.3890046940128256, -0.5565803525859346)
    feet = {"L": (-0.62, core.REST_FEET["L"][1], -0.28), "R": (0.62, core.REST_FEET["R"][1], 0.22)}

    def idle():
        c = core.carry2h("STANCE_POLEARM_IDLE", length, point, axis, edge, -1.5, 0.015, lift=0.025, torso_yaw=-12, twist=0.4)
        c["mask"] = "full"
        c["feet"] = core.feet_track(length, (0, 1, 0), [], start=feet)
        return c

    def moving(name, seconds, pitch, sway, lift, twist):
        return core.carry2h(name, seconds, point, axis, edge, pitch, sway, lift=lift, torso_yaw=-12, twist=twist)

    # Owner: all draw/sheathe motion must go OVER THE SHOULDER, without bending behind the middle back.
    # Seat is derived from the reachable high palm and actual LowerTorso part centre (+0.2 above its rig joint).
    holster = dict(part="LowerTorso", position=(1.2600577071893198, 3.9097691712427203, 2.493297614327964), rotation=(57.5922600125266, -29.626547199380845, 9.935175219374619), draw_swap=0.60, sheathe_swap=1.40)
    shoulder_keys = [{'grip': [1.65, 2.55, 0.45], 'blade': [-0.14997780492718465, 0.5999112197087386, 0.7858836978184476], 'edge': [0.8562301054751097, -0.3186264950374547, 0.40662902397422307], 'r': [[0.8562301054751097, -0.14997780492718465, -0.4943446818843162], [-0.3186264950374547, 0.5999112197087386, -0.7338826099095962], [0.40662902397422307, 0.7858836978184476, 0.46587514460955504]]}, {'grip': [1.9, 2.55, -0.2], 'blade': [-0.3001651362499015, 0.9205064178330312, -0.2501376135415846], 'edge': [0.24688418789508923, 0.3282642687388345, 0.9117514834848038], 'r': [[0.24688418789508923, -0.3001651362499015, -0.9213843328098542], [0.3282642687388345, 0.9205064178330312, -0.2119209866850362], [0.9117514834848038, -0.2501376135415846, 0.32579196837089214]]}, {'grip': [1.6, 1.65, -0.85], 'blade': [-0.5490400192158567, 0.7287258436865006, -0.40928437796091127], 'edge': [0.5909970631481395, 0.6847614646934026, 0.4264084987675785], 'r': [[0.5909970631481395, -0.5490400192158565, -0.5909970631481395], [0.6847614646934026, 0.7287258436865005, 0.007770535010155726], [0.4264084987675785, -0.40928437796091116, 0.8066362811924157]]}, {'grip': [1.15, 0.54, -0.65], 'blade': [-0.6499350097483754, 0.6399360095984004, -0.4099590061489752], 'edge': [0.7340937672745251, 0.3890046940128256, -0.5565803525859346], 'r': [[0.7340937672745251, -0.6499350097483754, 0.19669983210992953], [0.3890046940128256, 0.6399360095984004, 0.6626894081357151], [-0.5565803525859346, -0.4099590061489752, 0.7226008056961059]]}]

    def route(draw):
        c = idle()
        r, g = c["weapon"][0]
        guard = dict(t=2.0, grip=tuple(g), blade=tuple(r[:, 1]), edge=tuple(r[:, 0]), r=r, free=True, exact=True)
        seat, over, front = shoulder_keys[:3]
        def wk(row, t, delta=(0, 0, 0)):
            return dict(t=t, grip=tuple(core.np.array(row["grip"])+core.np.array(delta)), blade=tuple(row["blade"]), edge=tuple(row["edge"]), r=core.np.array(row["r"]), free=True, exact=True)
        rest = core.rest_key(0, grip)
        keys = [rest, wk(seat,.55), wk(seat,.60), wk(seat,.82,tuple(core.np.array(seat["blade"])*.12)), wk(over,1.12), wk(front,1.42), dict(guard,t=1.78), guard]
        left_rest=(-1.5,.18,-.1)
        left_guard=core.np.array(c["hands"][0]["Left"])
        times=(0,.55,.60,.82,1.12,1.42,1.78,2.0)
        body=[]
        for t in times:
            u=max(0,min(1,(t-1.42)/.36))
            body.append(core.pose(t,(0,0,0),(-12*u,-1.5*u,0),(0,0,0),tuple(core.np.array(left_rest)+(left_guard-left_rest)*u),head=(12*u,1.5*u,0)))
        if not draw:
            keys=[dict(k,t=2.0-k["t"]) for k in reversed(keys)]
            body=[dict(k,t=2.0-k["t"]) for k in reversed(body)]
        clip=core.holster_clip("STANCE_POLEARM_"+("EQUIP" if draw else "UNEQUIP"),2.0,keys,body,grip=grip,anchor="end" if draw else "start")
        clip["arm_continuity"]=True
        clip["idle"]=c["name"]
        times=[k["t"] for k in body]
        clip["hands"]=[dict(R=r.tolist(),Right=list(p),Left=[float(core.np.interp(i/core.FPS,times,[k["lhand"][j] for k in body])) for j in range(3)]) for i,(r,p) in enumerate(clip["weapon"])]
        return clip


    return [idle,
            partial(moving, "STANCE_POLEARM_WALK", 1.2, -2, 0.07, 0.035, 2),
            partial(moving, "STANCE_POLEARM_RUN", 0.68, -6, 0.09, 0.04, 2),
            partial(moving, "STANCE_POLEARM_SPRINT", 0.53, -9, 0.10, 0.04, 2.5),
            partial(moving, "STANCE_POLEARM_LOCKON", 1.2, -2, 0.035, 0.025, 1), partial(route, True), partial(route, False)]
