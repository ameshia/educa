from django.urls import reverse_lazy
from django.views.generic.list import ListView
from django.views.generic.edit import CreateView, UpdateView, \
                                      DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, \
                                       PermissionRequiredMixin
from django.shortcuts import redirect, get_object_or_404
from django.views.generic.base import TemplateResponseMixin, View
from django.forms.models import modelform_factory
from django.apps import apps
import json
from django.http import JsonResponse, Http404, FileResponse
from django.db.models import Q
from django.db import transaction
from django.contrib.contenttypes.models import ContentType
from .models import Course
from .models import Module, Content
from .forms import ModuleFormSet, CourseForm
from django.db.models import Count
from .models import Subject
from django.views.generic.detail import DetailView
from students.forms import CourseEnrollForm


class CourseDetailView(DetailView):
    model = Course
    template_name = 'courses/course/detail.html'

    def get_context_data(self, **kwargs):
        context = super(CourseDetailView,
                        self).get_context_data(**kwargs)
        context['enroll_form'] = CourseEnrollForm(
                                    initial={'course':self.object})
        return context

class CourseListView(TemplateResponseMixin, View):
    model = Course
    template_name = 'courses/course/list.html'
    def get(self, request, subject=None):
        subjects = Subject.objects.annotate(
                        total_courses=Count('courses'))
        courses = Course.objects.annotate(
                        total_modules=Count('modules'))
        if subject:
            subject = get_object_or_404(Subject, slug=subject)
            courses = courses.filter(subject=subject)
        return self.render_to_response({'subjects': subjects,
                                        'subject': subject,
                                        'courses': courses})


class OwnerMixin(object):
    def get_queryset(self):
        qs = super(OwnerMixin, self).get_queryset()
        return qs.filter(owner=self.request.user)


class OwnerEditMixin(object):
    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super(OwnerEditMixin, self).form_valid(form)


class OwnerCourseMixin(OwnerMixin, LoginRequiredMixin):
    model = Course
    fields = ['subject', 'title', 'slug', 'overview']
    success_url = reverse_lazy('manage_course_list')


class OwnerCourseEditMixin(OwnerCourseMixin, OwnerEditMixin):
    fields = None
    form_class = CourseForm
    success_url = reverse_lazy('manage_course_list')
    template_name = 'courses/manage/course/form.html'


class ManageCourseListView(OwnerCourseMixin, ListView):
    template_name = 'courses/manage/course/list.html'


class CourseCreateView(PermissionRequiredMixin,
                       OwnerCourseEditMixin,
                       CreateView):
    permission_required = 'courses.add_course'


class CourseUpdateView(PermissionRequiredMixin,
                       OwnerCourseEditMixin,
                       UpdateView):
    permission_required = 'courses.change_course'


class CourseDeleteView(PermissionRequiredMixin,
                       OwnerCourseMixin,
                       DeleteView):
    template_name = 'courses/manage/course/delete.html'
    success_url = reverse_lazy('manage_course_list')
    permission_required = 'courses.delete_course'


class CourseModuleUpdateView(LoginRequiredMixin, TemplateResponseMixin, View):
    template_name = 'courses/manage/module/formset.html'
    course = None

    def get_formset(self, data=None):
        return ModuleFormSet(instance=self.course, data=data)

    def dispatch(self, request, pk):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        self.course = get_object_or_404(Course,
                                        id=pk,
                                        owner=request.user)
        return super(CourseModuleUpdateView, self).dispatch(request, pk)

    def get(self, request, *args, **kwargs):
        formset = self.get_formset()
        return self.render_to_response({'course': self.course,
                                        'formset': formset})

    def post(self, request, *args, **kwargs):
        formset = self.get_formset(data=request.POST)
        if formset.is_valid():
            formset.save()
            return redirect('manage_course_list')
        return self.render_to_response({'course': self.course,
                                        'formset': formset})


