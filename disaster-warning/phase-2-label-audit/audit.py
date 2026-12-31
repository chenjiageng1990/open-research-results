"""Audit frozen phase-1 candidate triggers against original catalog, not a new detector."""
import csv, datetime as dt, pathlib, sys
root=pathlib.Path(__file__).resolve().parent
def timestamp(s):
    value=dt.datetime.fromisoformat(s.replace('Z','+00:00'))
    return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)
with open(root.parent/'phase-1-illgraben/results/coverage.csv', newline='') as f:
    refs={r['event_id']:timestamp(r['event_utc']) for r in csv.DictReader(f)}
with open(sys.argv[1], newline='') as f:
    catalog=[(timestamp(r['start']),timestamp(r['stop']),r['confidence']) for r in csv.DictReader(f) if r['station']=='ILL18']
with open(root.parent/'phase-1-illgraben/results/per_case.csv', newline='') as f:
    records=[r for r in csv.DictReader(f) if r['scenario']=='ILL18_available_delay_0']
writer=csv.writer(sys.stdout,lineterminator='\n')
writer.writerow(['event_id','archive_reference_utc','phase1_lead_s','trigger_utc','initial_catalog_overlap','control_candidate_alert'])
fmt=lambda t:t.isoformat(timespec='milliseconds').replace('+00:00','Z')
for r in records:
    ref=refs[r['event_id']]
    lead=float(r['event_lead_s']) if r['event_lead_s'] else None
    trig=ref-dt.timedelta(seconds=lead) if lead is not None else None
    overlap='+'.join(c for s,e,c in catalog if trig is not None and s<=trig<=e) or 'none'
    writer.writerow([r['event_id'],fmt(ref),int(lead) if lead is not None else '',fmt(trig) if trig is not None else '',overlap,r['control_candidate_alert']])
