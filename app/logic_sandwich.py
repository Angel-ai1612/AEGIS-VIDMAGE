from enum import Enum

class Verdict(str, Enum):
    PASS = "PASS"
    REJECT = "REJECT"
    REVIEW = "REVIEW"

def evaluate_frame(fraud_score: float) -> dict:
    """
    The Logic Sandwich: Deterministic rules wrapping the AI.
    AI is the 'meat', these rules are the 'bread' that protects the user.
    """
    # Rule 1: Extreme confidence = Auto decision
    if fraud_score >= 85.0:
        return {
            "verdict": Verdict.REJECT,
            "reason": "High confidence synthetic face detected.",
            "threshold_applied": "> 85%"
        }
    elif fraud_score <= 30.0:
        return {
            "verdict": Verdict.PASS,
            "reason": "Low risk, authentic face detected.",
            "threshold_applied": "< 30%"
        }
    else:
        # Rule 2: The Grey Zone - Human review required
        return {
            "verdict": Verdict.REVIEW,
            "reason": "Ambiguous score. Requires manual compliance review.",
            "threshold_applied": "30% - 85%"
        }

# Advanced: Consecutive frame check (we will use this in Week 3)
class SessionState:
    def __init__(self):
        self.reject_count = 0
        self.pass_count = 0
        self.total_frames = 0
        self.scores = []

    def add_frame(self, score: float):
        self.total_frames += 1
        self.scores.append(score)
        
        verdict_obj = evaluate_frame(score)
        
        # Consecutive rule: If 3 frames in a row are REJECT, lock it.
        if verdict_obj["verdict"] == Verdict.REJECT:
            self.reject_count += 1
            self.pass_count = 0
        else:
            self.reject_count = 0
            
        if verdict_obj["verdict"] == Verdict.PASS:
            self.pass_count += 1
        else:
            self.pass_count = 0
            
        return verdict_obj

    def get_final_verdict(self):
        # If more than 50% of frames are reject, final verdict is REJECT
        reject_ratio = sum(1 for s in self.scores if s >= 85) / len(self.scores) if self.scores else 0
        if reject_ratio > 0.5:
            return Verdict.REJECT
        elif reject_ratio < 0.1:
            return Verdict.PASS
        return Verdict.REVIEW