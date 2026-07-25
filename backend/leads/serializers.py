from django.contrib.auth import get_user_model
from rest_framework import serializers
from .models import Lead, Note, ActivityLog

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role']
        read_only_fields = ['id']


class NoteSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)

    class Meta:
        model = Note
        fields = ['id', 'lead', 'author', 'body', 'created_at']
        read_only_fields = ['id', 'author', 'lead', 'created_at']


class ActivityLogSerializer(serializers.ModelSerializer):
    actor = UserSerializer(read_only=True)

    class Meta:
        model = ActivityLog
        fields = ['id', 'lead', 'actor', 'action', 'detail', 'created_at']
        read_only_fields = fields


class LeadListSerializer(serializers.ModelSerializer):
    """Lightweight representation used for the paginated list endpoint."""
    assigned_to = UserSerializer(read_only=True)

    class Meta:
        model = Lead
        fields = [
            'id', 'name', 'email', 'phone', 'company', 'status',
            'assigned_to', 'source', 'created_at', 'updated_at',
        ]


class LeadDetailSerializer(serializers.ModelSerializer):
    """Full representation including notes and activity trail."""
    assigned_to = UserSerializer(read_only=True)
    assigned_to_id = serializers.PrimaryKeyRelatedField(
        source='assigned_to', queryset=User.objects.all(), write_only=True,
        required=False, allow_null=True,
    )
    notes = NoteSerializer(many=True, read_only=True)
    activities = ActivityLogSerializer(many=True, read_only=True)

    class Meta:
        model = Lead
        fields = [
            'id', 'name', 'email', 'phone', 'company', 'message', 'source',
            'status', 'assigned_to', 'assigned_to_id', 'created_at', 'updated_at',
            'notes', 'activities',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'source']

    def validate(self, attrs):
        request = self.context['request']
        user = request.user

        # Members can never reassign a lead, even to themselves, regardless of
        # what has_object_permission already allowed for status changes.
        if 'assigned_to' in attrs and user.role != 'ADMIN':
            raise serializers.ValidationError(
                {'assigned_to_id': 'Only admins may assign or reassign leads.'}
            )
        return attrs


class PublicLeadCreateSerializer(serializers.ModelSerializer):
    """Used by the unauthenticated public capture form. No status/assignment fields exposed."""

    class Meta:
        model = Lead
        fields = ['id', 'name', 'email', 'phone', 'company', 'message']
        read_only_fields = ['id']

    def validate_name(self, value):
        if not value.strip():
            raise serializers.ValidationError('Name cannot be blank.')
        return value.strip()
