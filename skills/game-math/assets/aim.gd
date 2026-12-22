class_name Aim
## Launch velocity that meets a moving target, or Vector3.ZERO when out of reach.
## `gravity` is the vector acting on the shot (ZERO for a straight one); `dt` the physics step,
## 0.0 for a shot moved by p0 + v t + g t^2 / 2.
static func launch(offset: Vector3, target_velocity: Vector3, gravity: Vector3, speed: float,
        max_time: float, dt: float, high := false) -> Vector3:
    const STEPS := 200
    var found := 0.0
    var before := 0.0
    for i in range(1, STEPS + 1):
        var t := max_time * i / STEPS
        var over := _velocity(offset, target_velocity, gravity, t, dt).length() - speed
        if i == 1 and over <= 0.0:
            found = t
        elif i > 1 and (before > 0.0) != (over > 0.0):
            found = _refine(offset, target_velocity, gravity, speed, dt, t - max_time / STEPS, t,
                    over > 0.0)
        if found > 0.0 and not high:
            break
        before = over
    return _velocity(offset, target_velocity, gravity, found, dt) if found > 0.0 else Vector3.ZERO

static func _velocity(offset: Vector3, moving: Vector3, gravity: Vector3, t: float,
        dt: float) -> Vector3:
    return offset / t + moving - gravity * (t + dt) / 2.0

static func _refine(offset: Vector3, moving: Vector3, gravity: Vector3, speed: float, dt: float,
        from: float, to: float, rising: bool) -> float:
    for i in 24:
        var middle := (from + to) / 2.0
        if (_velocity(offset, moving, gravity, middle, dt).length() > speed) == rising:
            to = middle
        else:
            from = middle
    return (from + to) / 2.0
