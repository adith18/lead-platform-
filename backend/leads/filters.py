import django_filters
from .models import Lead


class LeadFilter(django_filters.FilterSet):
    status = django_filters.ChoiceFilter(choices=Lead.Status.choices)
    assigned_to = django_filters.UUIDFilter(field_name='assigned_to_id')
    unassigned = django_filters.BooleanFilter(method='filter_unassigned')
    created_after = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')

    class Meta:
        model = Lead
        fields = ['status', 'assigned_to', 'unassigned', 'created_after', 'created_before']

    def filter_unassigned(self, queryset, name, value):
        if value:
            return queryset.filter(assigned_to__isnull=True)
        return queryset.filter(assigned_to__isnull=False)
