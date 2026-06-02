from __future__ import annotations


class AlchemyEngine:
    STAGES = ["calcination", "dissolution", "separation", "conjunction",
              "fermentation", "distillation", "coagulation"]

    def stage_progress(self) -> dict:
        return {stage: 0.0 for stage in self.STAGES}
