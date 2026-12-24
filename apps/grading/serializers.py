from decimal import Decimal
from rest_framework import serializers
from .models import GradeRule


class GradeRuleSerializer(serializers.ModelSerializer):
    process_percent = serializers.SerializerMethodField()
    exam_percent = serializers.SerializerMethodField()

    class Meta:
        model = GradeRule
        fields = [
            "id",
            "name",
            "process_weight",
            "exam_weight",
            "process_percent",
            "exam_percent",
            "rounding_decimals",
            "pass_threshold",
            "grade_scale",
            "updated_at",
        ]

    def get_process_percent(self, obj):
        return int(obj.process_weight * 100)

    def get_exam_percent(self, obj):
        return int(obj.exam_weight * 100)

    def validate(self, attrs):
        p = attrs.get("process_weight", self.instance.process_weight if self.instance else Decimal("0.30"))
        e = attrs.get("exam_weight", self.instance.exam_weight if self.instance else Decimal("0.70"))
        if (p + e).quantize(Decimal("0.01")) != Decimal("1.00"):
            raise serializers.ValidationError("Tổng trọng số điểm quá trình và điểm thi phải bằng 1.00 (100%).")

        scale = attrs.get("grade_scale")
        if scale is not None:
            if not isinstance(scale, list) or not scale:
                raise serializers.ValidationError({"grade_scale": "Bảng quy đổi điểm chữ không hợp lệ."})
            for item in scale:
                if not all(k in item for k in ("min_score", "letter", "gpa_4")):
                    raise serializers.ValidationError(
                        {"grade_scale": "Mỗi mức quy đổi cần đủ min_score, letter và gpa_4."}
                    )
        return attrs


class ScoreItemInputSerializer(serializers.Serializer):
    enrollment_id = serializers.IntegerField()
    process_score = serializers.DecimalField(
        max_digits=4,
        decimal_places=2,
        required=False,
        allow_null=True,
        min_value=Decimal("0.00"),
        max_value=Decimal("10.00"),
    )
    exam_score = serializers.DecimalField(
        max_digits=4,
        decimal_places=2,
        required=False,
        allow_null=True,
        min_value=Decimal("0.00"),
        max_value=Decimal("10.00"),
    )
