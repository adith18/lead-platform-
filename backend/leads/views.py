from django.contrib.auth import get_user_model
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, generics, status, filters
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Lead, Note, ActivityLog
from .serializers import (
    LeadListSerializer, LeadDetailSerializer, PublicLeadCreateSerializer,
    NoteSerializer, ActivityLogSerializer, UserSerializer,
)
from .filters import LeadFilter
from .permissions import LeadPermission, IsAdmin

User = get_user_model()


class LoginView(TokenObtainPairView):
    """POST /api/auth/login/ {username, password} -> {access, refresh, user}.
    Embeds the user's role/profile in the response so the frontend doesn't
    need a second round trip just to know who's signed in."""

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            user = User.objects.get(username=request.data.get('username'))
            response.data['user'] = UserSerializer(user).data
        return response


class MeView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class PublicLeadCreateView(generics.CreateAPIView):
    """POST /api/public/leads/ — the public capture form. No auth required."""
    queryset = Lead.objects.all()
    serializer_class = PublicLeadCreateSerializer
    permission_classes = [AllowAny]
    throttle_classes = [AnonRateThrottle]

    def perform_create(self, serializer):
        lead = serializer.save(source='public_form')
        ActivityLog.objects.create(lead=lead, actor=None, action='created', detail='Captured via public form')


class LeadViewSet(viewsets.ModelViewSet):
    """
    /api/leads/             GET (list, paginated + filterable), POST (create)
    /api/leads/{id}/        GET, PATCH, DELETE (delete: admin only)
    /api/leads/{id}/notes/  GET list notes, POST add a timestamped note
    /api/leads/{id}/activity/ GET the audit trail
    """
    permission_classes = [LeadPermission]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = LeadFilter
    search_fields = ['name', 'email', 'company']
    ordering_fields = ['created_at', 'updated_at', 'status', 'name']
    ordering = ['-created_at']

    def get_queryset(self):
        return Lead.objects.select_related('assigned_to').prefetch_related(
            'notes__author', 'activities__actor'
        ).all()

    def get_serializer_class(self):
        if self.action == 'list':
            return LeadListSerializer
        return LeadDetailSerializer

    def perform_create(self, serializer):
        lead = serializer.save(source='internal')
        ActivityLog.objects.create(
            lead=lead, actor=self.request.user, action='created', detail='Created internally'
        )

    def perform_update(self, serializer):
        lead = self.get_object()
        old_status = lead.status
        old_assignee = lead.assigned_to_id
        updated = serializer.save()

        if updated.status != old_status:
            ActivityLog.objects.create(
                lead=updated, actor=self.request.user, action='status_changed',
                detail=f"{old_status} -> {updated.status}",
            )
        if updated.assigned_to_id != old_assignee:
            new_name = updated.assigned_to.username if updated.assigned_to else 'Unassigned'
            ActivityLog.objects.create(
                lead=updated, actor=self.request.user, action='assigned',
                detail=f"Assigned to {new_name}",
            )

    def perform_destroy(self, instance):
        # Only admins reach here — enforced in LeadPermission.has_permission.
        instance.delete()

    @action(detail=True, methods=['get', 'post'], permission_classes=[LeadPermission])
    def notes(self, request, pk=None):
        lead = self.get_object()

        if request.method == 'GET':
            serializer = NoteSerializer(lead.notes.all(), many=True)
            return Response(serializer.data)

        # POST: members may only add notes to leads assigned to them (admins: any lead)
        if request.user.role != 'ADMIN' and lead.assigned_to_id != request.user.id:
            return Response(
                {'error': 'You may only add notes to leads assigned to you.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = NoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        note = serializer.save(lead=lead, author=request.user)
        ActivityLog.objects.create(
            lead=lead, actor=request.user, action='note_added', detail=note.body[:200]
        )
        return Response(NoteSerializer(note).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def activity(self, request, pk=None):
        lead = self.get_object()
        serializer = ActivityLogSerializer(lead.activities.all(), many=True)
        return Response(serializer.data)


class UserListView(generics.ListAPIView):
    """GET /api/users/ — admin only. Populates the assignment dropdown."""
    queryset = User.objects.all().order_by('username')
    serializer_class = UserSerializer
    permission_classes = [IsAdmin]
