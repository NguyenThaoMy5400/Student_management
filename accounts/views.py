from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from catalog.models import ClassRoom, Department, Student, Subject
from scores.models import Score


@login_required
def home(request):
    if request.user.is_student_role:
        return redirect('my_scores')
    ctx = {
        'dept_count': Department.objects.count(),
        'class_count': ClassRoom.objects.count(),
        'subject_count': Subject.objects.count(),
        'student_count': Student.objects.count(),
        'score_count': Score.objects.count(),
    }
    return render(request, 'home.html', ctx)
