# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import Command
from odoo.addons.survey.tests import common
from odoo.tests.common import HttpCase
from odoo.tests.common import users


class TestSurveyControllerShowVotes(common.TestSurveyCommon, HttpCase):
    @users('survey_manager')
    def test_survey_show_votes(self):
        """ Check that the submit route for a scoring after page survey is returning the
        accurate correct answers depending on the survey layout and the active page questions.
        The correct answers of the inactive conditional questions shouldn't be returned.
        """
        survey = self.env['survey.survey'].create({
            'title': 'When can you come?',
            'participants_can_see_votes': True,
            'access_mode': 'public',
        })
        (
            choice_1, choice_2, choice_3,
            simple_choice_1, simple_choice_2,
        ) = self.env['survey.question.answer'].create([
            {'value': '14h00 - 15:00'},
            {'value': '15:00 - 16:00'},
            {'value': '16:00 - 17:00'},
            {'value': 'Yes'},
            {'value': 'No'},
        ])
        q1, q2 = self.env['survey.question'].create([{
            'survey_id': survey.id,
            'title': 'When can you come?',
            'sequence': 2,
            'question_type': 'multiple_choice',
            'suggested_answer_ids': [Command.set((choice_1 | choice_2 | choice_3).ids)],
            'constr_mandatory': False,
        }, {
            'survey_id': survey.id,
            'title': 'Are you sure?',
            'sequence': 3,
            'question_type': 'simple_choice',
            'suggested_answer_ids': [Command.set((simple_choice_1 | simple_choice_2).ids)],
            'constr_mandatory': False,
        }])
        pages = [
            {'is_page': True, 'question_type': False, 'sequence': 1, 'title': 'Page 0', 'survey_id': survey.id},
            {'is_page': True, 'question_type': False, 'sequence': 4, 'title': 'Page 1', 'survey_id': survey.id},
        ]

        # q1_correct_answer = {str(q1.id): [a_q1_correct.id]}
        cases = [
            ('page_per_question', []),
            ('page_per_question', [choice_1]),
            ('page_per_question', [choice_1, choice_2]),
            ('page_per_question', [choice_1, choice_2, choice_3]),
            ('one_page', []), # skipping gives answers for active questions (q2 and q3 conditional questions are inactive)
            ('one_page', [choice_2]),
            ('one_page', [choice_2, choice_3]),
            # page0 contains q1 and q2, page1 contains q3
            ('page_per_section', []),
            ('page_per_section', [choice_2]),
            ('page_per_section', [choice_1, choice_3]),
        ]

        for case_index, (layout, answer_q1) in enumerate(cases):
            with self.subTest(case_index=case_index, layout=layout):
                survey.questions_layout = layout
                if layout == 'page_per_section':
                    page0, _ = self.env['survey.question'].create(pages)

                response = self._access_start(survey.sudo())
                user_input = self.env['survey.user_input'].sudo().search([('access_token', '=', response.url.split('/')[-1])])
                answer_token = user_input.access_token

                r = self._access_page(survey.sudo(), answer_token)
                self.assertResponse(r, 200)
                csrf_token = self._find_csrf_token(response.text)

                r = self._access_begin(survey.sudo(), answer_token)
                self.assertResponse(r, 200)

                post_data = {'csrf_token': csrf_token, 'token': answer_token}
                post_data[q1.id] = [a.id for a in answer_q1] if answer_q1 else answer_q1
                if layout == 'page_per_question':
                    post_data['question_id'] = q1.id
                elif layout == 'page_per_section':
                    post_data['page_id'] = page0.id

                # Submit answers and check the submit route is returning the accurate correct answers
                response = self._access_submit(survey.sudo(),  answer_token, post_data)
                self.assertResponse(response, 200)
                import pdb; pdb.set_trace()
                self.assertEqual(response.json()['result'][0], [])

                user_input.invalidate_recordset() # TDE note: necessary as lots of sudo in controllers messing with cache
