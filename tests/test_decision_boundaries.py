import unittest

from app.logic_sandwich import SessionState, Verdict, evaluate_frame


class FrameThresholdTests(unittest.TestCase):
    def test_pass_boundary_is_inclusive(self):
        self.assertEqual(evaluate_frame(30.0)["verdict"], Verdict.PASS)
        self.assertEqual(evaluate_frame(30.01)["verdict"], Verdict.REVIEW)

    def test_reject_boundary_is_inclusive(self):
        self.assertEqual(evaluate_frame(84.99)["verdict"], Verdict.REVIEW)
        self.assertEqual(evaluate_frame(85.0)["verdict"], Verdict.REJECT)


class SessionRatioTests(unittest.TestCase):
    def session(self, scores):
        session = SessionState()
        for score in scores:
            session.add_frame(score)
        return session

    def test_half_reject_is_review_and_majority_reject_is_reject(self):
        self.assertEqual(self.session([90, 20]).get_final_verdict(), Verdict.REVIEW)
        self.assertEqual(self.session([90, 90, 20]).get_final_verdict(), Verdict.REJECT)

    def test_ten_percent_boundary_and_below(self):
        self.assertEqual(self.session([90] + [20] * 9).get_final_verdict(), Verdict.REVIEW)
        self.assertEqual(self.session([90] + [20] * 10).get_final_verdict(), Verdict.PASS)

    def test_counters_reset_when_a_sequence_breaks(self):
        session = self.session([90, 90, 50])
        self.assertEqual(session.reject_count, 0)
        self.assertEqual(session.pass_count, 0)
        session.add_frame(20)
        session.add_frame(20)
        self.assertEqual(session.pass_count, 2)
        self.assertEqual(session.total_frames, 5)
        self.assertEqual(session.scores, [90, 90, 50, 20, 20])


if __name__ == "__main__":
    unittest.main()
