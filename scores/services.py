from decimal import Decimal

from django.db.models import Avg, Count, DecimalField, ExpressionWrapper, F, Max, Min, Q

from .models import Score

FINAL_EXPR = ExpressionWrapper(
    F('process_score') * Decimal('0.4') + F('exam_score') * Decimal('0.6'),
    output_field=DecimalField(max_digits=5, decimal_places=2),
)


def final_score(process: Decimal, exam: Decimal) -> Decimal:
    return round(process * Decimal('0.4') + exam * Decimal('0.6'), 2)


def grade(score: Decimal) -> str:
    """Quy đổi điểm tổng kết (hệ 10) sang điểm chữ (A+ -> F)."""
    if score >= Decimal('9.0'):
        return 'A+'
    if score >= Decimal('8.5'):
        return 'A'
    if score >= Decimal('8.0'):
        return 'B+'
    if score >= Decimal('7.0'):
        return 'B'
    if score >= Decimal('6.5'):
        return 'C+'
    if score >= Decimal('5.5'):
        return 'C'
    if score >= Decimal('5.0'):
        return 'D+'
    if score >= Decimal('4.0'):
        return 'D'
    return 'F'


def stats_by_subject(subject_id, class_id=None):
    qs = Score.objects.filter(
        classroom__subject_id=subject_id,
        process_score__isnull=False,
        exam_score__isnull=False,
    )
    if class_id:
        qs = qs.filter(classroom_id=class_id)
    qs = qs.annotate(final=FINAL_EXPR)
    agg = qs.aggregate(
        total=Count('id'),
        avg=Avg('final'),
        top=Max('final'),
        low=Min('final'),
        passed=Count('id', filter=Q(final__gte=4)),
    )
    total = agg['total'] or 0
    passed = agg['passed'] or 0
    agg['failed'] = total - passed
    agg['pass_rate'] = round(passed * 100 / total, 1) if total else 0.0
    agg['fail_rate'] = round((total - passed) * 100 / total, 1) if total else 0.0

    dist = {'A+': 0, 'A': 0, 'B+': 0, 'B': 0, 'C+': 0, 'C': 0, 'D+': 0, 'D': 0, 'F': 0}
    for f in qs.values_list('final', flat=True):
        dist[grade(Decimal(str(f)))] += 1
    return agg, dist
