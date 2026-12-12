import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Sum, Count, Q
from django.core.paginator import Paginator
from .models import Profile, BusinessUnit, Project, Task, Application, Assignment, Payment, PortfolioItem
from .forms import RegisterForm, ProjectForm, TaskForm, ApplicationForm, ResultForm, PortfolioForm, ProfileForm


def role_required(*roles):
    def decorator(view_func):
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            profile = getattr(request.user, 'profile', None)
            if not profile or profile.role not in roles:
                messages.error(request, 'Нет доступа к этой странице.')
                return redirect('home')
            return view_func(request, *args, **kwargs)
        return wrapped
    return decorator


def register(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Регистрация успешна.')
            return redirect('home')
    else:
        form = RegisterForm()
    return render(request, 'core/register.html', {'form': form})


@login_required
def home(request):
    profile = request.user.profile
    ctx = {'profile': profile}

    if profile.role in ('student', 'teacher'):
        ctx['available_tasks'] = Task.objects.filter(status='open')[:5]
        ctx['my_applications'] = Application.objects.filter(student=request.user)
        ctx['my_assignments'] = Assignment.objects.filter(student=request.user)
    elif profile.role == 'manager':
        ctx['my_projects'] = Project.objects.filter(manager=request.user)
        ctx['incoming'] = Application.objects.filter(task__project__manager=request.user, status='pending')[:5]
        ctx['on_review'] = Assignment.objects.filter(task__project__manager=request.user, status='on_review')[:5]
    elif profile.role in ('curator', 'admin'):
        ctx['projects_count'] = Project.objects.count()
        ctx['tasks_count'] = Task.objects.count()
        ctx['students_count'] = Profile.objects.filter(role='student').count()
        ctx['accruals'] = Payment.objects.filter(status='accrued').aggregate(s=Sum('amount'))['s'] or 0
    elif profile.role == 'finance':
        ctx['accruals'] = Payment.objects.filter(status='accrued')
    return render(request, 'core/home.html', ctx)


@login_required
def task_list(request):
    tasks = Task.objects.filter(status='open').select_related('project', 'project__business_unit').order_by('-created_at')
    bu = request.GET.get('bu')
    query = request.GET.get('q')
    
    if bu:
        tasks = tasks.filter(project__business_unit_id=bu)
    if query:
        tasks = tasks.filter(Q(title__icontains=query) | Q(description__icontains=query))

    paginator = Paginator(tasks, 5)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'core/task_list.html', {
        'page_obj': page_obj,
        'business_units': BusinessUnit.objects.all(),
        'selected_bu': bu,
        'query': query
    })


@login_required
def task_detail(request, pk):
    task = get_object_or_404(Task, pk=pk)
    already = Application.objects.filter(task=task, student=request.user).exists()
    return render(request, 'core/task_detail.html', {'task': task, 'already': already})


