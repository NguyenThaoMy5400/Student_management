from django.db import transaction
from rest_framework import serializers
from apps.accounts.models import User
from .models import Enrollment, LecturerProfile, Major, StudentProfile, Subject


class MajorSerializer(serializers.ModelSerializer):
    student_count = serializers.IntegerField(source="students.count", read_only=True)
    subject_count = serializers.IntegerField(source="subjects.count", read_only=True)

    class Meta:
        model = Major
        fields = ["id", "code", "name", "description", "is_active", "student_count", "subject_count"]

    def validate_code(self, value):
        value = value.strip().upper()
        qs = Major.objects.filter(code__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Mã ngành đã tồn tại.")
        return value


class StudentProfileSerializer(serializers.ModelSerializer):
    major_code = serializers.CharField(source="major.code", read_only=True)
    major_name = serializers.CharField(source="major.name", read_only=True)
    has_account = serializers.SerializerMethodField()
    username = serializers.SerializerMethodField()
    account_active = serializers.SerializerMethodField()
    has_academic_records = serializers.SerializerMethodField()

    create_account = serializers.BooleanField(write_only=True, required=False, default=False)
    account_password = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = StudentProfile
        fields = [
            "id",
            "student_code",
            "full_name",
            "date_of_birth",
            "gender",
            "email",
            "phone",
            "major",
            "major_code",
            "major_name",
            "is_active",
            "has_account",
            "username",
            "account_active",
            "has_academic_records",
            "create_account",
            "account_password",
        ]

    def get_has_account(self, obj):
        return obj.user_id is not None

    def get_username(self, obj):
        return obj.user.username if obj.user else None

    def get_account_active(self, obj):
        return obj.user.is_active if obj.user else None

    def get_has_academic_records(self, obj):
        return obj.enrollments.exists()

    def validate_student_code(self, value):
        value = value.strip().upper()
        qs = StudentProfile.objects.filter(student_code__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Mã sinh viên đã tồn tại trong hệ thống.")
        return value

    def validate_major(self, value):
        if not value.is_active:
            raise serializers.ValidationError("Ngành học được chọn hiện đang ngừng hoạt động.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        create_account = validated_data.pop("create_account", False)
        account_password = validated_data.pop("account_password", "").strip()
        student = StudentProfile.objects.create(**validated_data)

        if create_account:
            username = student.student_code
            if User.objects.filter(username__iexact=username).exists():
                raise serializers.ValidationError(
                    {"student_code": f"Tài khoản {username} đã tồn tại, không thể tạo tự động."}
                )
            password = account_password or student.student_code
            user = User.objects.create_user(
                username=username,
                password=password,
                full_name=student.full_name,
                email=student.email,
                role=User.Role.STUDENT,
                is_active=student.is_active,
            )
            student.user = user
            student.save(update_fields=["user"])
        return student

    @transaction.atomic
    def update(self, instance, validated_data):
        validated_data.pop("create_account", None)
        validated_data.pop("account_password", None)
        student = super().update(instance, validated_data)
        if student.user:
            student.user.full_name = student.full_name
            student.user.email = student.email
            student.user.is_active = student.is_active
            student.user.save(update_fields=["full_name", "email", "is_active"])
        return student


class StudentSelfUpdateSerializer(serializers.ModelSerializer):
    """Student can only update contact details (email & phone)."""

    class Meta:
        model = StudentProfile
        fields = ["email", "phone"]

    def update(self, instance, validated_data):
        student = super().update(instance, validated_data)
        if student.user and "email" in validated_data:
            student.user.email = student.email
            student.user.save(update_fields=["email"])
        return student


class LecturerProfileSerializer(serializers.ModelSerializer):
    degree_display = serializers.CharField(source="get_degree_display", read_only=True)
    department_code = serializers.CharField(source="department.code", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    has_account = serializers.SerializerMethodField()
    username = serializers.SerializerMethodField()
    account_active = serializers.SerializerMethodField()
    assigned_subject_count = serializers.IntegerField(source="assigned_subjects.count", read_only=True)
    has_teaching_history = serializers.SerializerMethodField()

    create_account = serializers.BooleanField(write_only=True, required=False, default=False)
    account_password = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = LecturerProfile
        fields = [
            "id",
            "lecturer_code",
            "full_name",
            "degree",
            "degree_display",
            "department",
            "department_code",
            "department_name",
            "email",
            "phone",
            "is_active",
            "has_account",
            "username",
            "account_active",
            "assigned_subject_count",
            "has_teaching_history",
            "create_account",
            "account_password",
        ]

    def get_has_account(self, obj):
        return obj.user_id is not None

    def get_username(self, obj):
        return obj.user.username if obj.user else None

    def get_account_active(self, obj):
        return obj.user.is_active if obj.user else None

    def get_has_teaching_history(self, obj):
        if obj.assigned_subjects.exists():
            return True
        return bool(obj.user and obj.user.updated_grades.exists())

    def validate_lecturer_code(self, value):
        value = value.strip().upper()
        qs = LecturerProfile.objects.filter(lecturer_code__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Mã giảng viên đã tồn tại trong hệ thống.")
        return value

    def validate_department(self, value):
        if not value.is_active:
            raise serializers.ValidationError("Bộ môn / Khoa được chọn hiện đang ngừng hoạt động.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        create_account = validated_data.pop("create_account", False)
        account_password = validated_data.pop("account_password", "").strip()
        lecturer = LecturerProfile.objects.create(**validated_data)

        if create_account:
            username = lecturer.lecturer_code
            if User.objects.filter(username__iexact=username).exists():
                raise serializers.ValidationError(
                    {"lecturer_code": f"Tài khoản {username} đã tồn tại, không thể tạo tự động."}
                )
            password = account_password or lecturer.lecturer_code
            user = User.objects.create_user(
                username=username,
                password=password,
                full_name=lecturer.full_name,
                email=lecturer.email,
                role=User.Role.LECTURER,
                is_active=lecturer.is_active,
            )
            lecturer.user = user
            lecturer.save(update_fields=["user"])
        return lecturer

    @transaction.atomic
    def update(self, instance, validated_data):
        validated_data.pop("create_account", None)
        validated_data.pop("account_password", None)
        lecturer = super().update(instance, validated_data)
        if lecturer.user:
            lecturer.user.full_name = lecturer.full_name
            lecturer.user.email = lecturer.email
            lecturer.user.is_active = lecturer.is_active
            lecturer.user.save(update_fields=["full_name", "email", "is_active"])
        return lecturer


class LecturerSelfUpdateSerializer(serializers.ModelSerializer):
    """Lecturer can only update contact details (email & phone)."""

    class Meta:
        model = LecturerProfile
        fields = ["email", "phone"]

    def update(self, instance, validated_data):
        lecturer = super().update(instance, validated_data)
        if lecturer.user and "email" in validated_data:
            lecturer.user.email = lecturer.email
            lecturer.user.save(update_fields=["email"])
        return lecturer


class SubjectSerializer(serializers.ModelSerializer):
    major_code = serializers.CharField(source="major.code", read_only=True)
    major_name = serializers.CharField(source="major.name", read_only=True)
    lecturer_code = serializers.CharField(source="lecturer.lecturer_code", read_only=True, default=None)
    lecturer_name = serializers.CharField(source="lecturer.full_name", read_only=True, default=None)
    student_count = serializers.IntegerField(source="enrollments.count", read_only=True)

    class Meta:
        model = Subject
        fields = [
            "id",
            "code",
            "name",
            "credits",
            "description",
            "major",
            "major_code",
            "major_name",
            "lecturer",
            "lecturer_code",
            "lecturer_name",
            "is_grade_locked",
            "student_count",
        ]

    def validate_code(self, value):
        value = value.strip().upper()
        qs = Subject.objects.filter(code__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Mã môn học đã tồn tại.")
        return value

    def validate_lecturer(self, value):
        if value and not value.is_active:
            raise serializers.ValidationError("Giảng viên được phân công hiện đã bị vô hiệu hóa.")
        return value


class EnrollmentRosterSerializer(serializers.ModelSerializer):
    student_id = serializers.IntegerField(source="student.id", read_only=True)
    student_code = serializers.CharField(source="student.student_code", read_only=True)
    full_name = serializers.CharField(source="student.full_name", read_only=True)
    major_name = serializers.CharField(source="student.major.name", read_only=True)
    has_grade = serializers.SerializerMethodField()

    class Meta:
        model = Enrollment
        fields = ["id", "student_id", "student_code", "full_name", "major_name", "enrolled_at", "has_grade"]

    def get_has_grade(self, obj):
        grade = getattr(obj, "grade", None)
        return bool(grade and (grade.process_score is not None or grade.exam_score is not None))
