import os,json
from pathlib import Path
from dataclasses import replace
import numpy as np
import pytest
from data_processing import *
from model import *
@pytest.fixture(scope='module')
def source():
    root=locate(os.environ.get('SOLARINVEST_DATA',str(Path(__file__).parent/'data')));y,years=solar_profiles(json.loads((root/FILES['pv']).read_text()));w=demand_profiles(root/FILES['demand'])['1981-1990 – No retrofit'];return y,w,root
@pytest.fixture(scope='module')
def m(source):return Model(source[0],source[1],Inputs())
def test_reference(m):
    x,v=m.optimize();assert x==pytest.approx(27.4705159705);assert v==pytest.approx(56237.1809,abs=.02);assert m.direct_npv(x)==pytest.approx(v,abs=.0001)
def test_grid(m):
    x,v=m.optimize(75);grid=np.arange(2,75.001,.01);g=grid[np.argmax(m.npv(grid))];assert abs(g-x)<=.01;assert x==pytest.approx(36.08888,abs=.001)
def test_energy(m):
    x,v=m.optimize();f=m.flows(x);assert np.allclose(f['generation'],f['self_use']+f['export']);assert np.allclose(m.p.consumption,f['self_use']+f['grid']);assert m.annual_npv(x)>=v

def test_small_budget(source):assert Model(*source[:2],replace(Inputs(),budget=8000)).optimize()==(0.,0.)
def test_negative_profit(source):assert Model(*source[:2],replace(Inputs(),buy=.10)).optimize()==(0.,0.)
def test_invalid_price(source):
    with pytest.raises(ValueError):Model(*source[:2],replace(Inputs(),buy=.02))
def test_threshold(m):assert m.critical_buy()==pytest.approx(.128309,abs=.000001)
def test_data(source):
    y,w,p=source;assert y.shape==(5,8760);assert w.sum()==pytest.approx(1);pv,rf,date=financial_inputs(p);assert pv==pytest.approx(.068000929);assert rf==.00575;assert date=='2026-11-26'
def test_kink(m):assert m.slope(30,'left')>=m.slope(30,'right')
