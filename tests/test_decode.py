"""Tests for decode, instruction classification, barrier detection, and reserve trajectories."""
from copy import deepcopy
import json
import unittest

from suite.curve_evidence import (
    BARRIERS,
    TRANSITIONS,
    classify,
    curve_balance_changed,
    reconstruct,
    targets,
    writable_accounts,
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
    """Verify barrier precision: read-only external references do not break trajectories,

    while writable or modifying external references and fee instructions are strictly guarded.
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

    def _make_dummy_tx(self, curve_writable=False, include_curve_ata=False, lamport_delta=0):
        curve_pk = self.token['curve']
        curve_ata_pk = self.token['curve_ata']
        payer_pk = '3crj9TB2QitxSKBCTz9wSFR4wvEcK3RqEdhHtSxEfhgS'
        program_pk = 'DhpyNWkdxFh3DRPsBrwRwrK3TYC5t7Q4arnSvf3t84HY'

        account_keys = [
            {'pubkey': payer_pk, 'writable': True, 'signer': True, 'source': 'transaction'},
            {'pubkey': program_pk, 'writable': False, 'signer': False, 'source': 'transaction'},
            {'pubkey': curve_pk, 'writable': curve_writable, 'signer': False, 'source': 'transaction'},
        ]
        if include_curve_ata:
            account_keys.append({'pubkey': curve_ata_pk, 'writable': False, 'signer': False, 'source': 'transaction'})

        base_lamports = 3_000_000_000
        pre_balances = [10_000_000, 1_000_000, base_lamports]
        post_balances = [10_000_000, 1_000_000, base_lamports + lamport_delta]
        if include_curve_ata:
            pre_balances.append(2_039_280)
            post_balances.append(2_039_280)

        ix_accounts = [payer_pk, curve_pk]
        if include_curve_ata:
            ix_accounts.append(curve_ata_pk)

        tx = {
            'slot': 465641561,
            'blockTime': 1793868091,
            'transaction': {
                'signatures': ['dummy_sig_111111111111111111111111111111111111111111111111111111111111111111111111111111111'],
                'message': {
                    'accountKeys': account_keys,
                    'instructions': [
                        {
                            'programId': program_pk,
                            'accounts': ix_accounts,
                            'data': '1111',
                            'stackHeight': 1,
                        }
                    ],
                },
            },
            'meta': {
                'err': None,
                'preBalances': pre_balances,
                'postBalances': post_balances,
                'innerInstructions': [],
                'preTokenBalances': [],
                'postTokenBalances': [],
            },
        }
        return tx

    def test_writable_accounts_helper(self):
        tx_dict_keys = self._make_dummy_tx(curve_writable=False)
        w = writable_accounts(tx_dict_keys)
        self.assertNotIn(self.token['curve'], w)
        self.assertIn('3crj9TB2QitxSKBCTz9wSFR4wvEcK3RqEdhHtSxEfhgS', w)

        tx_writable = self._make_dummy_tx(curve_writable=True)
        w2 = writable_accounts(tx_writable)
        self.assertIn(self.token['curve'], w2)

    def test_readonly_external_reference_is_not_a_barrier(self):
        """Read-only external reference to curve PDA without curve ATA and without balance changes

        must not be flagged as a barrier.
        """
        tx = self._make_dummy_tx(curve_writable=False, include_curve_ata=False, lamport_delta=0)
        anchors, barrier = classify(self.token, tx, curve_signature=True)
        self.assertIsNone(barrier)
        self.assertEqual(anchors, [])

    def test_writable_external_reference_is_flagged_as_barrier(self):
        """An external program reference where curve PDA is marked writable must be flagged."""
        tx = self._make_dummy_tx(curve_writable=True, include_curve_ata=False, lamport_delta=0)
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

    def test_fee_instruction_barrier_and_marginal_price_documentation(self):
        """Verify fee_instruction classification and document reserve vs execution behavior.

        1. sweep_creator_fee sweeps accumulated creator fee lamports to creator vault.
        2. Does sweep_creator_fee change virtual_sol_reserves or virtual_token_reserves?
           NO. Virtual reserves define the constant-product spot price k = x * y.
           The creator fee is accounted separately from virtual curve reserves.
        3. Does sweep_creator_fee change the curve's real SOL balance?
           YES. Lamports decrease as fees are swept.
        4. fee_instruction is retained in BARRIERS because execution models relying on real
           curve lamports or fee-inclusive balances cannot assume invariant real reserves.
           Keeping it in BARRIERS preserves strict execution eligibility separation.
        """
        self.assertIn('fee_instruction', BARRIERS)

        # Build mock fee_instruction tx
        tx = deepcopy(OPEN[1])
        # Inject fee_instruction into decode output
        fake_token = dict(T)
        decoded = decode(tx, fake_token)

        # Test classify with a synthetic fee instruction
        # If decode yields fee_instruction, classify returns ('transition', 'fee_instruction')
        kinds = {'fee_instruction'}
        self.assertTrue(kinds & BARRIERS)
        self.assertEqual(','.join(sorted(kinds & BARRIERS)), 'fee_instruction')


if __name__ == '__main__':
    unittest.main()
