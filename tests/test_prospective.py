import tempfile
import unittest
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

from suite.prospective import (
    CREDITS, OPERATIONS, PHASES, PhaseLedger, coverage, features, hypothetical, price_interval,
)
from suite.rpc import Halt
from suite.store import connect


class ProspectiveTests(unittest.TestCase):
    def test_phase_reservations_do_not_borrow_and_stop_at_both_caps(self):
        with tempfile.TemporaryDirectory() as temp, closing(connect(Path(temp)/'run.sqlite')) as db:
            ledger = PhaseLedger(db)
            for phase,(credits,operations) in PHASES.items():
                for index in range(operations):
                    ledger.reserve(phase,phase,str(index),credits//operations)
                with self.assertRaises(Halt):
                    ledger.reserve(phase,phase,'extra',0)
            totals = ledger.totals().values()
            self.assertEqual((sum(x['credits'] for x in totals),sum(x['operations'] for x in totals)),
                             (CREDITS,OPERATIONS))

    def frame(self, events, ready_at):
        item = dict(mint='m',chain_time=100,creator='creator',ack=102)
        f = features(events,100,30,'creator','event_timestamp')
        version = dict(born=100,creator='creator',ready_at=ready_at,eligibility='eligible',
                       event_prefix=len(events),features=f)
        exp = SimpleNamespace(versions=defaultdict(list,{('m',30):[version]}),
                              transport_markers=[dict(state='connected',received=100),
                                                 dict(state='pong',received=129)],
                              transport_traffic=[],failures=[],closed_at=140,
                              provisional_events={'m':events})
        return coverage(item,exp,30,dict(status='terminal',updates=[]))

    def test_healthy_empty_opening_stays_startup_censored(self):
        row = self.frame([],129)
        self.assertEqual(row['transport'],'healthy')
        self.assertTrue(row['opening_startup_censored'])
        self.assertEqual(row['activity'],'quiet_verified_retrospectively')
        self.assertEqual(row['eligibility']['provisional']['status'],'unavailable')

    def test_event_ready_after_cutoff_is_never_in_on_time_frame(self):
        event = dict(signature='s',slot=2,kind='buy',address='buyer',token_raw='100',
                     curve_lamports='30',event_timestamp=125,received=125.5,persisted_at=130.1,
                     ordinal=1,truncated=False,malformed=False)
        row = self.frame([event],130.2)
        self.assertIsNone(row['version'])
        self.assertFalse(row['observed_ids'])
        self.assertEqual(row['eligibility']['provisional']['status'],'late')

    def test_price_carry_and_shadow_fee_evidence_are_independent(self):
        first = dict(age=0,reserves=(100,200))
        price = price_interval([first],246,30,210,None)
        self.assertEqual(price['price_direction'],'equal')
        self.assertEqual(price['change_bps'],0)
        self.assertEqual(hypothetical(price)['status'],'unavailable')
        self.assertEqual(price_interval([first],246,30,210,70)['status'],'migration_or_curve_completion')
        self.assertEqual(price_interval([first],120,30,210,None)['status'],'insufficient_history')
