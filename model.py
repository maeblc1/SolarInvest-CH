"""Concave piecewise-affine NPV, exact cash-flow evaluation and slope bisection."""
from dataclasses import dataclass,replace
import numpy as np

@dataclass(frozen=True)
class Inputs:
    consumption:float=60000; budget:float=50000; roof:float=150; density:float=.2
    buy:float=.29813; sell:float=.068; rate:float=.04775; opex:float=.03
    years:int=25; degradation:float=.005; fixed:float=5278; variable:float=1628
    new_subsidy:bool=True; eligible:bool=True; subsidy_delay:float=1; yield_scale:float=1
    def validate(self):
        vals=[self.consumption,self.budget,self.roof,self.density,self.buy,self.sell,self.rate,self.opex,self.degradation,self.fixed,self.variable,self.subsidy_delay,self.yield_scale]
        if not np.isfinite(vals).all(): raise ValueError('All inputs must be finite')
        if not 0<self.consumption<100000: raise ValueError('Annual demand must be between 0 and 100,000 kWh (exclusive).')
        if min(self.budget,self.roof,self.buy,self.sell,self.opex,self.fixed,self.subsidy_delay)<0 or min(self.density,self.variable,self.yield_scale)<=0: raise ValueError('Costs, budget, area, tariffs and delay must be nonnegative; density, variable cost and yield scale positive.')
        if self.buy<self.sell: raise ValueError('This concave model requires avoided purchase price ≥ export price.')
        if self.rate<0 or not 0<=self.degradation<1 or not 1<=self.years<=40 or int(self.years)!=self.years: raise ValueError('Invalid rate, degradation or horizon.')
    @property
    def upper(self): return min(75,self.density*self.roof,(self.budget-self.fixed)/self.variable)
    @property
    def subsidy_rates(self): return ((400,340) if self.new_subsidy else (360,300)) if self.eligible else (0,0)

class Model:
    def __init__(self, solar, weights, inputs=Inputs()):
        inputs.validate(); self.p=inputs; self.solar=np.asarray(solar,float)*inputs.yield_scale; self.w=np.asarray(weights,float)
        if self.solar.ndim!=2 or self.solar.shape[1]!=8760 or self.w.shape!=(8760,) or not np.isfinite(self.solar).all() or not np.isfinite(self.w).all() or (self.solar<0).any() or (self.w<0).any() or not np.isclose(self.w.sum(),1): raise ValueError('Invalid hourly arrays')
        self.d=self.w*inputs.consumption
        # Aggregate discounted hourly min(D,xz) exactly using sorted breakpoints D/z.
        j=self.solar.shape[0]; t=np.arange(inputs.years); z=self.solar[None,:,:]*(1-inputs.degradation)**t[:,None,None]; discount=np.broadcast_to((1+inputs.rate)**(-t[:,None,None]-1)/j,z.shape)
        demand=np.broadcast_to(self.d,z.shape); pos=z>0; k=demand[pos]/z[pos]; c=(z*discount)[pos]; order=np.argsort(k); self.k=k[order];c=c[order]
        self.c=np.r_[0,np.cumsum(c)];self.ck=np.r_[0,np.cumsum(c*self.k)]; self.gpv=self.c[-1]
    def subsidy(self,x):
        a,b=self.p.subsidy_rates;return a*np.minimum(x,30)+b*np.maximum(0,np.asarray(x)-30)
    def npv(self,x):
        p=self.p;x=np.asarray(x,dtype=float); i=np.searchsorted(self.k,x,side='right');a=self.ck[i]+x*(self.gpv-self.c[i]);pv=(p.sell-p.opex)*x*self.gpv+(p.buy-p.sell)*a
        val=-p.fixed-p.variable*x+self.subsidy(x)/(1+p.rate)**p.subsidy_delay+pv
        return np.where(x==0,0,val)
    def slope(self,x,side='right'):
        p=self.p;i=np.searchsorted(self.k,x,side=side);a,b=p.subsidy_rates;sub=a if x<30 or (x==30 and side=='left') else b
        return -p.variable+sub/(1+p.rate)**p.subsidy_delay+(p.sell-p.opex)*self.gpv+(p.buy-p.sell)*(self.gpv-self.c[i])
    def optimize(self, upper=None, tol=1e-7, positive_only=False):
        u=self.p.upper if upper is None else min(float(upper),75)
        if u<2: return (None,float('-inf')) if positive_only else (0.,0.)
        a,b=2.,u
        if self.slope(a)>=0 and self.slope(b,'left')>=0: x=b
        elif self.slope(a)<=0: x=a
        else:
            while b-a>tol:
                m=(a+b)/2
                if self.slope(m)>0:a=m
                else:b=m
            x=(a+b)/2
        candidates=[2.,u,x]; x=max(candidates,key=lambda v:float(self.npv(v))); v=float(self.npv(x))
        return (x,v) if positive_only or v>0 else (0.,0.)
    def flows(self,x):
        p=self.p;t=np.arange(p.years);g=x*self.solar[None,:,:]*(1-p.degradation)**t[:,None,None];a=np.minimum(self.d,g);s=g-a
        g,a,s=[v.sum(axis=2).mean(axis=1) for v in (g,a,s)]; f=p.buy*a+p.sell*s-p.opex*g
        return dict(generation=g,self_use=a,export=s,grid=p.consumption-a,fcf=f)
    def direct_npv(self,x):
        if x==0:return 0.
        p=self.p;f=self.flows(x)['fcf'];return float(-p.fixed-p.variable*x+self.subsidy(x)/(1+p.rate)**p.subsidy_delay+np.sum(f/(1+p.rate)**np.arange(1,p.years+1)))
    def annual_npv(self,x):
        p=self.p;x=np.asarray(x,float);z=self.solar.sum(axis=1)[None,:]*(1-p.degradation)**np.arange(p.years)[:,None];g=x[...,None,None]*z;a=np.minimum(p.consumption,g);f=(p.sell-p.opex)*g+(p.buy-p.sell)*a
        pv=(f.mean(axis=-1)/(1+p.rate)**np.arange(1,p.years+1)).sum(axis=-1);return np.where(x==0,0,-p.fixed-p.variable*x+self.subsidy(x)/(1+p.rate)**p.subsidy_delay+pv)
    def critical_buy(self):
        """Minimum avoided tariff for any profitable positive installation in supported domain."""
        if self.p.upper<2:return None
        # Only buy price changes, so reuse sorted breakpoints and solve monotone envelope.
        old=self.p; lo=old.sell;hi=max(old.buy,lo+.01)
        def val(v):
            self.p=replace(old,buy=v);return self.optimize(positive_only=True)[1]
        try:
            if val(lo)>=0:return lo
            while val(hi)<0 and hi<10:hi*=2
            if val(hi)<0:return None
            for _ in range(45):
                mid=(lo+hi)/2
                if val(mid)>0:hi=mid
                else:lo=mid
            return (lo+hi)/2
        finally:self.p=old
