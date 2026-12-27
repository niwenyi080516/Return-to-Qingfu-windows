"""Periodic cut fibres, aggregate and broad wear. R = fibre luminance,
G = aggregate, B = low frequency variation. All linear, centered on 0.5."""
from pathlib import Path
import numpy as np
from PIL import Image
rng=np.random.default_rng(727)
n=512
def field(cells):
    a=rng.normal(size=(cells,cells))
    uv=np.arange(n)*cells/n
    x=uv.astype(int)
    w=uv-x
    w=w*w*(3-2*w)
    for axis in range(2):
        a=(a[:,x]*(1-w)+a[:,(x+1)%cells]*w).T
    return (a-a.mean())/a.std()
def noise(scales):
    x=sum(field(k)*a for k,a in scales)
    return x/x.std()
# 1.65m samples, 1-3cm fibres, local lay and overlapping clumps.
lay=field(11)*.77
fibres=np.zeros((n,n))
x,y=rng.integers(n,size=(2,47000))
theta=lay[y,x]+rng.normal(size=len(x))*.52
dx=np.sin(theta)
dy=np.cos(theta)
value=rng.normal(size=len(x))
length=rng.integers(3,10,size=len(x))
for step in range(10):
    np.add.at(fibres,((y+np.rint(step*dy).astype(int))%n,(x+np.rint(step*dx).astype(int))%n),value*(step<length))
f=fibres/fibres.std()*.108+noise([(20,.55),(83,1)])*.045
g=noise([(13,.3),(64,.5),(171,.7),(512,1)])*.081
b=noise([(4,.64),(9,.44),(22,.25),(53,.23),(128,.14)])*.103
output=np.clip(.5+np.stack([f,g,b],-1),.15,.85)
Image.fromarray(np.rint(output*255).astype(np.uint8)).save(Path(__file__).with_name('T_QF_Fibres.png'))
