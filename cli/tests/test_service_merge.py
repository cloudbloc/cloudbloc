"""Real, offline three-way merges with isolated synthetic service files."""

import unittest

from customization.service_merge import Preview, merge


class MergeTests(unittest.TestCase):
    def test_independent_edits_keep_both_sides(self):
        base = b"timeout\nowner\nport\nlabels\n"
        local = base.replace(b"timeout", b"60s")
        updated = base.replace(b"labels", b"new labels")
        expected = updated.replace(b"timeout", b"60s")
        self.assertEqual(merge(base, local, updated), (expected, 0))
        self.assertEqual(merge(base, base, updated), (updated, 0))
        self.assertEqual(merge(base, local, base), (local, 0))

    def test_conflicting_edits_show_base_and_both_sides(self):
        base, local, upstream = b"10s\n", b"60s\n", b"30s\n"
        candidate, conflicts = merge(base, local, upstream)
        self.assertEqual(conflicts, 1)
        self.assertIn(b"||||||| base", candidate)
        report = Preview(base, local, upstream, candidate, conflicts).report()
        self.assertFalse(report["compatible"])
        self.assertIn("+60s", report["local_diff"])
        self.assertIn("+30s", report["upstream_diff"])
        self.assertIn("<<<<<<< project", report["candidate_diff"])
