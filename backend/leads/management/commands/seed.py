from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from leads.models import Lead, Note, ActivityLog

User = get_user_model()


class Command(BaseCommand):
    help = "Seed the database with demo admin/member users and sample leads."

    def handle(self, *args, **options):
        admin, created = User.objects.get_or_create(
            username='admin',
            defaults={'email': 'admin@digitalheroes.demo', 'role': 'ADMIN',
                      'is_staff': True, 'is_superuser': True, 'first_name': 'Ada', 'last_name': 'Admin'},
        )
        if created:
            admin.set_password('Admin!2345')
            admin.save()
            self.stdout.write(self.style.SUCCESS('Created admin user (admin / Admin!2345)'))

        member, created = User.objects.get_or_create(
            username='member',
            defaults={'email': 'member@digitalheroes.demo', 'role': 'MEMBER',
                      'first_name': 'Max', 'last_name': 'Member'},
        )
        if created:
            member.set_password('Member!2345')
            member.save()
            self.stdout.write(self.style.SUCCESS('Created member user (member / Member!2345)'))

        if not Lead.objects.exists():
            samples = [
                dict(name='Priya Nair', email='priya@acme.com', company='Acme Corp',
                     phone='555-0101', message='Interested in the enterprise plan.',
                     status='NEW', assigned_to=None),
                dict(name='Tom Becker', email='tom@northwind.com', company='Northwind',
                     phone='555-0102', message='Wants a demo next week.',
                     status='CONTACTED', assigned_to=member),
                dict(name='Lena Fischer', email='lena@globex.com', company='Globex',
                     phone='555-0103', message='Comparing us against a competitor.',
                     status='QUALIFIED', assigned_to=member),
                dict(name='Carlos Ruiz', email='carlos@initech.com', company='Initech',
                     phone='555-0104', message='Budget approved, sending contract.',
                     status='PROPOSAL', assigned_to=admin),
                dict(name='Grace Lee', email='grace@umbrella.com', company='Umbrella Inc',
                     phone='555-0105', message='Signed! Onboarding starts Monday.',
                     status='WON', assigned_to=admin),
            ]
            for s in samples:
                assignee = s.pop('assigned_to')
                lead = Lead.objects.create(assigned_to=assignee, source='public_form', **s)
                ActivityLog.objects.create(lead=lead, actor=None, action='created', detail='Captured via public form')
                if assignee:
                    ActivityLog.objects.create(
                        lead=lead, actor=admin, action='assigned', detail=f'Assigned to {assignee.username}'
                    )
                    Note.objects.create(lead=lead, author=assignee, body='Left a voicemail, will follow up.')
                    ActivityLog.objects.create(lead=lead, actor=assignee, action='note_added',
                                                detail='Left a voicemail, will follow up.')
            self.stdout.write(self.style.SUCCESS(f'Created {len(samples)} sample leads.'))

        self.stdout.write(self.style.SUCCESS('Seed complete.'))
