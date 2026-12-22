import unittest

import fixture  # noqa: F401
from y2diag.analyzers import change_coupling
from y2diag.config import Config
from y2diag.gitlog import Commit
from y2diag.teams import TeamResolver


class InterpretationTests(unittest.TestCase):
    def test_perfect_confidence_does_not_imply_symmetric_coupling(self):
        commits = [Commit(str(i), "team@example.test", i, ("a.py", "b.py") if i < 10 else ("a.py",)) for i in range(100)]
        cfg = Config()
        pair = change_coupling.analyze(commits, TeamResolver(cfg), cfg)["file_pairs"][0]
        self.assertEqual(pair["confidence"], 1.0)
        self.assertEqual(pair["share_a"], 0.1)
        self.assertEqual(pair["share_b"], 1.0)
