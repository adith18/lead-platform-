from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from leads.models import Lead, Note, ActivityLog

User = get_user_model()


def make_user(username, role, password='Password!23'):
    user = User(username=username, email=f'{username}@test.com', role=role)
    user.set_password(password)
    user.save()
    return user


class AuthTests(APITestCase):
    def setUp(self):
        self.admin = make_user('admin1', 'ADMIN')
        self.member = make_user('member1', 'MEMBER')

    def test_login_returns_token_and_role(self):
        resp = self.client.post('/api/auth/login/', {'username': 'admin1', 'password': 'Password!23'})
        self.assertEqual(resp.status_code, 200)
        self.assertIn('access', resp.data)
        self.assertEqual(resp.data['user']['role'], 'ADMIN')

    def test_login_wrong_password_rejected(self):
        resp = self.client.post('/api/auth/login/', {'username': 'admin1', 'password': 'wrong'})
        self.assertEqual(resp.status_code, 401)

    def test_leads_list_requires_auth(self):
        resp = self.client.get('/api/leads/')
        self.assertEqual(resp.status_code, 401)

    def test_users_list_is_admin_only(self):
        self.client.force_authenticate(self.member)
        resp = self.client.get('/api/users/')
        self.assertEqual(resp.status_code, 403)

        self.client.force_authenticate(self.admin)
        resp = self.client.get('/api/users/')
        self.assertEqual(resp.status_code, 200)


class PermissionTests(APITestCase):
    """Server-side enforcement of admin vs member rules on lead objects."""

    def setUp(self):
        self.admin = make_user('admin2', 'ADMIN')
        self.member = make_user('member2', 'MEMBER')
        self.other_member = make_user('member3', 'MEMBER')
        self.lead = Lead.objects.create(name='Test Lead', email='lead@test.com', assigned_to=self.member)

    def test_member_can_update_own_assigned_lead_status(self):
        self.client.force_authenticate(self.member)
        resp = self.client.patch(f'/api/leads/{self.lead.id}/', {'status': 'CONTACTED'})
        self.assertEqual(resp.status_code, 200)
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.status, 'CONTACTED')

    def test_member_cannot_update_lead_not_assigned_to_them(self):
        self.client.force_authenticate(self.other_member)
        resp = self.client.patch(f'/api/leads/{self.lead.id}/', {'status': 'CONTACTED'})
        self.assertEqual(resp.status_code, 403)

    def test_member_cannot_reassign_a_lead(self):
        self.client.force_authenticate(self.member)
        resp = self.client.patch(
            f'/api/leads/{self.lead.id}/', {'assigned_to_id': str(self.other_member.id)}
        )
        self.assertEqual(resp.status_code, 400)

    def test_admin_can_reassign_a_lead(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.patch(
            f'/api/leads/{self.lead.id}/', {'assigned_to_id': str(self.other_member.id)}
        )
        self.assertEqual(resp.status_code, 200)
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.assigned_to_id, self.other_member.id)

    def test_member_cannot_delete_lead(self):
        self.client.force_authenticate(self.member)
        resp = self.client.delete(f'/api/leads/{self.lead.id}/')
        self.assertEqual(resp.status_code, 403)

    def test_admin_can_delete_lead(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.delete(f'/api/leads/{self.lead.id}/')
        self.assertEqual(resp.status_code, 204)
        self.assertFalse(Lead.objects.filter(id=self.lead.id).exists())


class CoreFlowTests(APITestCase):
    """End-to-end flows: public capture -> assignment -> status change -> notes -> activity trail."""

    def setUp(self):
        self.admin = make_user('admin3', 'ADMIN')
        self.member = make_user('member4', 'MEMBER')

    def test_public_lead_capture_flow(self):
        resp = self.client.post('/api/public/leads/', {
            'name': 'New Prospect', 'email': 'prospect@test.com', 'company': 'Prospect Co',
        })
        self.assertEqual(resp.status_code, 201)
        lead_id = resp.data['id']

        lead = Lead.objects.get(id=lead_id)
        self.assertEqual(lead.status, 'NEW')
        self.assertEqual(lead.source, 'public_form')
        self.assertEqual(ActivityLog.objects.filter(lead=lead, action='created').count(), 1)

        # A public submission cannot set status or assignment directly.
        resp2 = self.client.post('/api/public/leads/', {
            'name': 'Sneaky', 'email': 'sneaky@test.com', 'status': 'WON',
        })
        self.assertEqual(resp2.status_code, 201)
        self.assertEqual(Lead.objects.get(id=resp2.data['id']).status, 'NEW')

    def test_full_lead_lifecycle_flow(self):
        # 1. Public capture
        create_resp = self.client.post('/api/public/leads/', {'name': 'Lifecycle Lead', 'email': 'lc@test.com'})
        lead_id = create_resp.data['id']

        # 2. Admin assigns it to a member
        self.client.force_authenticate(self.admin)
        assign_resp = self.client.patch(f'/api/leads/{lead_id}/', {'assigned_to_id': str(self.member.id)})
        self.assertEqual(assign_resp.status_code, 200)

        # 3. Member moves it through the pipeline and adds a timestamped note
        self.client.force_authenticate(self.member)
        status_resp = self.client.patch(f'/api/leads/{lead_id}/', {'status': 'CONTACTED'})
        self.assertEqual(status_resp.status_code, 200)

        note_resp = self.client.post(f'/api/leads/{lead_id}/notes/', {'body': 'Called, left voicemail.'})
        self.assertEqual(note_resp.status_code, 201)
        self.assertIn('created_at', note_resp.data)

        # 4. Activity trail reflects created -> assigned -> status_changed -> note_added, in order
        activity_resp = self.client.get(f'/api/leads/{lead_id}/activity/')
        actions = [a['action'] for a in activity_resp.data]
        self.assertEqual(actions, ['created', 'assigned', 'status_changed', 'note_added'])

    def test_pagination_and_filtering(self):
        for i in range(15):
            Lead.objects.create(name=f'Lead {i}', email=f'lead{i}@test.com', status='NEW')
        Lead.objects.create(name='Won Lead', email='won@test.com', status='WON')

        self.client.force_authenticate(self.admin)

        page1 = self.client.get('/api/leads/?page=1')
        self.assertEqual(page1.status_code, 200)
        self.assertEqual(page1.data['count'], 16)
        self.assertEqual(len(page1.data['results']), 10)  # PAGE_SIZE
        self.assertIsNotNone(page1.data['next'])

        filtered = self.client.get('/api/leads/?status=WON')
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(filtered.data['count'], 1)
        self.assertEqual(filtered.data['results'][0]['name'], 'Won Lead')

    def test_search_filter(self):
        Lead.objects.create(name='Alice Searchable', email='alice@uniqueco.com', status='NEW')
        Lead.objects.create(name='Bob Other', email='bob@other.com', status='NEW')
        self.client.force_authenticate(self.admin)

        resp = self.client.get('/api/leads/?search=uniqueco')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['count'], 1)
        self.assertEqual(resp.data['results'][0]['name'], 'Alice Searchable')

    def test_lead_not_found_returns_404(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.get('/api/leads/00000000-0000-0000-0000-000000000000/')
        self.assertEqual(resp.status_code, 404)
