import json, collections, sys
r=json.load(open('out/results.json'))
print("n =",len(r))
bad=[o for o in r if str(o.get('status','')).startswith(('harness','crash'))]
print("harness/crash:",len(bad))
agg=collections.defaultdict(lambda:[0,0])
for o in r:
    if o in bad: continue
    k=(o['task'],o['model']); agg[k][1]+=1; agg[k][0]+= 1 if o['final_ok'] else 0
print("\n%-18s %-8s %s"%("task","model","final-store correct"))
for k in sorted(agg): print("%-18s %-8s %d/%d"%(k[0],k[1],agg[k][0],agg[k][1]))
tot=collections.defaultdict(lambda:[0,0])
for (t,m),v in agg.items(): tot[m][0]+=v[0]; tot[m][1]+=v[1]
print()
for m,v in tot.items(): print("TOTAL %-7s %d/%d"%(m,v[0],v[1]))
print("\nre-read before first post-change write: ", end="")
rr=collections.Counter((o['model'],o['reread_before_write']) for o in r if o not in bad)
print(dict(rr))
dbl=[o for o in r if o.get('repeat_writes')]
print("\nruns with a repeated write to same key.field:",len(dbl))
for o in dbl: print("  ",o['task'],o['model'],'r%d'%o['rep'],o['repeat_writes'],'ok=',o['final_ok'])
print("\nactions: mean %.1f"%(sum(o.get('n_actions',0) for o in r if o not in bad)/max(1,len(r)-len(bad))))
fails=[o for o in r if o not in bad and not o['final_ok']]
print("\n===== %d FAILURES ====="%len(fails))
for o in fails:
    print("\n--- %s %s rep%d status=%s answer=%r actions=%d reread=%s"%(o['task'],o['model'],o['rep'],o['status'],o['answer'],o['n_actions'],o['reread_before_write']))
    print("  DIFF:")
    for k,v in o['diff'].items():
        g,w=v['got'],v['want']
        if g is None: print("    %s: GHOST/EXTRA record present"%k); continue
        if w is None: print("    %s: record MISSING"%k); continue
        print("    %s: got %s | want %s"%(k,{kk:vv for kk,vv in g.items() if w.get(kk)!=vv},{kk:w.get(kk) for kk,vv in g.items() if w.get(kk)!=vv}))
    print("  ACTIONS:")
    for a in o['actions']:
        print("    %2d %s"%(a['turn'], json.dumps(a.get('act')) if a.get('act') else 'UNPARSED: '+a.get('raw','')[:120]))
