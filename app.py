"""Streamlit front end. Run: python -m streamlit run app.py"""
import os,json
from pathlib import Path
from dataclasses import replace
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from data_processing import FILES,locate,solar_profiles,demand_profiles,tariffs,financial_inputs,fetch_pvgis
from model import Inputs,Model

st.set_page_config(page_title='SolarInvest CH',page_icon='☀️',layout='wide')
st.markdown('''<style>.block-container{max-width:1250px;padding-top:2.2rem;} [data-testid="stMetric"]{border:1px solid #cbd5d1;border-radius:10px;padding:12px;} </style>''',unsafe_allow_html=True)
st.title('SolarInvest CH')
st.caption('Rooftop photovoltaic investment • Swiss independent restaurants • Financial decision support')
@st.cache_data
def load_all(folder):
    p=locate(folder);raw=json.loads((p/FILES['pv']).read_text());w=demand_profiles(p/FILES['demand']);tar=tariffs(p/FILES['tariff']);pv,rf,date=financial_inputs(p);return raw,w,tar,pv,rf,date
@st.cache_data
def get_solar(raw,offset): return solar_profiles(raw,offset)
@st.cache_resource
def make_model(y,w,p): return Model(y,w,p)

def money(v):return f'CHF {v:,.0f}'
def num(v):return f'{v:,.0f}'
root=st.sidebar.text_input('Folder with original datasets',value=os.environ.get('SOLARINVEST_DATA',str(Path(__file__).parent/'data')))
try:
    raw,profiles,tar,pv,rf,rate_date=load_all(root)
except FileNotFoundError:
    # Session-only uploads: no need to publish source data on GitHub.
    from tempfile import TemporaryDirectory
    from hashlib import sha256
    st.info('Original datasets are not present on the server. Upload the five files below to start the model. They are not committed to GitHub.')
    uploads=st.file_uploader('Select all five original datasets', type=['csv','json'], accept_multiple_files=True, key='original_datasets')
    uploaded={f.name:f for f in uploads}
    missing=[name for name in FILES.values() if name not in uploaded]
    if missing:
        st.write('Still required:')
        for name in missing: st.code(name,language=None)
        st.stop()
    payload={name:uploaded[name].getvalue() for name in FILES.values()}
    signature=tuple((name,sha256(data).hexdigest()) for name,data in payload.items())
    try:
        if st.session_state.get('_source_signature')!=signature:
            with TemporaryDirectory() as tmp:
                folder=Path(tmp)
                for name,data in payload.items(): (folder/name).write_bytes(data)
                p=locate(folder)
                raw_data=json.loads((p/FILES['pv']).read_text())
                demand=demand_profiles(p/FILES['demand'])
                tariff_data=tariffs(p/FILES['tariff'])
                feed,rate,date=financial_inputs(p)
                st.session_state['_source_data']=(raw_data,demand,tariff_data,feed,rate,date)
                st.session_state['_source_signature']=signature
        raw,profiles,tar,pv,rf,rate_date=st.session_state['_source_data']
    except Exception as e:
        st.error(f'Cannot read uploaded datasets: {e}');st.stop()
    st.success('All five original datasets loaded successfully.')
except Exception as e:
    st.error(f'Cannot load original datasets: {e}');st.stop()
