"""Local evidence index. Rebuildable from immutable reports and collector registries."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import hashlib
import json
import math
from pathlib import Path
import sqlite3
from statistics import median

from .decode import valid
from .indicator_store import ROOT, Registry
from .store import STATE, dumps

DB = STATE/'knowledge.sqlite'
SCHEMA = """
CREATE TABLE IF NOT EXISTS records (
    cohort TEXT NOT NULL, mint TEXT NOT NULL, kind TEXT NOT NULL,
    age INTEGER NOT NULL, horizon INTEGER NOT NULL, mode TEXT NOT NULL, version TEXT NOT NULL,
    source TEXT NOT NULL, digest TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY(cohort,mint,kind,age,horizon,mode,version,source,digest)
);
CREATE INDEX IF NOT EXISTS records_mint ON records(mint);
CREATE INDEX IF NOT EXISTS records_analysis ON records(cohort,kind,age,horizon,mode,version);
"""


def connect(path=DB, *, readonly=False):
    if not readonly:
        path.parent.mkdir(parents=True,exist_ok=True)
    db = sqlite3.connect(path.resolve().as_uri()+('?mode=ro' if readonly else ''),uri=True)
    db.row_factory = sqlite3.Row
    if not readonly:
        db.executescript(SCHEMA)
    return db


class IndexStorageCap(ValueError):
    pass


def limit_storage(db, maximum):
    page_size = db.execute('PRAGMA page_size').fetchone()[0]
    actual = db.execute(f'PRAGMA max_page_count={maximum // page_size}').fetchone()[0]
    if actual * page_size > maximum:
        raise IndexStorageCap('Knowledge index already exceeds the registered main database cap')


def insert(db, cohort, mint, kind, payload, source, *, age=-1, horizon=-1, mode='evidence', version='1'):
    raw = dumps(payload)
    digest = hashlib.sha256(raw.encode()).hexdigest()
    if db.execute('''SELECT 1 FROM records WHERE cohort=? AND mint=? AND kind=?
                     AND age=? AND horizon=? AND mode=? AND version=? AND digest=? LIMIT 1''',
                  (cohort,mint,kind,age,horizon,mode,version,digest)).fetchone():
        return
    db.execute('INSERT OR IGNORE INTO records VALUES(?,?,?,?,?,?,?,?,?,?)',
               (cohort,mint,kind,age,horizon,mode,version,source,digest,raw))


def resolve_evidence_path(raw_path):
    path = Path(raw_path)
    if path.is_file():
        return path
    for candidate in (STATE.parent / path.parent.name / path.name,
                      STATE / path.parent.name / path.name,
                      STATE / path.name):
        if candidate.is_file():
            return candidate
    return path


def read_archive(directory, name):
    path = directory/name
    return json.loads(path.read_bytes()),str(path.resolve())


def archived_pilot(db, directory):
    """Index the frozen pilot exports without resolving any external receipt paths."""
    audit,source = read_archive(directory, 'pilot-audit.json')
    cohort = 'pilot-100-frozen'
    for row in audit['tokens']:
        insert(db,cohort,row['mint'],'identity',row,source)
    metrics,source = read_archive(directory, 'pilot-exploratory-metrics.json')
    for row in metrics['tokens']:
        mint = row['mint']
        insert(db,cohort,mint,'features',row,source,age=120,mode='retrospective',version='pilot-opening-v1')
    reconstructed,source = read_archive(directory, 'pilot-reconstructed-outcomes.json')
    for row in reconstructed['tokens']:
        mint = row['mint']
        insert(db,cohort,mint,'coverage',dict(coverage=row['coverage'],reason=row['coverage_reason'],
               scopes=row['scope_evidence'],verified_prefix_age=row['verified_prefix_age']),source)
        for horizon,outcome in row['new_outcomes'].items():
            insert(db,cohort,mint,'outcome',outcome,source,age=120,horizon=int(horizon),
                   mode='marginal_curve',version='pilot-reconstructed-v1')


def archived(db, directory):
    archived_pilot(db, directory)
    report,source = read_archive(directory, 'integrated-prospective-result.json')
    cohort = 'integrated-'+report['run_id']
    journal = resolve_evidence_path(report['raw_evidence'])
    if journal.is_file():
        with journal.open('rb') as handle:
            for line_number,line in enumerate(handle,1):
                try:
                    event = json.loads(line)
                except (ValueError,UnicodeError):
                    continue
                if not isinstance(event,dict):
                    continue
                if event.get('kind')=='transport' and event.get('state')=='disconnected':
                    insert(db,cohort,'','gap',dict(event,line=line_number,end=None,channel='trade'),str(journal.resolve()))
                if event.get('kind')=='capture_ended':
                    insert(db,cohort,'','capture_cutoff',dict(event,line=line_number),str(journal.resolve()))
    else:
        insert(db,cohort,'','capture_cutoff',dict(reason=report['capture_stop'],received=None,
               evidence='Saved journal unavailable at its recorded path'),source)
    for row in report['candidates']:
        insert(db,cohort,row['mint'],'discovery',row,source)
    for row in report['launches']:
        mint = row['mint']
        insert(db,cohort,mint,'identity',{k:v for k,v in row.items() if k!='checkpoints'},source)
        for age,frame in row['checkpoints'].items():
            age = int(age)
            insert(db,cohort,mint,'decision',frame,source,age=age,mode='observed',version='integrated-archive-v1')
            for horizon,outcome in frame['outcomes'].items():
                insert(db,cohort,mint,'outcome',outcome,source,age=age,horizon=int(horizon),
                       mode='marginal_curve',version='integrated-archive-v1')


def discovery(db, path):
    with path.open('rb') as handle:
        for line in handle:
            try:
                row = json.loads(line)
            except (ValueError,UnicodeError):
                continue
            if not isinstance(row,dict):
                continue
            cohort,mint = row.get('cohort'),row.get('mint')
            received = row.get('received_at')
            if not isinstance(cohort,str) or not cohort or type(received) not in (int,float) or not math.isfinite(received):
                continue
            gap = row.get('kind')=='gap'
            if gap or valid(mint,32):
                insert(db,cohort,'' if gap else mint,'gap' if gap else 'discovery',row,str(path.resolve()))


def registry(db,path):
    cohort = 'indicator-'+path.parent.name
    source = str(path.resolve())
    with closing(Registry(path,readonly=True)) as reg:
        reg.db.execute('BEGIN')
        for row in reg.rows('SELECT * FROM indicator_launch'):
            mint = row['mint']
            verified = json.loads(row['verified']) if row['verified'] else None
            insert(db,cohort,mint,'discovery',{k:row[k] for k in ('mint','curve','signature','receipt','name')},source)
            insert(db,cohort,mint,'launch_status',
                   {k:row[k] for k in ('ordinal','state','reason','verified_at')},source)
            if verified is not None:
                insert(db,cohort,mint,'identity',dict(row,verified=verified),source)
        for (mint,age),row in reg.decisions().items():
            # A crash between decision and commit can make this observation incomplete.
            # The raw registry remains authoritative for later investigations.
            insert(db,cohort,mint,'decision',row,source,age=age,mode='observed',version=row['version'])
        finished = {r['mint']:r['updated'] for r in reg.rows(
            "SELECT * FROM indicator_work WHERE status='complete'")}
        for kind,table in [('coverage','indicator_audit'),('outcome','indicator_outcome')]:
            for row in reg.rows('SELECT * FROM '+table):
                payload = json.loads(row['payload'])
                if kind=='outcome':
                    payload['recorded_at'] = finished.get(row['mint'])
                insert(db,cohort,row['mint'],kind,payload,source,age=row['age'],
                       horizon=row.get('horizon',-1),mode='marginal_curve' if kind=='outcome' else 'evidence',
                       version='indicator-registry-v1')
        for row in reg.db.execute('SELECT * FROM indicator_event'):
            payload = dict(row)
            for key in ('payload','evidence'):
                payload[key] = json.loads(payload[key])
            insert(db,cohort,row['mint'],'event',payload,source,mode='observed')
        for row in reg.rows('SELECT * FROM indicator_outage'):
            insert(db,cohort,'','gap',row,source)


def sync_registry(path, index_path=DB):
    with closing(connect(index_path)) as db, db:
        registry(db,path)


def records(db, where='', params=()):
    return [dict(row,payload=json.loads(row['payload'])) for row in
            db.execute('SELECT * FROM records '+where+' ORDER BY cohort,mint,age,horizon,kind,source,digest',params)]


def population(db):
    return [dict(row) for row in db.execute("""
        SELECT cohort, count(DISTINCT nullif(mint,'')) known_contracts,
               count(DISTINCT CASE WHEN kind='identity' THEN mint END) enrolled,
               count(DISTINCT CASE WHEN kind='decision' THEN mint END) with_recorded_decisions,
               sum(kind='gap') gap_evidence_records
        FROM records WHERE cohort NOT LIKE 'audit-%' GROUP BY cohort ORDER BY cohort
    """)]


def distribution(outcomes, members):
    values = [outcomes[mint] for mint in members if outcomes.get(mint) is not None]
    n = len(values)
    up = sum(v>0 for v in values)
    if n:
        proportion = up/n
        z = 1.959963984540054
        adjustment = 1+z*z/n
        center = (proportion+z*z/(2*n))/adjustment
        width = z*math.sqrt((proportion*(1-proportion)+z*z/(4*n))/n)/adjustment
        interval = [max(0,center-width),min(1,center+width)]
    else:
        interval = None
    sensitivity = []
    if n>1:
        ordered = sorted(values)
        left,right = (n-2)//2,(n-1)//2
        sensitivity = [(ordered[left+(i<=left)]+ordered[right+(i<=right)])/2 for i in range(n)]
    return dict(total=len(members),observed=n,missing=len(members)-n,
                up=up,flat=sum(v==0 for v in values),down=sum(v<0 for v in values),
                median_bps=median(values) if values else None,range_bps=[min(values),max(values)] if values else None,
                up_fraction=up/n if n else None,up_wilson_95_unadjusted=interval,
                median_leave_one_out_range_bps=[min(sensitivity),max(sensitivity)] if sensitivity else None)


def compare(db, mint=None):
    """Exact frozen pattern match. The target outcome plays no role in selection."""
    cohort = 'pilot-100-frozen'
    features = {r['mint']:r['payload'] for r in records(db,"WHERE cohort=? AND kind='features' AND age=120",(cohort,))}
    pattern_names = ('participation','persistence','early_selling')
    def pattern(row):
        flags = row['retrospective_patterns']
        return tuple(flags.get(name) for name in pattern_names)
    profile = pattern(features[mint]) if mint in features else None
    complete = {key for key,row in features.items() if row['coverage']=='complete' and key!=mint
                and all(type(value) is bool for value in pattern(row))}
    similar = sorted(key for key in complete if pattern(features[key])==profile) if profile and mint in features and features[mint]['coverage']=='complete' else []
    result = dict(method_version='pilot-age120-exact-flags-v1',method='exact match on all three frozen age-120 patterns among complete-curve pilot launches, excluding target',
                  cohort=cohort,decision_age=120,mode='retrospective',profile=profile,pattern_names=pattern_names,
                  horizon_filter='For a target, comparator launch age 120 plus its horizon must elapse before target age 120.',
                  horizons={},analysis_note='Three prespecified frozen patterns. Unadjusted intervals describe observed outcomes and do not account for missingness, related launches, or multiplicity.')
    identities = {r['mint']:r['payload'] for r in records(db,
                  "WHERE cohort=? AND kind='identity'",(cohort,))}
    target_time = identities.get(mint,{}).get('chain_time')
    for horizon in (60,180):
        prior = complete if mint is None else {key for key in complete if target_time is not None
            and identities.get(key,{}).get('chain_time') is not None
            and identities[key]['chain_time']+horizon<=target_time}
        rows = records(db,"WHERE cohort=? AND kind='outcome' AND age=120 AND horizon=?",(cohort,horizon))
        outcomes = {row['mint']:row['payload']['price_change_bps'] for row in rows}
        result['horizons'][str(horizon)] = dict(similar=distribution(outcomes,[key for key in similar if key in prior]),baseline=distribution(outcomes,prior),
            comparable_contracts=[key for key in similar if key in prior],
            patterns={name:{str(value).lower():distribution(outcomes,[key for key in prior
                      if pattern(features[key])[i] is value]) for value in (True,False)}
                      for i,name in enumerate(pattern_names)})
    return result


def observed_comparisons(db,mint):
    rows = records(db,"WHERE kind='decision' AND mode='observed' AND cohort LIKE 'indicator-%'")
    def eligible(row):
        decision = row['payload']
        return (decision.get('availability')=='on_time' and decision.get('signal') in
                ('watch','avoid','paper_entry_candidate') and decision.get('features') is not None
                and finite(decision.get('scheduled_at')) and finite(decision.get('committed_at'))
                and decision['committed_at']<=decision['scheduled_at'])
    target = [row for row in rows if row['mint']==mint and eligible(row)]
    if not target:
        return []
    outcomes = records(db,"WHERE kind='outcome' AND cohort LIKE 'indicator-%'")
    by_key = defaultdict(list)
    for row in outcomes:
        by_key[row['cohort'],row['mint'],row['age'],row['horizon']].append(row['payload'])
    output = []
    for row in target:
        decision = row['payload']
        deadline = decision['scheduled_at']
        age = row['age']
        for horizon in (60,180):
            matching = defaultdict(list)
            for candidate in rows:
                other = candidate['payload']
                if (candidate['mint']==mint or not eligible(candidate) or candidate['age']!=age
                    or candidate['version']!=row['version'] or other.get('required_windows')!=decision.get('required_windows')
                    or other['scheduled_at']+horizon>deadline):
                    continue
                matching[candidate['mint']].append(candidate)
            prior = {}
            for key,candidates in matching.items():
                first = min(candidate['payload']['scheduled_at'] for candidate in candidates)
                earliest = [candidate for candidate in candidates if candidate['payload']['scheduled_at']==first]
                if len({(candidate['cohort'],candidate['payload']['signal']) for candidate in earliest})==1:
                    prior[key] = earliest[0]
            values = {}
            for key,candidate in prior.items():
                earliest = candidate['payload']['scheduled_at']+horizon
                published = [outcome for outcome in by_key[candidate['cohort'],key,age,horizon]
                             if finite(outcome.get('recorded_at')) and earliest<=outcome['recorded_at']<=deadline]
                if published:
                    # Select the latest publication known by the cutoff. Conflicting versions
                    # at the same time have no defensible ordering.
                    latest = max(outcome['recorded_at'] for outcome in published)
                    changes = {price_bps(outcome.get('price') or {}) for outcome in published
                               if outcome['recorded_at']==latest}
                    if len(changes)==1:
                        values[key] = changes.pop()
            similar = sorted(key for key,candidate in prior.items() if
                             candidate['payload']['signal']==decision['signal'])
            output.append(dict(cohort=row['cohort'],age=age,horizon=horizon,version=row['version'],
                               method_version='on-time-same-window-classification-v1',
                               signal=decision['signal'],similar=distribution(values,similar),
                               baseline=distribution(values,prior),members=similar))
    return output


def finite(value):
    return type(value) in (int,float) and math.isfinite(value)


def price_bps(payload):
    value = payload.get('change_bps')
    return value if finite(value) else None


def retrospective_comparisons(db, mint):
    """Chronological descriptive comparisons from finalized research, with no live availability claim."""
    version = 'finalized-research-v1'
    rows = records(db, "WHERE kind='features' AND age=60 AND mode='retrospective' AND version=?", (version,))

    def profile(payload):
        if (payload.get('status')!='verified' or not finite(payload.get('chain_time'))
                or payload.get('windows')!=[[0,30],[30,60]]):
            return None
        features = payload.get('features') or {}
        bins = features.get('bins') or []
        buyers = features.get('total',{}).get('non_creator_buyers')
        if (type(buyers) is not int or len(bins)!=2
                or not all(type(b.get('net_lamports')) is int for b in bins)):
            return None
        return (buyers>=5, all(b['net_lamports']>0 for b in bins))

    targets = [row for row in rows if row['mint']==mint and profile(row['payload']) is not None]
    if not targets:
        return []
    candidates = defaultdict(list)
    for row in rows:
        if row['mint']!=mint and not row['cohort'].startswith('audit-') and profile(row['payload']) is not None:
            candidates[row['mint']].append(row)
    outcomes = defaultdict(list)
    for row in records(db, "WHERE kind='outcome' AND age=60 AND mode='marginal_curve' AND version=?", (version,)):
        outcomes[row['cohort'],row['mint'],row['horizon']].append(row['payload'])
    result = []
    for target in targets:
        target_payload = target['payload']
        target_time = target_payload['chain_time']
        target_profile = profile(target_payload)
        for horizon in (60,180):
            prior, similar, changes = [], [], {}
            for address, copies in sorted(candidates.items()):
                variants = {(row['payload']['chain_time'],profile(row['payload'])) for row in copies}
                if len(variants)!=1:
                    continue
                born, classification = variants.pop()
                if born+horizon>target_time:
                    continue
                prior.append(address)
                if classification==target_profile:
                    similar.append(address)
                comparable_values = {price_bps(outcome)
                                     for row in copies for outcome in outcomes[row['cohort'],address,horizon]
                                     if outcome.get('chain_time')==born}
                if len(comparable_values)==1:
                    changes[address] = comparable_values.pop()
            result.append(dict(cohort=target['cohort'],age=60,horizon=horizon,version=version,
                               method_version='finalized-age60-exact-flags-v1',
                               profile=dict(zip(('participation','persistence'),target_profile)),
                               similar=distribution(changes,similar),baseline=distribution(changes,prior),
                               members=similar))
    return result


def contract(db,mint):
    if not valid(mint,32):
        raise ValueError('Invalid contract address')
    seen = set()
    found = []
    for row in records(db,"WHERE mint=? AND kind!='event'",(mint,)):
        key = (row['cohort'],row['mint'],row['kind'],row['age'],row['horizon'],row['mode'],row['version'],row['digest'])
        if key not in seen:
            seen.add(key)
            found.append(row)
    event_summary = dict(db.execute(
        "SELECT count(*) count,max(json_extract(payload,'$.received')) last_receipt,"
        "max(json_extract(payload,'$.processed')) last_processing FROM records WHERE mint=? AND kind='event'",
        (mint,)).fetchone())
    return dict(mint=mint,found=bool(found),records=found,events=event_summary,observed_comparisons=observed_comparisons(db,mint) if found else [],
                retrospective_comparisons=retrospective_comparisons(db,mint) if found else [],
                comparison=compare(db,mint) if any(r['cohort']=='pilot-100-frozen' and r['kind']=='features' for r in found) else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',type=Path,default=DB)
    commands = parser.add_subparsers(dest='command',required=True)
    sync = commands.add_parser('sync')
    sync.add_argument('--archive',type=Path)
    sync.add_argument('--discovery',type=Path,action='append',default=[])
    sync.add_argument('--registries',type=Path,default=ROOT)
    commands.add_parser('population')
    commands.add_parser('compare')
    commands.add_parser('events').add_argument('mint')
    commands.add_parser('contract').add_argument('mint')
    args = parser.parse_args()
    with closing(connect(args.db,readonly=args.command!='sync')) as db:
        if args.command=='sync':
            with db:
                if args.archive:
                    archived(db,args.archive)
                for path in args.discovery:
                    discovery(db,path)
                for path in sorted(args.registries.glob('*/indicator.sqlite')):
                    registry(db,path)
            result = population(db)
        elif args.command=='population':
            result = population(db)
        elif args.command=='compare':
            result = compare(db)
        elif args.command=='events':
            if not valid(args.mint,32):
                parser.error('invalid mint')
            result = records(db,"WHERE mint=? AND kind='event'",(args.mint,))
        else:
            result = contract(db,args.mint)
        print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
