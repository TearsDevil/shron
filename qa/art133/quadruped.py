"""Small reusable planar rig: world-locked plants and two-bone IK for each leg."""
import math
import numpy as np


def ease(i):
    i = max(0., min(1., i))
    return i*i*(3.-2.*i)


def between(x, a, b):
    return ease((x-a)/(b-a))


def pulse(x, a, b, c):
    return between(x, a, b)*(1.-between(x,b,c))


def mix(a, b, t):
    return a+(b-a)*t


def rotate(v, angle):
    c,s=math.cos(angle),math.sin(angle)
    return np.asarray(v) @ np.asarray([[c,s],[-s,c]])


def polar(v):
    return math.atan2(v[1],v[0])


def ik(joints, parent, target):
    """Select the anatomical bend side from the authored silhouette."""
    root, knee, foot = joints
    a,b = np.linalg.norm(knee-root),np.linalg.norm(foot-knee)
    v=target-parent
    length=float(np.linalg.norm(v))
    d=max(abs(a-b)+.02, min(a+b-.02,length))
    dvec=v/max(1e-8,length)
    spread=(a*a-b*b+d*d)/(2*d)
    delta=foot-root;offset=knee-root
    sign=1 if delta[0]*offset[1]-delta[1]*offset[0]>0 else -1
    tangent=np.asarray([-dvec[1],dvec[0]])*sign
    return np.asarray([parent, parent+dvec*spread+tangent*math.sqrt(max(0,a*a-spread*spread)),parent+dvec*d])


def walk_paw(base, t, swing_starts, width, stride, lift):
    """Fixed contact positions separated by smooth swing arcs. No in-place glide."""
    step=0
    for start in swing_starts:
        if t < start:
            break
        if t < start+width:
            q=(t-start)/width
            return base+np.asarray([-(step+ease(q))*stride,-lift*math.sin(math.pi*q)**1.35]), q
        step+=1
    return base+np.asarray([-step*stride,0.]), None
