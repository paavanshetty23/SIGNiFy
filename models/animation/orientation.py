"""Rigid hand orientation interpolation, independent of Blender."""
import math


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def unit(v):
    length = math.sqrt(dot(v, v))
    if length < 1e-9:
        raise ValueError('Hand orientation needs nonzero axes')
    return tuple(x / length for x in v)


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def basis(direction, normal):
    y = unit(direction)
    z = tuple(n - yv * dot(normal, y) for n, yv in zip(normal, y))
    if dot(z, z) < 1e-8:
        # Deterministic least-parallel axis for malformed input only.
        axis = min([(1, 0, 0), (0, 1, 0), (0, 0, 1)], key=lambda a: abs(dot(a, y)))
        z = tuple(n - yv * dot(axis, y) for n, yv in zip(axis, y))
    z = unit(z)
    return cross(y, z), y, z


def quaternion(direction, normal):
    axes = basis(direction, normal)
    m = [[axes[col][row] for col in range(3)] for row in range(3)]
    trace = sum(m[i][i] for i in range(3))
    if trace > 0:
        s = math.sqrt(trace + 1) * 2
        return (s / 4, (m[2][1]-m[1][2])/s, (m[0][2]-m[2][0])/s, (m[1][0]-m[0][1])/s)
    i = max(range(3), key=lambda k: m[k][k])
    j, k = (i+1) % 3, (i+2) % 3
    s = math.sqrt(1 + m[i][i] - m[j][j] - m[k][k]) * 2
    q = [(m[k][j]-m[j][k])/s, 0, 0, 0]
    q[i+1], q[j+1], q[k+1] = s/4, (m[j][i]+m[i][j])/s, (m[k][i]+m[i][k])/s
    return tuple(q)


def interpolate_orientation(a_direction, a_normal, b_direction, b_normal, t):
    """Slerp the complete frame so palm and finger axes never collapse together."""
    a, b = quaternion(a_direction, a_normal), quaternion(b_direction, b_normal)
    cosine = dot(a, b)
    if cosine < 0:
        b, cosine = tuple(-v for v in b), -cosine
    if cosine > .9995:
        q = unit(tuple(x + t*(y-x) for x, y in zip(a, b)))
    else:
        angle = math.acos(max(-1, min(1, cosine)))
        q = tuple((math.sin((1-t)*angle)*x + math.sin(t*angle)*y)/math.sin(angle) for x, y in zip(a, b))
    w, x, y, z = q
    return ((2*(x*y-w*z), 1-2*(x*x+z*z), 2*(y*z+w*x)),
            (2*(x*z+w*y), 2*(y*z-w*x), 1-2*(x*x+y*y)))