class ContentCreateUpdateView(LoginRequiredMixin, TemplateResponseMixin, View):
    module = None
    model = None
    obj = None
    template_name = 'courses/manage/content/form.html'

    def get_model(self, model_name):
        if model_name in ['text', 'video', 'image', 'file']:
            return apps.get_model(app_label='courses',
                                  model_name=model_name)
        return None

    def get_form(self, model, *args, **kwargs):
        Form = modelform_factory(model, exclude=['owner',
                                                 'order',
                                                 'created',
                                                 'updated'])
        return Form(*args, **kwargs)

    def dispatch(self, request, module_id, model_name, id=None):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        self.module = get_object_or_404(Module,
                                       id=module_id,
                                       course__owner=request.user)
        self.model = self.get_model(model_name)
        if self.model is None:
            raise Http404('Unknown content type')
        if id:
            get_object_or_404(Content, module=self.module,
                              content_type=ContentType.objects.get_for_model(self.model),
                              object_id=id)
            self.obj = get_object_or_404(self.model,
                                         id=id,
                                         owner=request.user)
        return super(ContentCreateUpdateView,
           self).dispatch(request, module_id, model_name, id)

    def get(self, request, module_id, model_name, id=None):
        form = self.get_form(self.model, instance=self.obj)
        return self.render_to_response({'form': form,
                                        'object': self.obj})

    def post(self, request, module_id, model_name, id=None):
        form = self.get_form(self.model,
                             instance=self.obj,
                             data=request.POST,
                             files=request.FILES)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.owner = request.user
            obj.save()
            if not id:
                # new content
                Content.objects.create(module=self.module,
                                       item=obj)
            return redirect('module_content_list', self.module.id)

        return self.render_to_response({'form': form,
                                        'object': self.obj})


class ContentDeleteView(LoginRequiredMixin, View):

    def post(self, request, id):
        content = get_object_or_404(Content,
                                    id=id,
                                    module__course__owner=request.user)
        module = content.module
        content.item.delete()
        content.delete()
        return redirect('module_content_list', module.id)


class ModuleContentListView(LoginRequiredMixin, TemplateResponseMixin, View):
    template_name = 'courses/manage/module/content_list.html'

    def get(self, request, module_id):
        module = get_object_or_404(Module,
                                   id=module_id,
                                   course__owner=request.user)

        return self.render_to_response({'module': module})


class LessonMediaView(LoginRequiredMixin, View):
    def get(self, request, content_id):
        allowed = Content.objects.filter(
            Q(module__course__owner=request.user) |
            Q(module__course__students=request.user),
            content_type__app_label='courses',
            content_type__model__in=['file', 'image'],
        ).distinct()
        content = get_object_or_404(allowed, pk=content_id)
        item = content.item
        if item is None or item.owner_id != content.module.course.owner_id or not item.file:
            raise Http404
        try:
            stream = item.file.open('rb')
        except (OSError, ValueError):
            raise Http404
        response = FileResponse(stream, as_attachment=True,
                                filename=item.file.name.rsplit('/', 1)[-1],
                                content_type='application/octet-stream')
        response['Cache-Control'] = 'private, no-store'
        response['X-Content-Type-Options'] = 'nosniff'
        return response


class ScopedOrderView(LoginRequiredMixin, View):
    model = None
    parent_field = None
    owner_filter = None

    def post(self, request):
        if request.content_type != 'application/json' or len(request.body) > 65536:
            return JsonResponse({'error': 'Invalid ordering payload'}, status=400)
        try:
            payload = json.loads(request.body)
            if not isinstance(payload, dict) or not payload or len(payload) > 1000:
                raise ValueError
            order = {}
            for key, position in payload.items():
                if not key.isascii() or not key.isdecimal() or len(key) > 18:
                    raise ValueError
                pk = int(key)
                if pk < 1 or pk in order or type(position) is not int:
                    raise ValueError
                order[pk] = position
            if sorted(order.values()) != list(range(len(order))):
                raise ValueError
        except (ValueError, UnicodeError):
            return JsonResponse({'error': 'Invalid ordering payload'}, status=400)
        with transaction.atomic():
            owned = self.model.objects.filter(**{self.owner_filter: request.user})
            selected = list(owned.select_for_update().filter(pk__in=order))
            if len(selected) != len(order):
                return JsonResponse({'error': 'Items not found'}, status=404)
            parents = {getattr(item, self.parent_field) for item in selected}
            if len(parents) != 1:
                return JsonResponse({'error': 'Use one course or module'}, status=400)
            siblings = list(owned.select_for_update().filter(
                **{self.parent_field: parents.pop()}))
            if {item.pk for item in siblings} != set(order):
                return JsonResponse({'error': 'Submit all items in this group'}, status=400)
            for item in siblings:
                item.order = order[item.pk]
            self.model.objects.bulk_update(siblings, ['order'])
        return JsonResponse({'saved': 'OK'})


class ModuleOrderView(ScopedOrderView):
    model = Module
    parent_field = 'course_id'
    owner_filter = 'course__owner'


class ContentOrderView(ScopedOrderView):
    model = Content
    parent_field = 'module_id'
    owner_filter = 'module__course__owner'
