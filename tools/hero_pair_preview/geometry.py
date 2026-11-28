"""Geometry shared by the Hero Remote fitting models."""


from math import cos, sin, tau





from mathutils import Vector


def smoothstep(start, end, value):
    t = min(1.0, max(0.0, (value - start) / (end - start)))
    return t * t * (3.0 - 2.0 * t)


def flow_lock(vertices, faces, path):
    path = [Vector(point) for point in path]
    count, steps = 8, 12
    start = len(vertices)
    for ring in range((len(path) - 1) * count + 1):
        idx = min(ring // count, len(path) - 2)
        t = (ring - idx * count) / count
        a, b = path[max(0, idx - 1)], path[idx]
        c, d = path[idx + 1], path[min(len(path) - 1, idx + 2)]
        velocity = c - a
        curve = 2*a - 5*b + 4*c - d
        cubic = 3*b - 3*c + d - a
        sample = b + .5 * (velocity + (curve + cubic*t)*t)*t
        tangent = (velocity.xyz + 2*curve.xyz*t + 3*cubic.xyz*t*t).normalized()
        across = Vector((0, -1, 0)).cross(tangent).normalized()
        depth = tangent.cross(across)
        for i in range(steps):
            angle = tau * i / steps
            off = cos(angle) * across + .64 * sin(angle) * depth
            vertices.append(sample.xyz + sample.w * off)
            if ring:
                left = start + (ring - 1) * steps + i
                right = start + (ring - 1) * steps + (i + 1) % steps
                faces.append((left, right, right + steps, left + steps))
    faces.append(tuple(reversed(range(start, start + steps))))
    faces.append(tuple(range(len(vertices) - steps, len(vertices))))
