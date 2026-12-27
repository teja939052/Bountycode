# Integration reconciliation

PR #35 is the canonical newer founder-vision integration. PR #33's bounded preference policy is extracted from the current planner unchanged and covered by its regression suite. The older DailyLearningMission table/service/client are intentionally not added: the new daily_reservations implementation uses the existing LearningSession table, a single planner and no duplicate reservation writers. Retain PR #33 for review of any behavior not covered by #35; do not blindly apply its migration. Existing evidence/retest policy and content release checks remain mandatory.

PR #38's setup cleanup and #37's recovery arcade are integrated in this branch, with newer security and CI settings retained. No production database changes or release from this integration. All verification is still mandatory.
