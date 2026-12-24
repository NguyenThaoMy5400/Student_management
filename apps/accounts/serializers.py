from django.contrib.auth import authenticate
from rest_framework import serializers
from .models import User


class UserSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source="get_role_display", read_only=True)
    student_code = serializers.SerializerMethodField()
    student_profile_id = serializers.SerializerMethodField()
    lecturer_code = serializers.SerializerMethodField()
    lecturer_profile_id = serializers.SerializerMethodField()
    has_history = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "full_name",
            "email",
            "role",
            "role_display",
            "is_active",
            "is_superuser",
            "date_joined",
            "last_login",
            "student_code",
            "student_profile_id",
            "lecturer_code",
            "lecturer_profile_id",
            "has_history",
        ]
        read_only_fields = ["id", "is_superuser", "date_joined", "last_login"]

    def get_student_code(self, obj):
        profile = getattr(obj, "student_profile", None)
        return profile.student_code if profile else None

    def get_student_profile_id(self, obj):
        profile = getattr(obj, "student_profile", None)
        return profile.id if profile else None

    def get_lecturer_code(self, obj):
        profile = getattr(obj, "lecturer_profile", None)
        return profile.lecturer_code if profile else None

    def get_lecturer_profile_id(self, obj):
        profile = getattr(obj, "lecturer_profile", None)
        return profile.id if profile else None

    def get_has_history(self, obj):
        if obj.is_superuser:
            return True
        if hasattr(obj, "student_profile") and obj.student_profile.enrollments.exists():
            return True
        if hasattr(obj, "lecturer_profile") and obj.lecturer_profile.assigned_subjects.exists():
            return True
        if obj.updated_grades.exists() or obj.locked_subjects.exists():
            return True
        return False


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    student_profile_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    lecturer_profile_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "password",
            "full_name",
            "email",
            "role",
            "is_active",
            "student_profile_id",
            "lecturer_profile_id",
        ]

    def validate_username(self, value):
        value = value.strip()
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Tên đăng nhập đã tồn tại.")
        return value

    def create(self, validated_data):
        student_profile_id = validated_data.pop("student_profile_id", None)
        lecturer_profile_id = validated_data.pop("lecturer_profile_id", None)
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        if user.role == User.Role.ADMIN:
            user.is_staff = True
        user.save()

        if student_profile_id and user.role == User.Role.STUDENT:
            from apps.academics.models import StudentProfile

            profile = StudentProfile.objects.filter(id=student_profile_id, user__isnull=True).first()
            if profile:
                profile.user = user
                if not user.full_name:
                    user.full_name = profile.full_name
                    user.save(update_fields=["full_name"])
                profile.save(update_fields=["user"])

        if lecturer_profile_id and user.role == User.Role.LECTURER:
            from apps.academics.models import LecturerProfile

            profile = LecturerProfile.objects.filter(id=lecturer_profile_id, user__isnull=True).first()
            if profile:
                profile.user = user
                if not user.full_name:
                    user.full_name = profile.full_name
                    user.save(update_fields=["full_name"])
                profile.save(update_fields=["user"])
        return user


class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["full_name", "email", "role", "is_active"]

    def validate_role(self, value):
        if not self.instance:
            return value
        if self.instance.is_superuser and value != User.Role.ADMIN:
            raise serializers.ValidationError("Không thể đổi vai trò của tài khoản Quản trị tối cao.")
        if hasattr(self.instance, "student_profile") and value != User.Role.STUDENT:
            raise serializers.ValidationError("Tài khoản đang liên kết hồ sơ Sinh viên, không thể đổi sang vai trò khác.")
        if hasattr(self.instance, "lecturer_profile") and value != User.Role.LECTURER:
            raise serializers.ValidationError("Tài khoản đang liên kết hồ sơ Giảng viên, không thể đổi sang vai trò khác.")
        return value

    def update(self, instance, validated_data):
        role = validated_data.get("role", instance.role)
        instance.full_name = validated_data.get("full_name", instance.full_name)
        instance.email = validated_data.get("email", instance.email)
        instance.role = role
        instance.is_active = validated_data.get("is_active", instance.is_active)
        if not instance.is_superuser:
            instance.is_staff = role == User.Role.ADMIN
        instance.save()
        return instance


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        username = attrs.get("username", "").strip()
        password = attrs.get("password", "")
        user_obj = User.objects.filter(username=username).first()
        if user_obj and not user_obj.is_active:
            raise serializers.ValidationError(
                "Tài khoản đã bị khóa hoặc chưa được kích hoạt. Vui lòng liên hệ Quản trị viên."
            )
        user = authenticate(username=username, password=password)
        if not user:
            raise serializers.ValidationError("Tên đăng nhập hoặc mật khẩu không chính xác.")
        if not user.is_active:
            raise serializers.ValidationError("Tài khoản đã bị khóa hoặc chưa kích hoạt.")
        attrs["user"] = user
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=6)
    confirm_password = serializers.CharField(write_only=True, min_length=6)

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["old_password"]):
            raise serializers.ValidationError({"old_password": "Mật khẩu hiện tại không đúng."})
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Mật khẩu xác nhận không khớp."})
        return attrs


class ResetPasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(write_only=True, min_length=6)
