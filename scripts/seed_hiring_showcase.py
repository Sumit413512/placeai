"""Compatibility CLI wrapper for the synthetic PlaceAI hiring showcase.

The implementation lives in app.demo_showcase so the platform administrator can
use the same protected seeder in the serverless application.
"""
from app.demo_showcase import (
    CANDIDATE_COUNT,
    DEMO_SCORE_PREFIX,
    build_demo_candidate,
    build_demo_resume_pdf,
    calculate_demo_score,
    demo_outcome_for_rank,
    main,
    seed_showcase,
)

if __name__ == "__main__":
    raise SystemExit(main())
