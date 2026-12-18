"""Train all offline IE models (review TF-IDF+SVC, skill CRF)."""

from __future__ import annotations

import json

from govah.ml.train_review_ie import train_review_ie
from govah.ml.train_skill_crf import train_skill_crf


def main() -> dict:
    review = train_review_ie(prepare=True)
    skill = train_skill_crf()
    out = {"review_ie": review, "skill_crf": skill}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return out


if __name__ == "__main__":
    main()
