import argparse, json
from pathlib import Path
from .store import connect, overview, setting

def main():
    p=argparse.ArgumentParser(description='Bounded Solana token research suite')
    sub=p.add_subparsers(dest='command',required=True)
    for name in ('collect','resume'):
        a=sub.add_parser(name)
        a.add_argument('cohort',choices=['smoke','pilot'])
        a.add_argument('--seconds',type=int,default=1800)
        a.add_argument('--report',type=Path,help='Write an audit JSON file when the collector stops')
    sub.add_parser('status')
    a=sub.add_parser('probe')
    a.add_argument('--plan',action='store_true')
    a.add_argument('--reconcile',action='store_true',help='Recover an interrupted saved probe without opening a socket')
    a.add_argument('--report',type=Path)
    a=sub.add_parser('validate-provisional')
    a.add_argument('--plan',action='store_true')
    a.add_argument('--report',type=Path)
    a.add_argument('--allocation-credits',type=int)
    a.add_argument('--allocation-operations',type=int)
    sub.add_parser('stop',help='Pause the active collector at a safe checkpoint')
    a=sub.add_parser('serve')
    a.add_argument('--port',type=int,default=8767)
    a.add_argument('--seconds',type=int,default=7200)
    a.add_argument('--read-only',action='store_true',help='Display saved evidence and reject all operator POST requests')
    a.add_argument('--open-browser',action='store_true',help='Open the local address after binding')
    a=sub.add_parser('context',help='Store manually sourced context')
    a.add_argument('mint'); a.add_argument('kind'); a.add_argument('url'); a.add_argument('claim')
    a.add_argument('--published',type=float,help='UTC Unix seconds')
    a.add_argument('--precision',default='unknown')
    a.add_argument('--confidence',default='unverified')
    a=sub.add_parser('label',help='Store a sourced wallet label')
    a.add_argument('address'); a.add_argument('label'); a.add_argument('source')
    a.add_argument('--published',type=float)
    a.add_argument('--confidence',default='unverified')
    a=sub.add_parser('paper',help='Store a decision and point-in-time feature evidence')
    a.add_argument('mint')
    a.add_argument('--age',type=int,required=True)
    a.add_argument('--width',type=int,default=30)
    a.add_argument('--position-lamports',required=True)
    a.add_argument('--entry-delay',type=float,required=True)
    a.add_argument('--exit-delay',type=float,required=True)
    a.add_argument('--fees',required=True)
    a.add_argument('--price-source',default='unavailable')
    a.add_argument('--exit-rule',required=True)
    a.add_argument('--strategy-version',required=True)
    args=p.parse_args()
    try:
        if args.command in ('collect','resume'):
            if not 1<=args.seconds<=7200: p.error('Collector duration must be 1–7200 seconds')
            from .collect import run_collector
            run_collector(args.cohort,args.seconds,args.report)
        elif args.command=='probe':
            if not args.plan and args.report is None: p.error('Specify --report for the live probe')
            from .probe import run
            run(args.report,args.plan,args.reconcile)
        elif args.command=='validate-provisional':
            if not args.plan and args.report is None: p.error('Specify --report for the live validation')
            from .probe import run_validation
            run_validation(args.report,args.plan,args.allocation_credits,args.allocation_operations)
        elif args.command=='status':
            print(json.dumps(overview(connect()),indent=2))
        elif args.command=='stop':
            db=connect()
            active=overview(db)
            if active['state']!='running':
                print('No active collector')
            else:
                setting(db,'stop_run',active['id'])
                print('Stop requested for '+active['cohort']+' run '+str(active['id']))
        elif args.command=='serve':
            from .dashboard import serve
            if not 1<=args.seconds<=86400: p.error('Dashboard duration must be 1–86400 seconds')
            serve(args.port,args.seconds,controls=not args.read_only,open_browser=args.open_browser)
        else:
            from .records import add_context,add_label,add_paper
            db=connect()
            if args.command=='context':
                result=add_context(db,args.mint,args.kind,args.url,args.published,args.precision,args.claim,args.confidence)
            elif args.command=='label':
                result=add_label(db,args.address,args.label,args.source,args.confidence,args.published)
            else:
                result=add_paper(db,args.mint,args.age,args.width,args.position_lamports,args.entry_delay,args.exit_delay,
                    args.fees,args.price_source,args.exit_rule,args.strategy_version)
            print(result)
    except ValueError as e:
        p.error(str(e))

if __name__=='__main__':
    main()
