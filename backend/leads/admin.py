from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Lead, Note, ActivityLog


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'role', 'is_staff')
    fieldsets = UserAdmin.fieldsets + (('Role', {'fields': ('role',)}),)


class NoteInline(admin.TabularInline):
    model = Note
    extra = 0
    readonly_fields = ('author', 'created_at')


class ActivityInline(admin.TabularInline):
    model = ActivityLog
    extra = 0
    readonly_fields = ('actor', 'action', 'detail', 'created_at')
    can_delete = False


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'status', 'assigned_to', 'source', 'created_at')
    list_filter = ('status', 'source')
    search_fields = ('name', 'email', 'company')
    inlines = [NoteInline, ActivityInline]


admin.site.register(Note)
admin.site.register(ActivityLog)
