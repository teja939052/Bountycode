from dataclasses import replace
from datetime import date, timedelta
import random
import unittest

from app.services.preparation_schedule import *
from app.services.adaptive_action_planner import score_action

DAY = date(2026, 12, 3)


def item(i, skill='loops', domain='programming', kind='lesson', duration=15, **kw):
    return Candidate(str(i), skill, domain, kind, f'content:{i}', 'v1', duration, kw.pop('trust_status','TRUSTED'), kw.pop('serving_status','PUBLISHED'), kw.pop('prerequisites_met',True), kw.pop('available',True), kw.pop('quality',.9), kw.pop('difficulty_fit',.9), **kw)


def ctx(budget=60, evidence=None, **kw):
    return PlanningContext(DAY,budget,kw.pop('language','python'), {'loops': SkillEvidence(.4,5),'sql': SkillEvidence(.4,5),'ratios': SkillEvidence(.4,5)} if evidence is None else evidence, **kw)


def plan(c, items):
    return schedule_day(c, items, score_action=score_action)


class PlannerTests(unittest.TestCase):
    def test_budget_scaling(self):
        pool = [item(i, ['loops','sql','ratios'][i%3], ['programming','sql','aptitude'][i%3]) for i in range(30)]
        for budget in (0, 10, 60, 90, 180, 360):
            with self.subTest(budget=budget):
                p = plan(ctx(budget), pool)
                self.assertEqual(p.scheduled_minutes, budget//15*15)
                self.assertEqual(p.scheduled_minutes+p.unallocated_minutes,budget)
    def test_trust_and_publish(self):
        p = plan(ctx(), [item(1,trust_status='HUMAN_REVIEWED'),item(2,serving_status='QUARANTINED'),item(3)])
        self.assertEqual([m.action_id for m in p.missions],['3'])
    def test_prerequisites(self):
        p = plan(ctx(),[item(1,prerequisites_met=False),item(2,kind='diagnostic',prerequisites_met=False)])
        self.assertEqual([m.action_id for m in p.missions],['2'])
    def test_language_filter(self):
        p = plan(ctx(),[item(1,language='java'),item(2,language='python'),item(3,skill='sql',domain='sql')])
        self.assertEqual({m.action_id for m in p.missions},{'2','3'})
    def test_unknown_not_zero(self):
        p = plan(ctx(evidence={}),[item(1,kind='practice'),item(2,kind='diagnostic')])
        self.assertEqual(p.next_action_id,'2')
        self.assertIn('insufficient',p.missions[0].reason[0])
    def test_company_changes_order(self):
        pool=[item(1),item(2,skill='sql',domain='sql')]
        for skill,expected in [('loops','1'),('sql','2')]:
            t=Target('company','role',DAY+timedelta(days=10),{skill:1})
            self.assertEqual(plan(ctx(15,targets=(t,)),pool).next_action_id,expected)
    def test_deadline_changes_order(self):
        pool=[item(1),item(2,skill='sql',domain='sql')]
        a=Target('a','role',DAY+timedelta(days=90),{'loops':1})
        b=Target('b','role',DAY+timedelta(days=1),{'sql':1})
        self.assertEqual(plan(ctx(15,targets=(a,b)),pool).next_action_id,'2')
        self.assertEqual(plan(ctx(15,targets=(replace(a,deadline=DAY),replace(b,deadline=DAY+timedelta(days=90)))),pool).next_action_id,'1')
    def test_evidence_changes_order(self):
        pool=[item(1),item(2,skill='sql',domain='sql')]
        p=plan(ctx(15,evidence={'loops':SkillEvidence(.95,10),'sql':SkillEvidence(.2,10)}),pool)
        self.assertEqual(p.next_action_id,'2')
    def test_due_repair_first(self):
        p=plan(ctx(15),[item(1),item(2,kind='repair',obligation_id='r1',repair_urgency=.95)])
        self.assertEqual(p.next_action_id,'2')
    def test_review_requires_identity(self):
        with self.assertRaises(ValueError): item(1,kind='review')
    def test_replan_preserves_completed_and_active(self):
        done=ExistingMission('1','lesson','content:1','programming','loops','completed',20)
        active=ExistingMission('2','lesson','content:2','programming','loops','in_progress',15)
        p=plan(ctx(60,existing=(done,active)),[item(i) for i in range(1,8)])
        self.assertEqual(p.next_action_id,'2')
        self.assertEqual(p.existing,(done,active))
        self.assertEqual(p.accounted_minutes,35)
        self.assertEqual(p.scheduled_minutes,15)
        self.assertEqual(p.unallocated_minutes,10)
    def test_reduced_budget(self):
        done=ExistingMission('1','lesson','content:1','programming','loops','completed',30)
        p=plan(ctx(20,existing=(done,)),[item(2)])
        self.assertEqual(p.over_budget_minutes,10)
        self.assertEqual(p.missions,())
    def test_no_duplicate_content_across_kinds(self):
        a=item(1); b=replace(item(2,kind='practice'),content_id=a.content_id)
        self.assertEqual(len(plan(ctx(),[a,b]).missions),1)
    def test_no_duplicate_obligation(self):
        a=item(1,kind='repair',obligation_id='r');b=item(2,kind='repair',obligation_id='r')
        self.assertEqual(len(plan(ctx(),[a,b]).missions),1)
    def test_no_filler(self):
        p=plan(ctx(360),[item(1)])
        self.assertEqual(p.unallocated_minutes,345)
        self.assertEqual(len(p.missions),1)
    def test_low_quality_unavailable(self):
        p=plan(ctx(),[item(1,quality=.1),item(2,available=False)])
        self.assertEqual(p.missions,())
        self.assertEqual(len(p.excluded),2)
    def test_determinism(self):
        pool=[item(i) for i in range(12)]
        p=plan(ctx(),pool)
        random.Random(5).shuffle(pool)
        self.assertEqual(p,plan(ctx(),pool))
    def test_domain_diversity(self):
        p=plan(ctx(45),[item(1),item(2),item(3),item(4,skill='sql',domain='sql'),item(5,skill='ratios',domain='aptitude')])
        self.assertEqual({m.domain for m in p.missions},{'programming','sql','aptitude'})
    def test_parallel_policy_is_opt_in_and_preserves_urgency(self):
        pool = [item(1), item(2, skill="sql", domain="sql"),
                item(3, skill="ratios", domain="aptitude"),
                item(4, kind="repair", obligation_id="r", repair_urgency=.95),
                item(5, domain="aptitude", trust_status="UNVERIFIED"),
                item(6, domain="sql", prerequisites_met=False)]
        base = plan(ctx(60), pool)
        parallel = plan(ctx(60, parallel_curriculum=True), pool)
        self.assertEqual(base.policy_version, POLICY_VERSION)
        self.assertEqual(parallel.policy_version, PARALLEL_POLICY_VERSION)
        self.assertEqual(parallel.next_action_id, "4")
        self.assertEqual({m.action_id for m in parallel.missions}, {"1", "2", "3", "4"})
        self.assertEqual(parallel.scheduled_minutes, 60)
        self.assertEqual(plan(ctx(30, parallel_curriculum=True), pool), plan(ctx(30), pool))

    def test_parallel_preview_comparison_prefers_breadth_without_forcing(self):
        # Same synthetic learner and candidate snapshot; opt-in policy changes
        # ranking only, not eligibility or budget. No efficacy claim.
        pool = [item("a", skill="a", domain="java"),
                item("b", skill="b", domain="coding"),
                item("c", skill="c", domain="dsa"),
                item("z", skill="z", domain="aptitude")]
        base = plan(ctx(45, evidence={}), pool)
        preview = plan(ctx(45, evidence={}, parallel_curriculum=True), pool)
        self.assertNotIn("z", {m.action_id for m in base.missions})
        self.assertIn("z", {m.action_id for m in preview.missions})
        self.assertEqual(preview.scheduled_minutes, 45)
        self.assertEqual(preview, plan(ctx(45, evidence={}, parallel_curriculum=True), list(reversed(pool))))
        only_technical = plan(ctx(60, evidence={}, parallel_curriculum=True), pool[:3])
        self.assertEqual(only_technical.unallocated_minutes, 15)

    def test_validation(self):
        for value in (-1,True,1.5,721):
            with self.subTest(value=value),self.assertRaises(ValueError): ctx(value)
        with self.assertRaises(ValueError): SkillEvidence(.3,0)
        with self.assertRaises(ValueError): plan(ctx(),[item(1),item(1)])
    def test_random_budget_invariants(self):
        rng=random.Random(42)
        for _ in range(100):
            budget=rng.randint(0,720)
            pool=[item(i, duration=rng.randint(5,45)) for i in range(rng.randint(0,60))]
            p=plan(ctx(budget),pool)
            self.assertLessEqual(p.scheduled_minutes,budget)
            self.assertEqual(p.scheduled_minutes+p.unallocated_minutes,budget)
            self.assertEqual(len({m.content_id for m in p.missions}),len(p.missions))

if __name__ == '__main__': unittest.main()
