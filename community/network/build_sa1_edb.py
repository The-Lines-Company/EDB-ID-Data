import geopandas as gpd, pandas as pd, numpy as np, warnings, time; warnings.filterwarnings("ignore")
t=time.time()
import sys, os
# Usage (from the nz-edb-comparison root): python community/network/build_sa1_edb.py
# Assigns each 2023 SA1 to the EDB covering most of its area, using ENA network boundaries (CC BY-ND 4.0, published with ENA's agreement).
ID="."
ENA_MAP={"Westpower Ltd":"Westpower","Marlborough Lines Ltd":"Marlborough Lines","Scanpower Ltd":"Scanpower","WEL Networks":"WEL Networks","Northpower":"Northpower","Firstlight Network":"Firstlight Network","EA Networks":"EA Networks","CentraLines Ltd":"Centralines","Network Tasman Ltd":"Network Tasman","Powerco":"Powerco","Electra":"Electra","Counties Energy":"Counties Energy","Waipa Networks Ltd":"Waipa Networks","Vector":"Vector Lines","Alpine Energy Limited":"Alpine Energy","Unison Networks Ltd":"Unison Networks","The Power Company Ltd (managed by PowerNet)":"The Power Company","OtagoNet (managed by PowerNet)":"OtagoNet","Aurora Energy":"Aurora Energy","Top Energy":"Top Energy","The Lines Company":"The Lines Company","Wellington Electricity":"Wellington Electricity","Buller Electricity":"Buller Electricity","Orion New Zealand Ltd":"Orion NZ","Stewart Island Electrical Supply Authority":"SIESA (not in ID)","Electricity Invercargill Ltd (managed by PowerNet)":"Electricity Invercargill","Nelson Electricity Ltd":"Nelson Electricity","MainPower NZ Ltd":"MainPower NZ","Network Waitaki Ltd":"Network Waitaki","Horizon Networks":"Horizon Networks"}
ena=gpd.read_file(f"{ID}/geospatial/ena/ena_network_boundaries.geojson")
assert set(ena.Name)<=set(ENA_MAP), set(ena.Name)-set(ENA_MAP)
ena["edb"]=ena.Name.map(ENA_MAP); ena["geometry"]=ena.make_valid()
ena=ena.dissolve("edb").reset_index()[["edb","geometry"]]
sa1=gpd.read_file(f"{ID}/community/census2023/sa1_2023_generalised.gpkg")
print(sa1.columns.tolist(), len(sa1), sa1.crs)
code=[c for c in sa1.columns if c.upper().startswith("SA12023_V1_00") and "NAME" not in c.upper()][0]
sa1=sa1.rename(columns={code:"sa1"})[["sa1","geometry"]]
sa1["geometry"]=sa1.make_valid()
sa1["sa1_km2"]=sa1.area/1e6
ov=gpd.overlay(sa1,ena,how="intersection",keep_geom_type=True)
ov["km2"]=ov.area/1e6
ov=ov.groupby(["sa1","edb"],as_index=False).km2.sum()
ov=ov[ov.km2>0]
tot=ov.groupby("sa1").km2.transform("sum")
ov["share"]=ov.km2/tot
ov=ov.sort_values(["sa1","share"],ascending=[True,False])
print("overlay done",round(time.time()-t))
prim=ov.groupby("sa1").head(1).rename(columns={"edb":"edb","share":"primary_share"})
n_edb=ov.groupby("sa1").edb.nunique().rename("n_edbs")
cov=ov.groupby("sa1").km2.sum().rename("covered_km2")
c=sa1.drop(columns="geometry").merge(prim[["sa1","edb","primary_share"]],on="sa1",how="left").merge(n_edb,on="sa1",how="left").merge(cov,on="sa1",how="left")
c["n_edbs"]=c.n_edbs.fillna(0).astype(int); c["covered_share"]=(c.covered_km2/c.sa1_km2).clip(upper=1)
def flag(r):
    if r.n_edbs==0: return "outside_all"
    if r.primary_share<0.95: return "split"
    if r.covered_share<0.5: return "mostly_outside"
    return "clean"
c["flag"]=c.apply(flag,axis=1)
# census counts
dw=pd.read_parquet(f"{ID}/community/census2023/dwellings_sa1.parquet")
hh=pd.read_parquet(f"{ID}/community/census2023/households_sa1.parquet")
ip=pd.read_parquet(f"{ID}/community/census2023/individuals_sa1_part1.parquet")
def num(s): return pd.to_numeric(s,errors="coerce")
cen=pd.DataFrame({"sa1":dw.SA12023_V1_00,"landwater":dw.LANDWATER_NAME,"dwellings":num(dw.VAR_3_59),"occupied":num(dw.VAR_3_54),"unoccupied":num(dw.VAR_3_55),"residents_away":num(dw.VAR_3_56),"empty":num(dw.VAR_3_57)})
cen=cen.merge(pd.DataFrame({"sa1":hh.SA12023_V1_00,"households":num(hh.VAR_4_3)}),on="sa1").merge(pd.DataFrame({"sa1":ip.SA12023_V1_00,"population":num(ip.VAR_1_3)}),on="sa1")
print("negative codes:",{k:sorted(cen[k][cen[k]<0].unique().tolist()) for k in ["dwellings","occupied","unoccupied","households","population"]})
c["sa1"]=c.sa1.astype(str); cen["sa1"]=cen.sa1.astype(str)
c=c.merge(cen,on="sa1",how="left")
for k in ["occupied","unoccupied","residents_away","empty"]:
    c[k]=c[k].where(c[k]>=0)  # -999 = suppressed for confidentiality
out=c[["sa1","landwater","edb","flag","primary_share","n_edbs","covered_share","sa1_km2","population","households","dwellings","occupied","unoccupied","residents_away","empty"]]
out.round(4).to_csv("community/network/sa1_2023_to_edb.csv",index=False)
ov[["sa1","edb","km2","share"]].round(4).to_csv("community/network/sa1_2023_edb_shares.csv",index=False)
a=out[out.edb.notna()]
g=a.groupby("edb").agg(sa1s=("sa1","count"),population=("population","sum"),households=("households","sum"),dwellings=("dwellings","sum"),occupied=("occupied","sum"),unoccupied=("unoccupied","sum"))
g["split_dwellings"]=a[a.flag=="split"].groupby("edb").dwellings.sum()
g=g.fillna({"split_dwellings":0})
g["unoccupied_pct"]=(100*g.unoccupied/g.dwellings).round(1); g["split_pct"]=(100*g.split_dwellings/g.dwellings).round(1)
g.sort_values("dwellings",ascending=False).to_csv("community/network/edb_census2023_summary.csv")
print("done",round(time.time()-t))
