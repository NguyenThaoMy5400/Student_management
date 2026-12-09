from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class MyUserAdmin(UserAdmin):
    list_display = ('username', 'first_name', 'last_name', 'email', 'role', 'is_staff')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active')
    fieldsets = UserAdmin.fieldsets + (('Vai trò', {'fields': ('role',)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (('Vai trò', {'fields': ('role',)}),)
