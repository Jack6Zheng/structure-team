import csv,glob,json,sys
W=__file__.replace('\\','/').rsplit('/',1)[0]+'/'; D='D:/AI/資料庫/火箭競賽/系統工程組/落點蒙地卡羅1萬組_20261225/'; out={'min0':'1.892'}; O=sys.argv[1] if len(sys.argv)>1 else None
C={r['case']:r for r in csv.DictReader(open(W+'cases.csv',encoding='utf-8'))}; gv=[float(r['ground_v_mps']) for r in C.values()]
allv=[]
for t,p in(('heavy',D+'落點全部.csv'),('light',D+'最輕27.15kg/落點全部.csv')):
    rows=list(csv.DictReader(open(p,encoding='utf-8-sig'))); lay={r['id']:r for r in rows if r['wind_set']=='layer'}
    n={r['id']:r for f in glob.glob(f'{W}mc_{t}_*.csv') for r in csv.DictReader(open(f,encoding='utf-8')) if r.get('ground_v_mps')}
    want={x.strip() for f in glob.glob(f'{W}ids_{t}_*.txt') for x in open(f) if x.strip()}
    de=[abs(float(n[i]['edge_m'])-float(lay[i]['edge_m'])) for i in n]; un=[abs(float(r['edge_m'])) for i,r in lay.items() if i not in n]
    m=[n.get(i,r) for i,r in lay.items()]; o=[r for r in m if r['in_zone']=='false']; e=sorted(-float(r['edge_m']) for r in o)
    da=sum(float(n[i]['apogee_m'])-float(lay[i]['apogee_m']) for i in n)/len(n); low=sum(float(r['apogee_m'])+(0 if i in n else da)<3000 for i,r in zip(lay,m))/len(m)
    dv=sum(float(n[i]['ground_v_mps'])-float(lay[i]['ground_v_mps']) for i in n)/len(n); v=[float(r['ground_v_mps'])+(0 if r['id'] in n else dv) for r in m]
    f=[float(r['ground_v_mps'])+dv for r in rows if r['wind_set']=='flat']; allv+=v+f
    print(t,'跑完',len(n),'/',len(want),'邊距差最大',round(max(de),1),'未重跑者最近邊界',round(min(un),1),'高度差',round(da,1),'著水差',round(dv,2),'翻盤',sum(n[i]['in_zone']!=lay[i]['in_zone'] for i in n),'出界最大著水',max(float(r['ground_v_mps']) for r in o))
    out[t]=dict(n=len(o),pct=f'{len(o)/len(m):.2%}',med=round(e[len(e)//2]),far=round(e[-1]),west=sum(float(r['east_m'])<0 for r in o),low=f'{low:.1%}')
    if t=='heavy' and O:
        g=[n.get(r['id'],r) if r['wind_set']=='layer' else r for r in rows]
        with open(O+'/落點_28.5kg.csv','w',newline='',encoding='utf-8') as h: w=csv.DictWriter(h,rows[0].keys(),extrasaction='ignore'); w.writeheader(); w.writerows(g)
fl=[float(C[q]['flight_s'])-1.4 for q in C if q.startswith('east_')]; out['fl']=[f'{min(fl):.0f}',f'{max(fl):.0f}']; out['v']=[f'{min(allv):.1f}',f'{max(allv):.1f}']
print(out); json.dump(out,open(W+'mc_result.json','w',encoding='utf-8'),ensure_ascii=False)
