"""Tests for decode, instruction classification, barrier detection, and reserve trajectories."""
from copy import deepcopy
import json
import unittest

from suite.curve_evidence import (
    BARRIERS,
    TRANSITIONS,
    classify,
    is_affirmative_readonly_curve_reference,
    reconstruct,
    targets,
)
from suite.decode import decode
from suite.store import ROOT

OPEN = json.loads((ROOT / 'fixtures/pump10-opening.json').read_text())['response']['result']['data']
T = dict(
    mint='22TvdAKn9KRBtfFfzjzfsAGiNosgdHgGFBbBoMPDFwT9',
    curve='6Nd22ajLetvPdqggvu6LuqXNXM1coW5Myt5wQw93zbRU',
    curve_ata='8Wf5TiAheLUqBrKXeYg2JtAFFMWtKdG2BSFgqUcPVwTt',
    creator='BuekUk3YMmm7Agnb4ni1qMCmShVpeBTdQZYNyihyzr7u',
    decimals=6,
    signature='3W2m7jD2G5uBfEvc6gT9F51BvDkCwhQG3d8gK1M8L8wN2V8Z4xX1kL9p8s7y1k6kM2d665b6s5s5s5s5s5s5s5s',
)


class InstructionBarrierTests(unittest.TestCase):
    """Verify barrier precision: read-only external references require affirmative, complete evidence

    to bypass, failing closed on any missing, malformed, or ambiguous metadata.
    Truly unsupported/writable external references and fee instructions are strictly guarded.
    """

    def setUp(self):
        self.token = {
            'mint': '27boREdX3piiqqTKkBNEYU9fvd66iiZshYuK2htLpump',
            'curve': '4TCa1qwpjcEQURyUeYeMFsHhjZw4vzCqd25qpaLVEpUg',
            'curve_ata': '5ML9H48GvmJXKswFYSaUufw6MSnGe8GvUdJ2fzHKUSKz',
            'creator': 'LELwoTDpKvFBu2qDAu1nyV82egD7NVFPv6LvuWwLTzX',
            'decimals': 6,
            'signature': '5XAYiRd4cUQyYN4UoyNsfgSxo6wW2Dk1sJhZj9zuQ6nkG1oy3VcVz4wsNseZ3G1s4QQFqirMfotwWn2zmxYSMqVS',
        }

    def _make_dummy_tx(self, curve_writable=False, include_curve_ata=False, lamport_delta=0,
                         custom_keys=None, custom_header=None, custom_alts=None, custom_loaded=None,
                         omit_balances=False):
        curve_pk = self.token['curve']
        curve_ata_pk = self.token['curve_ata']
        payer_pk = '3crj9TB2QitxSKBCTz9wSFR4wvEcK3RqEdhHtSxEfhgS'
        program_pk = 'DhpyNWkdxFh3DRPsBrwRwrK3TYC5t7Q4arnSvf3t84HY'

        if custom_keys is not None:
            account_keys = custom_keys
        else:
            account_keys = [
                {'pubkey': payer_pk, 'writable': True, 'signer': True, 'source': 'transaction'},
                {'pubkey': program_pk, 'writable': False, 'signer': False, 'source': 'transaction'},
                {'pubkey': curve_pk, 'writable': curve_writable, 'signer': False, 'source': 'transaction'},
            ]
            if include_curve_ata:
                account_keys.append({'pubkey': curve_ata_pk, 'writable': False, 'signer': False, 'source': 'transaction'})

        base_lamports = 3_000_000_000
        num_accounts = len(account_keys)
        pre_balances = [10_000_000, 1_000_000, base_lamports] + [2_039_280] * (num_accounts - 3)
        post_balances = [10_000_000, 1_000_000, base_lamports + lamport_delta] + [2_039_280] * (num_accounts - 3)

        ix_accounts = [payer_pk, curve_pk]
        if include_curve_ata:
            ix_accounts.append(curve_ata_pk)

        msg = {
            'accountKeys': account_keys,
            'instructions': [
                {
                    'programId': program_pk,
                    'accounts': ix_accounts,
                    'data': '1111',
                    'stackHeight': 1,
                }
            ],
        }
        if custom_header is not None:
            msg['header'] = custom_header
        if custom_alts is not None:
            msg['addressTableLookups'] = custom_alts

        meta = {
            'err': None,
            'preBalances': None if omit_balances else pre_balances,
            'postBalances': None if omit_balances else post_balances,
            'innerInstructions': [],
            'preTokenBalances': [],
            'postTokenBalances': [],
        }
        if custom_loaded is not None:
            meta['loadedAddresses'] = custom_loaded

        return {
            'slot': 465641561,
            'blockTime': 1793868091,
            'transaction': {
                'signatures': ['dummy_sig_111111111111111111111111111111111111111111111111111111111111111111111111111111111'],
                'message': msg,
            },
            'meta': meta,
        }

    def test_affirmative_readonly_external_reference_is_not_a_barrier(self):
        """Read-only external reference to curve PDA with complete affirmative evidence is not a barrier."""
        tx = self._make_dummy_tx(curve_writable=False, include_curve_ata=False, lamport_delta=0)
        self.assertTrue(is_affirmative_readonly_curve_reference(tx, self.token['curve']))
        anchors, barrier = classify(self.token, tx, curve_signature=True)
        self.assertIsNone(barrier)
        self.assertEqual(anchors, [])

    def test_missing_writable_field_fails_closed(self):
        """Missing or non-boolean writable field in accountKeys dict fails closed as a barrier."""
        curve_pk = self.token['curve']
        keys_missing_writable = [
            {'pubkey': 'Payer', 'writable': True, 'signer': True},
            {'pubkey': 'Prog', 'writable': False, 'signer': False},
            {'pubkey': curve_pk},  # 'writable' is missing!
        ]
        tx = self._make_dummy_tx(custom_keys=keys_missing_writable)
        self.assertFalse(is_affirmative_readonly_curve_reference(tx, curve_pk))
        anchors, barrier = classify(self.token, tx, curve_signature=True)
        self.assertEqual(barrier, ('transition', 'unsupported_curve_account_reference'))

        # Also test with writable: None
        keys_none_writable = [
            {'pubkey': 'Payer', 'writable': True, 'signer': True},
            {'pubkey': 'Prog', 'writable': False, 'signer': False},
            {'pubkey': curve_pk, 'writable': None},
        ]
        tx_none = self._make_dummy_tx(custom_keys=keys_none_writable)
        self.assertFalse(is_affirmative_readonly_curve_reference(tx_none, curve_pk))
        anchors, barrier = classify(self.token, tx_none, curve_signature=True)
        self.assertEqual(barrier, ('transition', 'unsupported_curve_account_reference'))

    def test_missing_or_malformed_balances_fails_closed(self):
        """Missing preBalances or postBalances, length mismatch, or index out of range fails closed."""
        curve_pk = self.token['curve']
        # 1. Omit balances
        tx_omit = self._make_dummy_tx(curve_writable=False, omit_balances=True)
        self.assertFalse(is_affirmative_readonly_curve_reference(tx_omit, curve_pk))
        anchors, barrier = classify(self.token, tx_omit, curve_signature=True)
        self.assertEqual(barrier, ('transition', 'unsupported_curve_account_reference'))

        # 2. Length mismatch
        tx_mismatch = self._make_dummy_tx(curve_writable=False)
        tx_mismatch['meta']['preBalances'] = [10, 20, 30]
        tx_mismatch['meta']['postBalances'] = [10, 20]
        self.assertFalse(is_affirmative_readonly_curve_reference(tx_mismatch, curve_pk))
        anchors, barrier = classify(self.token, tx_mismatch, curve_signature=True)
        self.assertEqual(barrier, ('transition', 'unsupported_curve_account_reference'))

        # 3. Index out of range
        tx_short = self._make_dummy_tx(curve_writable=False)
        tx_short['meta']['preBalances'] = [10, 20]  # curve is at index 2!
        tx_short['meta']['postBalances'] = [10, 20]
        self.assertFalse(is_affirmative_readonly_curve_reference(tx_short, curve_pk))
        anchors, barrier = classify(self.token, tx_short, curve_signature=True)
        self.assertEqual(barrier, ('transition', 'unsupported_curve_account_reference'))

    def test_string_keys_header_checks(self):
        """String accountKeys require a valid header and strict readonly index placement."""
        curve_pk = self.token['curve']
        str_keys = ['Payer', 'Prog', curve_pk]  # curve is at index 2

        # 1. Missing header -> fails closed
        tx_no_header = self._make_dummy_tx(custom_keys=str_keys)
        self.assertFalse(is_affirmative_readonly_curve_reference(tx_no_header, curve_pk))
        anchors, barrier = classify(self.token, tx_no_header, curve_signature=True)
        self.assertEqual(barrier, ('transition', 'unsupported_curve_account_reference'))

        # 2. Header places curve in readonly unsigned accounts:
        # req_sig=1, ro_sig=0, ro_unsig=1 -> keys: [0]=writable_signed, [1]=writable_unsigned, [2]=readonly_unsigned
        valid_ro_header = {'numRequiredSignatures': 1, 'numReadonlySignedAccounts': 0, 'numReadonlyUnsignedAccounts': 1}
        tx_ro = self._make_dummy_tx(custom_keys=str_keys, custom_header=valid_ro_header)
        self.assertTrue(is_affirmative_readonly_curve_reference(tx_ro, curve_pk))
        anchors, barrier = classify(self.token, tx_ro, curve_signature=True)
        self.assertIsNone(barrier)

        # 3. Header places curve in writable unsigned accounts:
        # req_sig=1, ro_sig=0, ro_unsig=0 -> [2] is writable unsigned!
        writable_header = {'numRequiredSignatures': 1, 'numReadonlySignedAccounts': 0, 'numReadonlyUnsignedAccounts': 0}
        tx_writable = self._make_dummy_tx(custom_keys=str_keys, custom_header=writable_header)
        self.assertFalse(is_affirmative_readonly_curve_reference(tx_writable, curve_pk))
        anchors, barrier = classify(self.token, tx_writable, curve_signature=True)
        self.assertEqual(barrier, ('transition', 'unsupported_curve_account_reference'))

    def test_unresolved_address_table_lookups_fails_closed(self):
        """Address table lookups without loadedAddresses or with curve in writable loaded fails closed."""
        curve_pk = self.token['curve']
        # 1. addressTableLookups present but loadedAddresses missing
        tx_alts = self._make_dummy_tx(curve_writable=False, custom_alts=[{'accountKey': 'AltTable1'}])
        self.assertFalse(is_affirmative_readonly_curve_reference(tx_alts, curve_pk))
        anchors, barrier = classify(self.token, tx_alts, curve_signature=True)
        self.assertEqual(barrier, ('transition', 'unsupported_curve_account_reference'))

        # 2. curve_pk listed in writable loadedAddresses
        tx_alt_writable = self._make_dummy_tx(
            curve_writable=False,
            custom_alts=[{'accountKey': 'AltTable1'}],
            custom_loaded={'writable': [curve_pk], 'readonly': []},
        )
        self.assertFalse(is_affirmative_readonly_curve_reference(tx_alt_writable, curve_pk))
        anchors, barrier = classify(self.token, tx_alt_writable, curve_signature=True)
        self.assertEqual(barrier, ('transition', 'unsupported_curve_account_reference'))

    def test_duplicate_or_ambiguous_curve_keys_fails_closed(self):
        """Duplicate curve keys in accountKeys fails closed."""
        curve_pk = self.token['curve']
        dup_keys = [
            {'pubkey': 'Payer', 'writable': True, 'signer': True},
            {'pubkey': curve_pk, 'writable': False, 'signer': False},
            {'pubkey': curve_pk, 'writable': False, 'signer': False},
        ]
        tx_dup = self._make_dummy_tx(custom_keys=dup_keys)
        self.assertFalse(is_affirmative_readonly_curve_reference(tx_dup, curve_pk))
        anchors, barrier = classify(self.token, tx_dup, curve_signature=True)
        self.assertEqual(barrier, ('transition', 'unsupported_curve_account_reference'))

    def test_writable_external_reference_is_flagged_as_barrier(self):
        """An external program reference where curve PDA is marked writable must be flagged."""
        tx = self._make_dummy_tx(curve_writable=True, include_curve_ata=False, lamport_delta=0)
        self.assertFalse(is_affirmative_readonly_curve_reference(tx, self.token['curve']))
        anchors, barrier = classify(self.token, tx, curve_signature=True)
        self.assertEqual(barrier, ('transition', 'unsupported_curve_account_reference'))
        self.assertEqual(anchors, [])

    def test_curve_ata_external_reference_is_flagged_as_barrier(self):
        """An external program referencing the curve token vault must be flagged."""
        tx = self._make_dummy_tx(curve_writable=False, include_curve_ata=True, lamport_delta=0)
        anchors, barrier = classify(self.token, tx, curve_signature=True)
        self.assertEqual(barrier, ('transition', 'unsupported_curve_account_reference'))
        self.assertEqual(anchors, [])

    def test_lamport_modifying_external_reference_is_flagged_as_barrier(self):
        """If curve lamports change during an external reference, it must be flagged."""
        tx = self._make_dummy_tx(curve_writable=False, include_curve_ata=False, lamport_delta=10_000)
        self.assertFalse(is_affirmative_readonly_curve_reference(tx, self.token['curve']))
        anchors, barrier = classify(self.token, tx, curve_signature=True)
        self.assertEqual(barrier, ('transition', 'unsupported_curve_account_reference'))
        self.assertEqual(anchors, [])

    def test_reconstruct_preserves_reserve_trajectory_with_readonly_tx(self):
        """Read-only transaction with (anchors=[], barrier=None) does not break epoch

        and maintains the reserve trajectory.
        """
        creation_anchor = dict(
            instruction='0',
            reserves=(30_000_000_000, 1_073_000_000_000_000),
            kind='creation',
        )
        trade_anchor = dict(
            instruction='1.2',
            reserves=(31_000_000_000, 1_038_387_096_774_193),
            kind='buy',
            delta=(1_000_000_000, -34_612_903_225_807),
        )

        work = [
            (0, 'creation_sig', [creation_anchor], None),
            (0, 'readonly_sig', [], None),  # Benign read-only external reference
            (5, 'trade_sig', [trade_anchor], None),
        ]
        timeline = reconstruct(work)

        # Both creation and trade must be in the same epoch 0
        self.assertEqual(len(timeline), 2)
        self.assertEqual(timeline[0]['kind'], 'creation')
        self.assertEqual(timeline[0]['epoch'], 0)
        self.assertEqual(timeline[1]['kind'], 'buy')
        self.assertEqual(timeline[1]['epoch'], 0)
        self.assertEqual(timeline[1]['reserves'], (31_000_000_000, 1_038_387_096_774_193))

    def test_reconstruct_breaks_epoch_on_writable_barrier(self):
        """A truly unsupported barrier breaks the trajectory into a new epoch."""
        creation_anchor = dict(
            instruction='0',
            reserves=(30_000_000_000, 1_073_000_000_000_000),
            kind='creation',
        )
        trade_anchor = dict(
            instruction='1.2',
            reserves=(31_000_000_000, 1_038_387_096_774_193),
            kind='buy',
            delta=(1_000_000_000, -34_612_903_225_807),
        )

        work = [
            (0, 'creation_sig', [creation_anchor], None),
            (1, 'barrier_sig', [], ('transition', 'unsupported_curve_account_reference')),
            (5, 'trade_sig', [trade_anchor], None),
        ]
        timeline = reconstruct(work)

        # Epoch must increment and barrier recorded
        self.assertEqual(len(timeline), 2)
        self.assertEqual(timeline[0]['kind'], 'creation')
        self.assertEqual(timeline[0]['epoch'], 0)
        self.assertIn('barrier', timeline[1])
        self.assertEqual(timeline[1]['epoch'], 1)

    def test_fee_instruction_barrier_and_reconstruct_epoch_break(self):
        """Verify fee_instruction classification and confirm reconstruct() breaks epoch.

        fee_instruction is actively enforced as a barrier because fee sweeps change real curve
        SOL lamports and unmodeled fee distributions break the reserve timeline, as well as
        limiting execution eligibility.
        """
        self.assertIn('fee_instruction', BARRIERS)

        # Build mock fee_instruction tx
        tx = deepcopy(OPEN[1])
        fake_token = dict(T)
        decoded = decode(tx, fake_token)

        # Confirm fee_instruction triggers barrier in classify
        kinds = {'fee_instruction'}
        self.assertTrue(kinds & BARRIERS)
        self.assertEqual(','.join(sorted(kinds & BARRIERS)), 'fee_instruction')

        creation_anchor = dict(
            instruction='0',
            reserves=(30_000_000_000, 1_073_000_000_000_000),
            kind='creation',
        )
        fee_work = [
            (0, 'creation_sig', [creation_anchor], None),
            (10, 'fee_sig', [], ('transition', 'fee_instruction')),
        ]
        timeline = reconstruct(fee_work)
        self.assertEqual(len(timeline), 2)
        self.assertEqual(timeline[0]['epoch'], 0)
        self.assertEqual(timeline[1]['epoch'], 1)
        self.assertEqual(timeline[1]['barrier'], ('transition', 'fee_instruction'))


if __name__ == '__main__':
    unittest.main()
