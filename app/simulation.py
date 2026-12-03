import numpy as np
from app.models import Scenario

MODEL_VERSION='synthetic-response-v1'
# Prior means: conversion propensity, saturation spend, eligible audience size.
PRIORS={'loyal':(.055,18000,90000),'new':(.028,24000,130000),'dormant':(.017,12000,60000)}
CHANNEL={'email':(.95,1.0),'search':(.82,1.15),'social':(.60,1.4)}

def simulate(s:Scenario):
    rng=np.random.default_rng(s.seed); n=s.draws
    p,sat,pop=PRIORS[s.audience]
    # Shared draws create paired worlds; this is parameter uncertainty, not identified causal lift.
    propensity=rng.beta(p*160,(1-p)*160,n)
    saturation=rng.lognormal(np.log(sat),.22,(3,n))
    order=list(CHANNEL)
    efficiency=np.array([CHANNEL[c][0] for c in order])[:,None]*rng.lognormal(0,.15,(3,n))
    aov=rng.lognormal(np.log(110),.18,n)
    fatigue_sensitivity=rng.uniform(.06,.16,n)*(1.5 if s.audience=='dormant' else 1)
    creative_effect=rng.normal(1.12,.06,n); story_effect=rng.normal(1.06,.04,n)
    journey_effect=rng.normal(1.05,.04,n)
    overlap=rng.uniform(.1,.3,n)
    def world(allocation,frequency,creative,journey):
        spend=np.array([allocation.model_dump()[c] for c in order])[:,None]
        reach=(1-np.exp(-spend/(saturation*np.array([CHANNEL[c][1] for c in order])[:,None])))
        fatigue=np.exp(-fatigue_sensitivity*max(0,frequency-3))
        touch=1-np.exp(-frequency/2)
        cr={'standard':1,'offer':creative_effect,'story':story_effect}[creative]
        jr=journey_effect if (journey=='email_first' and s.audience=='loyal') or (journey=='social_first' and s.audience=='new') else 1
        channel_p=np.clip(reach*efficiency*propensity*touch*fatigue*cr*jr,0,.95)
        union=1-np.prod(1-channel_p,axis=0)
        union=np.maximum(0,union-overlap*(channel_p.sum(axis=0)-channel_p.max(axis=0)))
        conversions=pop*union; revenue=conversions*aov; cost=float(spend.sum())
        return {'conversions':conversions,'revenue':revenue,'contribution':revenue-cost,'roas':revenue/cost}
    b=world(s.baseline,s.baseline_frequency,s.baseline_creative,s.baseline_journey)
    t=world(s.proposed,s.frequency,s.creative,s.journey)
    def stats(x): return {'mean':float(np.mean(x)),'p05':float(np.quantile(x,.05)),'p95':float(np.quantile(x,.95))}
    delta={k:t[k]-b[k] for k in b}
    return {'model_version':MODEL_VERSION,'currency':'USD','draws':n,'seed':s.seed,'baseline':{k:stats(v) for k,v in b.items()},'proposed':{k:stats(v) for k,v in t.items()},'delta':{k:stats(v) for k,v in delta.items()},'probability_positive_contribution':float(np.mean(delta['contribution']>0)), 'assumptions':['Synthetic, uncalibrated priors; not causal estimates from real data.','Paired Monte Carlo draws hold latent parameters fixed across worlds.','Diminishing returns, fatigue, approximate audience overlap and creative/journey multipliers are model assumptions.','Contribution is revenue minus media spend only; 90% model uncertainty interval is not a confidence interval.']}