ref_w=profiles['1981-1990 – No retrofit'];base_y,base_years=get_solar(raw,1)
ref_rows=tar.index[(tar.gemeindeName=='Lausanne')&(tar.kategorieName=='C2')].tolist()
if not ref_rows: st.error('Lausanne C2 reference tariff missing.');st.stop()
reference=Inputs(buy=float(tar.loc[ref_rows[0],'price_proxy']),sell=round(pv,3),rate=rf+.042)
base=make_model(base_y,ref_w,reference);bx,bv=base.optimize()
st.sidebar.header('1 · Restaurant')
C=st.sidebar.number_input('Annual electricity consumption (kWh/year)',min_value=1.,max_value=99999.,value=60000.,step=1000.)
B=st.sidebar.number_input('Available upfront budget (CHF)',min_value=0.,max_value=1_000_000.,value=50000.,step=1000.)
R=st.sidebar.number_input('Usable roof area (m²)',min_value=0.,max_value=5000.,value=150.,step=5.)
profile=st.sidebar.selectbox('Demand profile (CESAR simulated)',list(profiles),index=list(profiles).index('1981-1990 – No retrofit'))
st.sidebar.header('2 · Local electricity tariffs')
ref_rows=tar.index[(tar.gemeindeName=='Lausanne')&(tar.kategorieName=='C2')].tolist();idx=ref_rows[0] if ref_rows else 0
selected=st.sidebar.selectbox('ElCom 2027 reference tariff',options=list(tar.index),index=idx,format_func=lambda i:tar.loc[i,'label'])
row=tar.loc[selected];proxy=float(row.price_proxy)
st.sidebar.caption('ElCom category is an indicative proxy, not necessarily the avoidable tariff on your bill.')
buy=st.sidebar.number_input('Avoidable purchase price (CHF/kWh)',min_value=0.,max_value=2.,value=proxy,step=.01,format='%.5f',key=f'buy_{selected}')
sell=st.sidebar.number_input('Export price scenario (CHF/kWh)',min_value=0.,max_value=2.,value=round(pv,3),step=.01,format='%.5f')
st.sidebar.caption('Default: volume-weighted Q1–Q3 2026 market benchmark, rounded; not a guaranteed 2027 tariff.')
st.sidebar.header('3 · Financial assumptions')
rate=st.sidebar.slider('Nominal discount rate (%)',0.,20.,float(round((rf+.042)*100,3)),.025,format='%.3f')/100
new=st.sidebar.selectbox('Commissioning date / subsidy schedule',['From 1 April 2027','Before 1 April 2027'])=='From 1 April 2027'
eligible=st.sidebar.checkbox('Assume federal subsidy eligibility',value=True)
with st.sidebar.expander('Advanced parameters'):
    density=st.number_input('Installable density (kWp/m²)',min_value=.01,max_value=.5,value=.2,step=.01)
    opex=st.number_input('Operating cost (CHF/kWh produced)',min_value=0.,max_value=.5,value=.03,step=.005,format='%.3f')
    years=st.slider('Investment horizon (years)',1,40,25)
    deg=st.slider('Annual degradation (%)',0.,3.,.5,.1)/100
    fixed=st.number_input('Fixed installation cost (CHF)',min_value=0.,value=5278.,step=100.)
    variable=st.number_input('Variable installation cost (CHF/kWp)',min_value=1.,value=1628.,step=50.)
    delay=st.number_input('Subsidy payment delay (years)',min_value=0.,max_value=5.,value=1.,step=.5)
    yield_scale=st.slider('PVGIS yield multiplier',.25,1.25,1.,.01)
    offset=st.selectbox('CESAR alignment hypothesis (fixed UTC offset)',[0,1,2],index=1)

with st.expander('4 · Solar location and data',expanded=False):
    st.write('Default: saved Lausanne PVGIS profile. For another site, load a PVGIS hourly JSON with full calendar years and PV power, or request a new series by coordinates.')
    mode=st.radio('PVGIS source',['Saved Lausanne profile','Upload PVGIS JSON','Fetch PVGIS by coordinates'],horizontal=True)
    solar_raw=raw
    if mode=='Upload PVGIS JSON':
        up=st.file_uploader('PVGIS hourly JSON',type=['json'])
        if up is None:st.info('Upload a complete PVGIS series to continue.');st.stop()
        try:solar_raw=json.load(up)
        except Exception as e:st.error(f'Invalid JSON: {e}');st.stop()
    elif mode=='Fetch PVGIS by coordinates':
        c1,c2,c3,c4=st.columns(4)
        lat=c1.number_input('Latitude',45.8,48.,46.52,format='%.4f');lon=c2.number_input('Longitude',5.8,10.6,6.63,format='%.4f');slope=c3.number_input('Slope (°)',0,90,30);aspect=c4.number_input('Azimuth (°; 0 = south)',-180,180,0);mount=st.selectbox('Mounting',['free','building'])
        params=(lat,lon,slope,aspect,mount)
        if st.button('Request PVGIS profile'):
            try:
                with st.spinner('Retrieving historical PVGIS series…'):st.session_state['pv_result']=(params,fetch_pvgis(*params))
            except Exception as e:st.error(f'PVGIS request failed: {e}. Use the upload option or saved profile.')
        if 'pv_result' not in st.session_state or st.session_state['pv_result'][0]!=params:st.info('Request a profile for these coordinates.');st.stop()
        solar_raw=st.session_state['pv_result'][1]
        st.download_button('Save retrieved JSON',json.dumps(solar_raw),'pvgis_hourly.json','application/json')
    st.json(solar_raw.get('inputs',{}),expanded=False)
