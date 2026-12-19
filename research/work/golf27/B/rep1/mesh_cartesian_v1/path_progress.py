"""Follow one checked joint-space line under the existing slew/tracking bounds."""
import numpy as np


def advance(start,goal,last,measured,progress,slew,tracking):
    start=np.asarray(start,float);direction=np.asarray(goal)-start;lower=float(progress);upper=1.
    for center,bound in [(np.asarray(last),np.asarray(slew)),(np.asarray(measured),np.asarray(tracking))]:
        for i,d in enumerate(direction):
            lo=center[i]-bound[i];hi=center[i]+bound[i]
            if abs(d)<1e-12:
                if start[i]<lo-1e-9 or start[i]>hi+1e-9:return np.asarray(last).copy(),progress,False
                continue
            a=(lo-start[i])/d;b=(hi-start[i])/d;lower=max(lower,min(a,b));upper=min(upper,max(a,b))
    if upper<lower-1e-9 or upper<progress-1e-9:return np.asarray(last).copy(),progress,False
    chosen=max(progress,min(1.,upper));return start+chosen*direction,float(chosen),True
