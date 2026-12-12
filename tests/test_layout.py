import random
import unittest

from src.layout import plan_restore, point, RestoreBudget


def icon(x, y=1):
    return {"x": x, "y": y}


class LayoutTests(unittest.TestCase):
    def test_noop_and_deleted_icon(self):
        saved = {"a": icon(0), "b": icon(1)}
        self.assertEqual(plan_restore(saved, {"a": icon(0)}, {}), ({}, {}))

    def test_only_move_shifted_icons(self):
        saved = {"a": icon(-10), "b": icon(2)}
        now = {"a": icon(3), "b": icon(2), "c": icon(4)}
        self.assertEqual(plan_restore(saved, now, {}), ({"a": icon(-10)}, {"c": [4, 1]}))

    def test_new_icon_in_a_displaced_column(self):
        saved = {"a": icon(0), "b": icon(1), "c": icon(2)}
        now = {"new": icon(0), "a": icon(1), "b": icon(2), "c": icon(3)}
        moves, extra = plan_restore(saved, now, {})
        self.assertEqual(moves, dict(saved, new=icon(3)))
        self.assertEqual(extra, {"new": [3, 1]})

    def test_newer_icons_protected_across_restart(self):
        saved = {"a": icon(1)}
        now = {"a": icon(2), "b": icon(1)}
        self.assertEqual(plan_restore(saved, now, {"b": [2, 1]}),
                         ({"a": icon(1), "b": icon(2)}, {"b": [2, 1]}))

    def test_reappearing_saved_icon_has_priority(self):
        saved = {"a": icon(1)}
        now = {"a": icon(0), "b": icon(1)}
        self.assertEqual(plan_restore(saved, now, {"b": [1, 1]})[1], {"b": [0, 1]})

    def test_no_match_or_stacked_icons(self):
        with self.assertRaises(ValueError):
            plan_restore({"a": icon(0)}, {"b": icon(1)}, {})
        with self.assertRaises(ValueError):
            plan_restore({"a": icon(0)}, {"a": icon(1), "b": icon(1)}, {})

    def test_mixed_layouts_converge_in_one_batch(self):
        rng = random.Random(1234)
        for _ in range(1000):
            n = rng.randrange(2, 120)
            saved = {i: icon(i) for i in range(rng.randrange(1, n))}
            now = {i: icon(x) for i, x in enumerate(rng.sample(range(n + 10), n))}
            additions = {i: [i, 1] for i in range(len(saved), rng.randrange(len(saved), n + 1))}
            moves, extra = plan_restore(saved, now, additions)
            result = now | moves
            self.assertEqual(len(set(map(point, result.values()))), n)
            self.assertTrue(all(result[k] == v for k, v in saved.items()))
            self.assertTrue(all(list(point(result[k])) == v for k, v in additions.items()))
            self.assertEqual(plan_restore(saved, result, extra), ({}, extra))

    def test_retry_budget(self):
        limit = RestoreBudget()
        self.assertEqual([limit.allow(t) for t in (0, 2, 4, 6, 31)],
                         [True, True, True, False, True])


if __name__ == "__main__":
    unittest.main()