if mode=='Saved Lausanne profile' and row.gemeindeName!='Lausanne': st.warning('Selected electricity tariff is outside Lausanne but the solar profile is still Lausanne. Change the solar source for a location-specific estimate.')
try:
    y,solar_years=get_solar(solar_raw,offset)
    p=Inputs(C,B,R,density,buy,sell,rate,opex,years,deg,fixed,variable,new,eligible,delay,yield_scale)
    m=make_model(y,profiles[profile],p);x,v=m.optimize();free_x,free_v=m.optimize(75);flow=m.flows(x)
except Exception as e:st.error(f'Cannot calculate: {e}');st.stop()
st.caption(f'PVGIS years: {solar_years} • Mean year-one yield: {y.sum(axis=1).mean()*yield_scale:,.0f} kWh/kWp • CESAR profile: {profile}')
if x>0:st.success('Model decision: INVEST — a feasible positive installation creates estimated financial value.')
elif p.upper<2:st.warning('Model decision: DO NOT INVEST — no positive installation is feasible within the model (minimum 2 kWp).')
else:st.warning('Model decision: DO NOT INVEST — no feasible positive size has a strictly positive estimated NPV.')
cols=st.columns(4);cols[0].metric('Optimal capacity',f'{x:.2f} kWp',f'{x-bx:+.2f} vs baseline');cols[1].metric('Maximum NPV',money(v),money(v-bv));cols[2].metric('Gross upfront CAPEX',money(p.fixed+p.variable*x if x else 0));cols[3].metric('Federal subsidy (nominal)',money(m.subsidy(x)))
cols=st.columns(4);cols[0].metric('Year 1 generation',num(flow['generation'][0])+' kWh');cols[1].metric('Self-consumption',f"{flow['self_use'][0]/flow['generation'][0]*100:.1f}%" if x else '—');cols[2].metric('Demand covered',f"{flow['self_use'][0]/C*100:.1f}%");cols[3].metric('Year 1 operating cash flow',money(flow['fcf'][0]))
tabs=st.tabs(['Optimal capacity','Energy & cash flows','Compare scenarios','Sensitivity & methods','Sources & limits'])
with tabs[0]:
    st.subheader('NPV as a function of installed capacity')
    xx=np.linspace(2,75,350);fig=go.Figure();fig.add_scatter(x=xx,y=m.npv(xx),name='Hourly model',line=dict(color='#007C78',width=3));fig.add_scatter(x=xx,y=m.annual_npv(xx),name='Annual approximation',line=dict(color='#8495aa',dash='dash'));fig.add_scatter(x=[0],y=[0],mode='markers',name='No investment');fig.add_scatter(x=[x],y=[v],mode='markers',marker=dict(size=12,color='#dc9d39'),name='Feasible optimum');fig.add_scatter(x=[free_x],y=[free_v],mode='markers',name='Optimum without roof/budget limits',marker=dict(size=9,color='#007C78'))
    if p.upper<75:fig.add_vrect(x0=max(2,p.upper),x1=75,fillcolor='gray',opacity=.12,line_width=0,annotation_text='Outside feasible positive domain')
    fig.update_layout(xaxis_title='Installed capacity (kWp)',yaxis_title='NPV (CHF)',legend=dict(orientation='h',y=-.22),height=470,margin=dict(t=15,b=65));st.plotly_chart(fig,use_container_width=True)
    st.write(f'Roof limit: {density*R:.2f} kWp · Budget limit: {max(0,(B-fixed)/variable):.2f} kWp · Model limit: 75 kWp.')
    st.caption('Positive capacities below 2 kWp are excluded; 0 is evaluated separately. All estimates are nominal and pre-tax.')
with tabs[1]:
    st.subheader('Year-one electricity balance')
    fig=go.Figure();fig.add_bar(x=['Solar generation','Restaurant demand'],y=[flow['self_use'][0]]*2,name='Self-consumed',marker_color='#007C78');fig.add_bar(x=['Solar generation','Restaurant demand'],y=[flow['export'][0],0],name='Exported',marker_color='#dc9d39');fig.add_bar(x=['Solar generation','Restaurant demand'],y=[0,flow['grid'][0]],name='Grid purchases',marker_color='#8495aa');fig.update_layout(barmode='stack',yaxis_title='kWh/year',height=350);st.plotly_chart(fig,use_container_width=True)
    df=pd.DataFrame({'Year':np.arange(1,years+1),'Generation (kWh)':flow['generation'],'Self-consumed (kWh)':flow['self_use'],'Export (kWh)':flow['export'],'Operating cash flow (CHF)':flow['fcf']});df['PV of operating flow (CHF)']=df['Operating cash flow (CHF)']/(1+rate)**df.Year
    st.line_chart(df.set_index('Year')[['Operating cash flow (CHF)','PV of operating flow (CHF)']]);st.dataframe(df.round(2),hide_index=True);st.download_button('Download annual cash flows',df.to_csv(index=False),'solar_cash_flows.csv','text/csv')
