# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import Command
from odoo.addons.survey.tests import common
from odoo.tests.common import HttpCase
from odoo.tests.common import users


class TestSurveyShowVoteCounts(common.TestSurveyCommon, HttpCase):

    def test_show_votes_count(self):
        """Test if the survey displays the count of votes for multiple-choice questions/answers
        when participants_can_see_votes is set to True."""
        with self.with_user('survey_manager'):
            # Step 1: Create a survey with participants_can_see_votes set to True
            survey = self.env['survey.survey'].create({
                'title': 'What is your favorite color?',
                'participants_can_see_votes': True,
                'access_mode': 'public',
                'users_login_required': False,
            })

            # Step 2: Create multiple-choice answers for a question
            answer_1, answer_2, answer_3 = self.env['survey.question.answer'].create([
                {'value': 'Red'},
                {'value': 'Blue'},
                {'value': 'Green'},
            ])

            # Create the multiple-choice question
            question = self.env['survey.question'].create({
                'survey_id': survey.id,
                'title': 'Choose your favorite color:',
                'question_type': 'multiple_choice',
                'suggested_answer_ids': [Command.set((answer_1 | answer_2 | answer_3).ids)],
                'constr_mandatory': False,
            })
        user = self.env['res.users'].search([('login', '=', 'survey_manager')])
        # Step 3: Simulate participant responses
        # First participant
        import pdb; pdb.set_trace()
        response1 = self._access_start(survey)
        # res= self.url_open('/survey/start/%s' % survey.access_token)
        import pdb; pdb.set_trace()
        user_input1 = self.env['survey.user_input'].sudo().search([('access_token', '=', response1.url.split('/')[-1])])
        answer_token1 = user_input1.access_token

        post_data1 = {'csrf_token': self._find_csrf_token(response1.text), 'token': answer_token1,
                      question.id: [answer_1.id]}
        self._access_submit(survey.sudo(), answer_token1, post_data1)

        # Second participant
        response2 = self._access_start(survey.sudo())
        user_input2 = self.env['survey.user_input'].sudo().search([('access_token', '=', response2.url.split('/')[-1])])
        answer_token2 = user_input2.access_token

        post_data2 = {'csrf_token': self._find_csrf_token(response2.text), 'token': answer_token2,
                      question.id: [answer_1.id, answer_2.id]}
        self._access_submit(survey.sudo(), answer_token2, post_data2)

        # Third participant
        response3 = self._access_start(survey.sudo())
        user_input3 = self.env['survey.user_input'].sudo().search([('access_token', '=', response3.url.split('/')[-1])])
        answer_token3 = user_input3.access_token

        post_data3 = {'csrf_token': self._find_csrf_token(response3.text), 'token': answer_token3,
                      question.id: [answer_3.id]}
        self._access_submit(survey.sudo(), answer_token3, post_data3)

        # # Step 4: Verify if the votes are counted correctly
        # # Fetch the answers and check the vote counts
        # answer_1_votes = self.env['survey.question.answer'].browse(answer_1.id).votes
        # answer_2_votes = self.env['survey.question.answer'].browse(answer_2.id).votes
        # answer_3_votes = self.env['survey.question.answer'].browse(answer_3.id).votes
        #
        # self.assertEqual(answer_1_votes, 2, "The count of votes for 'Red' should be 2.")
        # self.assertEqual(answer_2_votes, 1, "The count of votes for 'Blue' should be 1.")
        # self.assertEqual(answer_3_votes, 1, "The count of votes for 'Green' should be 1.")
        #

        # Step 4: Fetch the survey page and check if the votes are displayed correctly
        response = self.url_open('/survey/%s/%s' % survey.access_token, answer_token1)
        self.assertResponse(response, 200)

        # Check the vote counts displayed in the page
        page_content = response.text
        import pdb; pdb.set_trace()
        self.assertIn('Red (2 votes)', page_content, "The count of votes for 'Red' should be displayed as 2.")
        self.assertIn('Blue (1 vote)', page_content, "The count of votes for 'Blue' should be displayed as 1.")
        self.assertIn('Green (1 vote)', page_content, "The count of votes for 'Green' should be displayed as 1.")
