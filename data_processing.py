"""Read original data without silently imputing observations."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import requests

FILES = {'pv':'Dataset 2.json','demand':'commercial_hour_profile_EMPA.csv','tariff':'Rohdaten-Tarife-Standard-Produkt 2027.csv','feed':'ogd60_rmp_quartalspreise.csv','snb':'snb-data-SNB1A@SNB.NSS.KZS.EID-fr-selection-20261127_0831.csv'}

def locate(root):
    p=Path(root).expanduser(); missing=[v for v in FILES.values() if not (p/v).is_file()]
    if missing: raise FileNotFoundError('Missing original files: '+', '.join(missing))
    return p

def solar_profiles(raw, offset=1):
    """UTC fixed offset; cyclic year-boundary convention. Drop local Feb 29.
    Treat satellite timestamp minute as belonging to its labelled hour.
    """
    frame=pd.DataFrame(raw['outputs']['hourly']); ts=pd.to_datetime(frame.time,format='%Y%m%d:%H%M',errors='raise')
    power=pd.to_numeric(frame.P,errors='raise').to_numpy(float)
    if not np.isfinite(power).all() or (power<0).any() or ts.duplicated().any(): raise ValueError('Invalid PVGIS observations')
    peak=float(raw['inputs']['pv_module']['peak_power']);
    if peak<=0: raise ValueError('PVGIS peak power must be positive')
    out=[]; years=[]
    for yr in sorted(ts.dt.year.unique()):
        mask=ts.dt.year==yr; t=pd.DatetimeIndex(ts[mask]); expected=pd.date_range(f'{yr}-01-01',f'{yr}-12-31 23:00',freq='h')
        if not t.floor('h').equals(expected): raise ValueError(f'Incomplete or unordered PVGIS year {yr}')
        # Roll within each complete year; wrap night boundary to avoid losing observations.
        v=np.roll(power[mask]/1000/peak,int(offset)); keep=~((expected.month==2)&(expected.day==29))
        out.append(v[keep]);years.append(int(yr))
    if not out: raise ValueError('No PVGIS years')
    return np.asarray(out),years

def demand_profiles(path):
    df=pd.read_csv(path); df.columns=df.columns.str.strip();df=df[df.Building_type=='Restaurants']
    out={}
    expected=pd.date_range('2001-01-01',periods=8760,freq='h'); keys=expected.strftime('%m/%d')+' '+(expected.hour+1).astype(str).str.zfill(2)+':00:00'
    for (period,retro),g in df.groupby(['Construction_period','retrofit_scenario']):
        dates=g['Date/Time'].str.strip().str.replace(r'\s+',' ',regex=True)
        if dates.duplicated().any(): raise ValueError('Duplicate CESAR hours')
        v=g.set_index(dates)['Electricity demand [J](Hourly)'].reindex(keys).to_numpy(float)
        if len(g)!=8760 or not np.isfinite(v).all() or (v<0).any() or v.sum()<=0: raise ValueError('Invalid CESAR profile')
        out[f'{period} – {retro}']=v/v.sum()
    return out

def tariffs(path):
    df=pd.read_csv(path);df=df[df.kategorieName.isin(['C1','C2','C3'])].copy()
    cols=['energie','abgaben','netznutzung','netzzuschlag'];df['price_proxy']=df[cols].sum(axis=1,min_count=4)/100
    df['label']=df.gemeindeName+' ('+df.kanton+') | '+df.netzbetreiber+' | '+df.kategorieName
    return df.dropna(subset=['price_proxy']).reset_index(drop=True)

def financial_inputs(root):
    f=pd.read_csv(root/FILES['feed']); q=f[f.Year==2026]; pv=np.average(q.Price_pv_CHF_MWh,weights=q.Volume_pv_MWh)/1000
    s=pd.read_csv(root/FILES['snb'],sep=';',skiprows=3); s=s[(s.LAUFZEIT=='J10M0')&(s.frequency=='P1D_L')].copy();s['Value']=pd.to_numeric(s.Value,errors='coerce');s=s.dropna(subset=['Value']).sort_values('Date'); last=s.iloc[-1]
    return float(pv),float(last.Value)/100,str(last.Date)

def fetch_pvgis(lat,lon,slope,aspect,mount='free'):
    params=dict(lat=lat,lon=lon,startyear=2019,endyear=2023,raddatabase='PVGIS-SARAH3',pvcalculation=1,peakpower=1,loss=14,angle=slope,aspect=aspect,pvtechchoice='crystSi',mountingplace=mount,outputformat='json')
    response=requests.get('https://re.jrc.ec.europa.eu/api/v5_3/seriescalc',params=params,timeout=90);response.raise_for_status();return response.json()