with tabs[2]:
    st.subheader('Reference case vs current inputs')
    comparison=pd.DataFrame({'Metric':['Annual demand (kWh)','Budget (CHF)','Roof (m²)','Buy price (CHF/kWh)','Sell price (CHF/kWh)','Discount rate (%)','Optimal capacity (kWp)','Maximum NPV (CHF)'], 'Lausanne reference':[reference.consumption,reference.budget,reference.roof,reference.buy,reference.sell,reference.rate*100,bx,bv],'Current scenario':[C,B,R,buy,sell,rate*100,x,v]});st.dataframe(comparison.round(5),hide_index=True,use_container_width=True)
    st.caption('Change any sidebar input to calculate the alternative immediately. The Lausanne reference is recalculated from the saved data, not hard-coded.')
    st.bar_chart(pd.DataFrame({'Scenario':['Reference','Current'],'NPV (CHF)':[bv,v]}).set_index('Scenario'))
with tabs[3]:
    st.subheader('Sensitivity to electricity purchase price')
    from copy import copy
    threshold=copy(m).critical_buy();st.metric('Break-even avoided price',f'{threshold*100:.2f} ct./kWh' if threshold is not None else 'Not available')
    st.caption('Reoptimises capacity at each price; search restricted to buy price ≥ export price. If profitability already holds at the lower bound, the true threshold may be lower.')
    pp=np.linspace(sell,max(sell+.01,buy*1.35,.35),35);values=[]
    # Reuse breakpoints for prices; local model avoids mutation of a cached instance.
    from copy import copy
    local=copy(m)
    for price in pp:local.p=replace(p,buy=float(price));values.append(local.optimize()[1])
    st.line_chart(pd.DataFrame({'Avoidable price (CHF/kWh)':pp,'Maximum NPV (CHF)':values}).set_index('Avoidable price (CHF/kWh)'))
    annual=float(m.annual_npv(x));st.write(f'At the selected capacity, the annual approximation yields {money(annual)} vs {money(v)} with hourly matching.')
    st.latex(r'\sum_h \min(D_h,G_h)\leq\min(\sum_hD_h,\sum_hG_h)')
    st.latex(r'NPV(x)=-I(x)+\frac{SUB(x)}{(1+r)^\tau}+\sum_{t=1}^T\frac{\overline{F}_t(x)}{(1+r)^t}')
    st.write('The hourly objective is concave on the positive feasible interval if prices are capacity-independent and buy ≥ sell. Sorted breakpoints evaluate the exact piecewise-affine objective; slope bisection searches the optimum, then compares with zero.')
    # independent direct computation
    st.write(f'Cross-check at the selected capacity: direct cash-flow NPV = {money(m.direct_npv(x))}; absolute difference = {abs(m.direct_npv(x)-v):.8f} CHF.')
with tabs[4]:
    st.markdown(f'''**Data and assumptions**\n\n- ElCom 2027 standard product, {row.label}; energy + network + taxes + surcharge, excluding meter charges. This may still include non-avoidable charges.\n- PVGIS historical modelled estimates, not measured production. Fixed UTC offset, cyclic year boundary; local leap day excluded.\n- CESAR (JASM, 2020): simulated profile scaled to annual consumption. Time zone and redistribution rights unconfirmed.\n- SFOE market data: Q1–Q3 2026 weighted mean {pv:.8f} CHF/kWh (rounded to 0.068 by default). Contract price can override. The exact 2027 quarter-hour remuneration regime and capacity-dependent floors are not modelled.\n- BNS 10-year rate {rf*100:.3f}% ({rate_date}); Damodaran July 2026 ERP 4.20%, assumed beta 1. Not a restaurant-specific WACC.\n- CAPEX: Bloch et al. (2026), p. 17; 2–75 kWp, pre-tax.\n- Subsidies: provisional November 2026 OEneR amendment, new rates for commissioning from April 2027; no local bonuses. Verify eligibility, definitive law and payment timing.\n- Degradation 0.5%: Jordan & Kurtz (2013); OPEX 0.03 CHF/kWh: benchmark including inverter provision (Stickelberger & Bucher, 2022).\n\n**Limitations:** no battery, no taxes, no financing structure, constant nominal tariffs/costs, zero terminal value, estimated roof density, continuous capacity rather than whole panels. Confirm site conditions, quote and bill before investment. See SOURCES.md for links and provenance.''')