@login_required
@role_required('student', 'teacher')
def apply_task(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if Application.objects.filter(task=task, student=request.user).exists():
        messages.warning(request, 'Вы уже подавали заявку на эту задачу.')
        return redirect('task_detail', pk=pk)
    if request.method == 'POST':
        form = ApplicationForm(request.POST)
        if form.is_valid():
            app = form.save(commit=False)
            app.task = task
            app.student = request.user
            app.save()
            messages.success(request, 'Заявка подана.')
            return redirect('home')
    else:
        form = ApplicationForm()
    return render(request, 'core/apply_task.html', {'form': form, 'task': task})


@login_required
@role_required('manager')
def project_create(request):
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.manager = request.user
            project.status = 'published'
            project.save()
            messages.success(request, 'Проект создан.')
            return redirect('project_detail', pk=project.pk)
    else:
        form = ProjectForm()
    return render(request, 'core/project_form.html', {'form': form})


@login_required
def project_detail(request, pk):
    project = get_object_or_404(Project, pk=pk)
    tasks = project.tasks.all()
    return render(request, 'core/project_detail.html', {'project': project, 'tasks': tasks})


@login_required
@role_required('manager')
def task_create(request, project_pk):
    project = get_object_or_404(Project, pk=project_pk, manager=request.user)
    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.project = project
            task.save()
            messages.success(request, 'Задача создана.')
            return redirect('project_detail', pk=project.pk)
    else:
        form = TaskForm()
    return render(request, 'core/task_form.html', {'form': form, 'project': project})


@login_required
@role_required('manager')
def incoming_applications(request):
    apps = Application.objects.filter(task__project__manager=request.user).select_related('task', 'student').order_by('-applied_at')
    status_filter = request.GET.get('status', '')
    if status_filter:
        apps = apps.filter(status=status_filter)

    paginator = Paginator(apps, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    
    return render(request, 'core/incoming_applications.html', {'page_obj': page_obj, 'status_filter': status_filter})


@login_required
@role_required('manager')
def approve_application(request, pk):
    app = get_object_or_404(Application, pk=pk, task__project__manager=request.user)
    if app.status not in ('pending', 'invited'):
        messages.warning(request, 'Заявка уже обработана.')
        return redirect('incoming_applications')
    app.status = 'approved'
    app.save()
    Assignment.objects.create(task=app.task, student=app.student)
    send_status_email(app.student, 'Заявка одобрена', f'Ваша заявка на задачу {app.task.title} одобрена!')
    messages.success(request, f'Заявка от {app.student.username} одобрена.')
    return redirect('incoming_applications')


@login_required
@role_required('manager')
def reject_application(request, pk):
    app = get_object_or_404(Application, pk=pk, task__project__manager=request.user)
    if request.method == 'POST':
        app.status = 'rejected'
        app.manager_comment = request.POST.get('comment', '')
        app.save()
        messages.info(request, 'Заявка отклонена.')
        return redirect('incoming_applications')
    return render(request, 'core/reject_application.html', {'application': app})


@login_required
def my_assignments(request):
    assignments = Assignment.objects.filter(student=request.user).select_related('task')
    return render(request, 'core/my_assignments.html', {'assignments': assignments})


@login_required
def submit_result(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk, student=request.user)
    if assignment.status == 'accepted':
        messages.warning(request, 'Задача уже принята.')
        return redirect('my_assignments')
    if request.method == 'POST':
        form = ResultForm(request.POST, request.FILES, instance=assignment)
        if form.is_valid():
            a = form.save(commit=False)
            a.status = 'on_review'
            a.completed_at = timezone.now()
            a.save()
            messages.success(request, 'Результат отправлен на проверку.')
            return redirect('my_assignments')
    else:
        form = ResultForm(instance=assignment)
    return render(request, 'core/submit_result.html', {'form': form, 'assignment': assignment})


@login_required
@role_required('manager')
def review_assignments(request):
    items = Assignment.objects.filter(task__project__manager=request.user).exclude(status='in_work').select_related('task', 'student')
    status_filter = request.GET.get('status', '')
    if status_filter:
        items = items.filter(status=status_filter)
    else:
        items = items.filter(status='on_review')
    return render(request, 'core/review_assignments.html', {'items': items, 'status_filter': status_filter})


@login_required
@role_required('manager')
def accept_assignment(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk, task__project__manager=request.user)
    if assignment.status != 'on_review':
        messages.warning(request, 'Задача не на проверке.')
        return redirect('review_assignments')
    
    assignment.status = 'accepted'
    rating = request.POST.get('rating')
    comment = request.POST.get('comment')
    if rating:
        Review.objects.create(assignment=assignment, rating=rating, comment=comment)
    assignment.save()

    amount = assignment.task.payment_amount
    
    Payment.objects.update_or_create(
        assignment=assignment,
        defaults={'amount': amount, 'status': 'accrued'},
    )
    
    profile = assignment.student.profile
    profile.balance += amount
    profile.save()

    send_status_email(assignment.student, 'Работа принята', f'Ваша работа по задаче {assignment.task.title} принята. Начислено {amount} руб.')
    messages.success(request, f'Задача принята. Начислено {amount} руб.')
    return redirect('review_assignments')


@login_required
@role_required('manager')
def request_revision(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk, task__project__manager=request.user)
    if request.method == 'POST':
        assignment.status = 'needs_revision'
        assignment.manager_comment = request.POST.get('comment', '')
        assignment.save()
        messages.info(request, 'Отправлено на доработку.')
        return redirect('review_assignments')
    return render(request, 'core/request_revision.html', {'assignment': assignment})


@login_required
def my_payments(request):
    payments = Payment.objects.filter(assignment__student=request.user).select_related('assignment__task')
    total_paid = payments.filter(status='paid').aggregate(s=Sum('amount'))['s'] or 0
    return render(request, 'core/my_payments.html', {
        'payments': payments, 
        'total_paid': total_paid,
        'balance': request.user.profile.balance
    })


@login_required
def my_portfolio(request):
    items = PortfolioItem.objects.filter(student=request.user).order_by('-created_at')
    if request.method == 'POST':
        form = PortfolioForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save(commit=False)
            item.student = request.user
            item.save()
            messages.success(request, 'Работа добавлена в портфолио!')
            return redirect('my_portfolio')
    else:
        form = PortfolioForm()
    return render(request, 'core/my_portfolio.html', {'items': items, 'form': form})


@login_required
@role_required('curator', 'admin')
def dashboard(request):
    today = timezone.now().date()
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    payments = Payment.objects.all()
    
    if start_date:
        payments = payments.filter(created_at__date__gte=start_date)
    if end_date:
        payments = payments.filter(created_at__date__lte=end_date)

    ctx = {
        'projects_total': Project.objects.count(),
        'projects_published': Project.objects.filter(status='published').count(),
        'tasks_total': Task.objects.count(),
        'tasks_open': Task.objects.filter(status='open').count(),
        'students_total': Profile.objects.filter(role='student').count(),
        'apps_total': Application.objects.count(),
        'apps_approved': Application.objects.filter(status='approved').count(),
        'assignments_accepted': Assignment.objects.filter(status='accepted').count(),
        'accrued_total': payments.filter(status='accrued').aggregate(s=Sum('amount'))['s'] or 0,
        'paid_total': payments.filter(status='paid').aggregate(s=Sum('amount'))['s'] or 0,
        'by_bu': BusinessUnit.objects.annotate(projects=Count('project')),
        'chart_data': BusinessUnit.objects.annotate(task_count=Count('project__tasks')).values('name', 'task_count'),
        'recent_payments': Payment.objects.select_related('assignment__student').order_by('-created_at')[:5],
        'start_date': start_date,
        'end_date': end_date
    }
    return render(request, 'core/dashboard.html', ctx)


@login_required
@role_required('curator', 'admin', 'finance')
def export_payments_csv(request):
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = 'attachment; filename="payments.csv"'
    response.write('\ufeff')
    writer = csv.writer(response, delimiter=';')
    writer.writerow(['Студент', 'Карта', 'Задача', 'Проект', 'Сумма', 'Статус'])
    for p in Payment.objects.select_related('assignment__student', 'assignment__task__project'):
        a = p.assignment
        writer.writerow([
            a.student.get_full_name() or a.student.username,
            a.student.profile.card_number,
            a.task.title,
            a.task.project.title,
            p.amount,
            p.get_status_display(),
        ])
    return response


@login_required
@role_required('finance', 'admin')
def finance_accruals(request):
    payments = Payment.objects.select_related('assignment__student', 'assignment__task').order_by('-created_at')
    return render(request, 'core/finance_accruals.html', {'payments': payments})


@login_required
@role_required('finance', 'admin')
def mark_paid(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    if payment.status != 'paid':
        payment.status = 'paid'
        payment.paid_at = timezone.now()
        payment.save()
        profile = payment.assignment.student.profile
        profile.balance -= payment.amount
        profile.save()
        messages.success(request, 'Выплата проведена. Баланс студента обновлен.')
    return redirect('finance_accruals')
@login_required
def edit_profile(request):
    profile = request.user.profile
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Данные профиля успешно обновлены!')
            return redirect('edit_profile')
    else:
        form = ProfileForm(instance=profile)
    return render(request, 'core/edit_profile.html', {'form': form})

from django.core.mail import send_mail
from django.conf import settings

def send_status_email(user, subject, message):
    # Временная функция для имитации отправки (в консоль)
    print(f"\n=== EMAIL ДЛЯ {user.email} ===\nТема: {subject}\n{message}\n=====================\n")

@login_required
@role_required('curator', 'admin', 'finance')
def export_excel(request):
    import openpyxl
    from django.http import HttpResponse
    from openpyxl.styles import Font, PatternFill
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Начисления"
    
    # Заголовки
    headers = ['Студент', 'Карта', 'Задача', 'Проект', 'Сумма', 'Статус']
    ws.append(headers)
    
    # Стили для заголовков
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="212529", end_color="212529", fill_type="solid")
        
    for p in Payment.objects.select_related('assignment__student', 'assignment__task__project'):
        a = p.assignment
        ws.append([
            a.student.get_full_name() or a.student.username,
            a.student.profile.card_number,
            a.task.title,
            a.task.project.title,
            float(p.amount),
            p.get_status_display(),
        ])
        
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="payments.xlsx"'
    wb.save(response)
    return response

from django.db.models import Avg, Count
from .models import Review

@login_required
def student_rating(request):
    # Получаем всех студентов, считаем средний балл и кол-во отзывов
    students = Profile.objects.filter(role='student').annotate(
        avg_rating=Avg('user__assignments__review__rating'),
        reviews_count=Count('user__assignments__review')
    ).order_by('-avg_rating', '-reviews_count')

    return render(request, 'core/student_rating.html', {'students': students})
