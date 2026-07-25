from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdmin(BasePermission):
    """Full access, admins only (e.g. user management, deleting leads)."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'ADMIN')


class LeadPermission(BasePermission):
    """
    Object-level rule for leads:
      - Admins: full access to every lead (read, update status, reassign, delete).
      - Members: may read any lead, but may only update a lead (status/notes)
        that is assigned to them. Members can never reassign a lead or delete one.
    """

    def has_permission(self, request, view):
        # Both roles may list/retrieve/create leads or add notes; object-level
        # checks below narrow write access for members.
        if not (request.user and request.user.is_authenticated):
            return False
        if view.action == 'destroy' and request.user.role != 'ADMIN':
            return False
        return True

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        if request.user.role == 'ADMIN':
            return True

        # MEMBER: can only modify a lead that is assigned to them,
        # and can never change the assignment field (enforced in the view/serializer).
        return obj.assigned_to_id == request.user.id
