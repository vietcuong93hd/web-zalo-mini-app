import unittest
from agent.briefing import build_brief


class BriefingTests(unittest.TestCase):
    def test_prioritizes_real_outreach_and_excludes_admin_notices(self):
        brief = build_brief({'approvals': [
            {'id': 1, 'kind': 'other', 'status': 'approved'},
            {'id': 2, 'kind': 'message', 'status': 'failed'},
            {'id': 3, 'kind': 'message', 'status': 'approved'},
            {'id': 4, 'kind': 'post', 'status': 'pending'},
        ]})
        actions = brief['next_actions']
        self.assertEqual(actions[0]['action'], 'send_approved')
        self.assertEqual(actions[0]['ids'], [3])
        self.assertEqual(actions[1]['ids'], [2])
        self.assertEqual(brief['outreach_counts']['approved'], 1)

    def test_empty_state_still_checks_inbound_before_research(self):
        actions = build_brief({})['next_actions']
        self.assertEqual([a['action'] for a in actions], ['check_website_leads', 'research'])


if __name__ == '__main__':
    unittest.main()
