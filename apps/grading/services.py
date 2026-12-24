from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, Tuple
from .models import Grade, GradeRule


def round_score(value: Decimal, decimals: int) -> Decimal:
    """Round score using standard half-up rounding to the configured decimal places."""
    if decimals == 0:
        quant = Decimal("1")
    elif decimals == 1:
        quant = Decimal("0.1")
    else:
        quant = Decimal("0.01")
    return value.quantize(quant, rounding=ROUND_HALF_UP)


def calculate_grade_metrics(
    process_score: Optional[Decimal],
    exam_score: Optional[Decimal],
    rule: GradeRule,
) -> Tuple[Optional[Decimal], str, Optional[Decimal], Optional[bool]]:
    """Compute final_score, letter_grade, gpa_4, and is_passed from raw scores."""
    if process_score is None or exam_score is None:
        return None, "", None, None

    raw_final = (process_score * rule.process_weight) + (exam_score * rule.exam_weight)
    final_score = round_score(raw_final, rule.rounding_decimals)

    scale = sorted(rule.grade_scale or [], key=lambda item: float(item["min_score"]), reverse=True)
    letter_grade = "F"
    gpa_4 = Decimal("0.00")
    for tier in scale:
        if final_score >= Decimal(str(tier["min_score"])):
            letter_grade = str(tier["letter"])
            gpa_4 = Decimal(str(tier["gpa_4"])).quantize(Decimal("0.01"))
            break

    is_passed = final_score >= rule.pass_threshold
    return final_score, letter_grade, gpa_4, is_passed


def apply_rule_to_grade(grade: Grade, rule: GradeRule) -> Grade:
    """Update computed fields on a Grade instance in memory."""
    final_score, letter_grade, gpa_4, is_passed = calculate_grade_metrics(
        grade.process_score,
        grade.exam_score,
        rule,
    )
    grade.final_score = final_score
    grade.letter_grade = letter_grade
    grade.gpa_4 = gpa_4
    grade.is_passed = is_passed
    return grade
