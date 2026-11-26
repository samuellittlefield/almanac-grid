import sys, json, pandas as pd
df = pd.read_excel(sys.argv[1], sheet_name="03. Complete Queue Data", header=1)
for c in ['mw_1','mw_2','mw_3']: df[c]=pd.to_numeric(df[c],errors='coerce').fillna(0)
df['mw']=df.mw_1+df.mw_2+df.mw_3
a=df[(df.q_status=='active')&(df.state.isin(['AZ','NV','NM','UT']))].copy()
def solar(r): return sum(m for t,m in [(r.type_1,r.mw_1),(r.type_2,r.mw_2),(r.type_3,r.mw_3)] if t=='Solar')
a['solar']=a.apply(solar,axis=1)
a['ia']=a.mw.where(a.IA_phase_clean=='IA Executed',0)
g=a.groupby('entity').agg(gw=('mw','sum'),ia=('ia','sum'),solar=('solar','sum'),n=('mw','size'))
g[['gw','ia','solar']]=(g[['gw','ia','solar']]/1000).round(1)
byst=a.pivot_table(index='entity',columns='state',values='mw',aggfunc='sum').fillna(0).div(1000).round(1)
out={e:{**g.loc[e].to_dict(),'states':{k:v for k,v in byst.loc[e].to_dict().items() if v>0}} for e in g.index}
json.dump(out,open(sys.argv[2],'w'),indent=1); print(g.sort_values('gw',ascending=False)); print(g.sum())
