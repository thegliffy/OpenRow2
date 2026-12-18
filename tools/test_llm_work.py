#!/usr/bin/env python3
"""Checker tests with synthetic data. Run: python3 tools/test_llm_work.py"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import llm_work


class Checker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Pin the checker mode so ambient shell/CI settings cannot change tests.
        cls.loop_protection = mock.patch.object(llm_work, "LOOP_PROTECTED", True)
        cls.loop_protection.start()
        # Keep the tests independent of the live, already-named seed queue.
        cls.functions = {
            "00000001": "FUN_00000001",
            "00000002": "FUN_00000002",
            "00000003": "FUN_00000003",
            "00000004": "FUN_00000004",
            "00000005": "FUN_00000005",
            "00000006": "Already::Named",
            "00000007": "FUN_00000007",
            "00000008": "FUN_00000008",
            "00000009": "FUN_00000009",
        }
        cls.strings = {
            "00000001": ["Alpha::Run() - failed to initialise: %s"],
            "00000002": ["Beta::Run() - failed to initialise: %s"],
            "00000003": ["Gamma::Run() - failed to initialise: %s"],
            "00000004": ["Delta::Run() - failed to initialise: %s"],
            "00000005": ["Epsilon::Run() - failed to initialise: %s"],
            "00000006": ["Already::Named() - failed to initialise: %s"],
            "00000007": [
                "Zeta::Run() - failed to initialise: %s",
                "Eta::Run() - failed to initialise: %s",
            ],
            "00000008": ["Shared::Run() - failed to initialise: %s"],
            "00000009": ["Shared::Run() - failed to initialise: %s"],
        }
        cls.plt = {"00000001": ["callee"]}
        cls.ambiguous = {"00000007"}
        cls.owners, cls.per_fn = llm_work.index_signatures(cls.strings)
        cls.entry = "00000001"
        cls.sig = "Alpha::Run"
        cls.evidence = cls.strings[cls.entry][0]

    @classmethod
    def tearDownClass(cls):
        cls.loop_protection.stop()

    def row(self, **over):
        base = {
            "entry": self.entry,
            "current_name": self.functions[self.entry],
            "proposed_name": self.sig,
            "kind": "assert_signature",
            "evidence": self.evidence,
        }
        base.update(over)
        return base

    def test_accepted_name_leaves_the_queue(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "proposal.tsv"
            batch = Path(tmp) / "names_batch_llm.tsv"
            done = Path(tmp) / "done.tsv"
            src.write_text(
                "entry\tcurrent_name\tproposed_name\tkind\tevidence\n"
                + "\t".join(self.row().values())
                + "\n"
            )
            results = llm_work.accept_file(
                src, self.functions, self.strings, self.ambiguous,
                self.owners, self.per_fn, batch=batch, done=done,
            )
            self.assertEqual(results[0][0], "pass")
            queue = llm_work.candidates(
                self.functions, self.owners, self.per_fn, set(),
                batched=llm_work.batched_names(batch),
            )
            self.assertNotIn(self.entry, queue)

    def test_queue_is_unnamed_functions(self):
        queue = llm_work.candidates(
            self.functions, self.owners, self.per_fn, set(), batched=set()
        )
        self.assertEqual(
            queue,
            ["00000001", "00000002", "00000003", "00000004", "00000005"],
        )
        self.assertTrue(all(self.functions[e].startswith("FUN_") for e in queue))

    def test_empty_queue_is_valid(self):
        named_functions = {
            entry: "Already::Named" for entry in self.per_fn
        }
        queue = llm_work.candidates(
            named_functions, self.owners, self.per_fn, set(), batched=set()
        )
        self.assertEqual(queue, [])

    def test_pass_on_the_unshared_signature(self):
        verdict, reason = llm_work.check_row(
            self.row(), self.functions, self.strings, self.ambiguous,
            self.owners, self.per_fn,
        )
        self.assertEqual(verdict, "pass", reason)
        self.assertEqual(reason, self.sig)

    def test_reject_a_different_name(self):
        verdict, reason = llm_work.check_row(
            self.row(proposed_name="Other::Method"),
            self.functions, self.strings, self.ambiguous, self.owners, self.per_fn,
        )
        self.assertEqual(verdict, "reject")
        self.assertIn(self.sig, reason)

    def test_reject_evidence_that_is_not_the_message(self):
        verdict, _ = llm_work.check_row(
            self.row(evidence="strings until the next path"),
            self.functions, self.strings, self.ambiguous, self.owners, self.per_fn,
        )
        self.assertEqual(verdict, "reject")

    def test_reject_replacing_a_signature_name(self):
        verdict, reason = llm_work.check_row(
            {
                "entry": "00000006",
                "current_name": "Already::Named",
                "proposed_name": "Other::Method",
                "kind": "assert_signature",
                "evidence": "Already::Named() - failed to initialise: %s",
            },
            self.functions, self.strings, self.ambiguous, self.owners, self.per_fn,
        )
        self.assertEqual(verdict, "reject")
        self.assertIn("already carries", reason)

    def test_reject_ambiguous_function(self):
        verdict, reason = llm_work.check_row(
            {
                "entry": "00000007",
                "current_name": "FUN_00000007",
                "proposed_name": "Zeta::Run",
                "kind": "assert_signature",
                "evidence": "Zeta::Run() - failed to initialise: %s",
            },
            self.functions, self.strings, self.ambiguous, self.owners, self.per_fn,
        )
        self.assertEqual(verdict, "reject")
        self.assertIn("more than one", reason)

    def test_hold_hand_read(self):
        verdict, _ = llm_work.check_row(
            self.row(kind="hand_read"),
            self.functions, self.strings, self.ambiguous, self.owners, self.per_fn,
        )
        self.assertEqual(verdict, "hold")

    def test_packet_hides_the_answer(self):
        text = llm_work.render_packet(
            self.entry, self.functions, self.strings, self.plt,
            self.ambiguous, self.owners, self.per_fn,
        )
        self.assertIn(self.evidence, text)
        self.assertIn("Reply SKIP", text)
        self.assertNotIn(f"proposed_name must be {self.sig}", text)

    def test_parse_reply_uses_reasoning_when_content_is_empty(self):
        row = llm_work.parse_reply({
            "content": None,
            "reasoning_content": "thinking\n00000001\tFUN_00000001\tAlpha::Run\tassert_signature\tevidence",
        })
        self.assertEqual(row["proposed_name"], "Alpha::Run")

    def test_accept_appends_one_batch_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "proposal.tsv"
            batch = Path(tmp) / "names_batch_llm.tsv"
            done = Path(tmp) / "done.tsv"
            src.write_text(
                "entry\tcurrent_name\tproposed_name\tkind\tevidence\n"
                + "\t".join(self.row().values())
                + "\n"
            )
            results = llm_work.accept_file(
                src, self.functions, self.strings, self.ambiguous,
                self.owners, self.per_fn, batch=batch, done=done,
            )
            self.assertEqual(results[0][0], "pass")
            self.assertEqual(
                batch.read_text(),
                f"{self.functions[self.entry]}\t{self.sig}\n",
            )


if __name__ == "__main__":
    unittest.main()
