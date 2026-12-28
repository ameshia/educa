from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.db.models import Count
from courses.models import Course

@login_required
def dashboard(request):
    user = request.user
    instructor = user.has_perm('courses.add_course') or user.has_perm('courses.change_course')
    courses = Course.objects.filter(owner=user) if instructor else Course.objects.filter(students=user)
    courses = courses.annotate(module_count=Count('modules', distinct=True))
    context = {'instructor': instructor, 'courses': courses, 'course_count': courses.count()}
    if instructor:
        context['learner_count'] = courses.aggregate(total=Count('students', distinct=True))['total']
    return render(request, 'dashboard.html', context)
