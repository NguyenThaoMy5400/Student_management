from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Enforce role-based access control on class-based views."""

    required = 'is_admin_role'

    def test_func(self):
        return bool(getattr(self.request.user, self.required, False))
