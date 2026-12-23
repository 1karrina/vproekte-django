from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Profile(models.Model):
    """Профиль пользователя. Расширяет стандартную модель User (связь 1:1).
    Хранит роль, вуз, номер карты, баланс и навыки (портфолио)."""
    ROLE_CHOICES = [
        ('student', 'Студент'),
        ('teacher', 'Преподаватель'),
        ('manager', 'Руководитель проекта'),
        ('curator', 'Куратор программы'),
        ('finance', 'Финансы'),
        ('admin', 'Администратор'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    university = models.CharField(max_length=200, blank=True)
    specialty = models.CharField(max_length=200, blank=True)
    course = models.PositiveIntegerField(null=True, blank=True)
    competencies = models.TextField(blank=True, verbose_name="Портфолио / Навыки")
    card_number = models.CharField(max_length=30, blank=True, verbose_name="Номер карты")
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Текущий баланс")

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.get_role_display()})"


class BusinessUnit(models.Model):
    """Справочник бизнес-направлений компании (например, «Разведка и добыча»)."""
    name = models.CharField(max_length=200, unique=True)

    def __str__(self):
        return self.name


class Project(models.Model):
    """Проект руководителя. Содержит задачи и привязан к бизнес-направлению."""
    STATUS_CHOICES = [
        ('draft', 'Черновик'),
        ('published', 'Опубликован'),
        ('in_work', 'В работе'),
        ('closed', 'Закрыт'),
    ]
    title = models.CharField(max_length=300)
    description = models.TextField()
    business_unit = models.ForeignKey(BusinessUnit, on_delete=models.PROTECT)
    manager = models.ForeignKey(User, on_delete=models.PROTECT, related_name='managed_projects')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Task(models.Model):
    """Задача в рамках проекта. Оплата фиксированная (payment_amount), дедлайн — дата."""
    STATUS_CHOICES = [
        ('open', 'Открыта'),
        ('closed', 'Закрыта'),
    ]
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='tasks')
    title = models.CharField(max_length=300)
    description = models.TextField()
    requirements = models.TextField(blank=True, help_text='Требуемые компетенции')
    payment_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Сумма выплаты за работу")
    deadline = models.DateField(verbose_name="Дедлайн")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} [{self.project.title}]"


class Application(models.Model):
    """Заявка студента на задачу. Уникальна: один студент — одна заявка на задачу."""
    STATUS_CHOICES = [
        ('pending', 'На рассмотрении'),
        ('invited', 'Приглашён на собеседование'),
        ('approved', 'Одобрена'),
        ('rejected', 'Отклонена'),
    ]
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='applications')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications')
    motivation = models.TextField(verbose_name="Мотивация")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    manager_comment = models.TextField(blank=True)
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('task', 'student')

    def __str__(self):
        return f"{self.student.username} -> {self.task.title}"


class Assignment(models.Model):
    """Назначение — создаётся при одобрении заявки. Хранит статус выполнения и результат."""
    STATUS_CHOICES = [
        ('in_work', 'В работе'),
        ('on_review', 'На проверке'),
        ('needs_revision', 'На доработке'),
        ('accepted', 'Принято'),
    ]
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='assignments')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assignments')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_work')
    result_file = models.FileField(upload_to='results/', blank=True, null=True)
    result_url = models.URLField(blank=True)
    manager_comment = models.TextField(blank=True)
    assigned_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.student.username} / {self.task.title} ({self.get_status_display()})"


class Payment(models.Model):
    """Выплата. Создаётся при приёмке задачи. Одна выплата — одно назначение (1:1)."""
    STATUS_CHOICES = [
        ('accrued', 'Начислено'),
        ('paid', 'Выплачено'),
    ]
    assignment = models.OneToOneField(Assignment, on_delete=models.CASCADE, related_name='payment')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='accrued')
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Оплата {self.amount} руб. за {self.assignment}"


class PortfolioItem(models.Model):
    """Работа в портфолио студента (название, описание, файл)."""
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='portfolio')
    title = models.CharField(max_length=200, verbose_name="Название работы")
    description = models.TextField(verbose_name="Описание работы")
    file = models.FileField(upload_to='portfolios/', blank=True, null=True, verbose_name="Файл работы")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.student.username})"


class Review(models.Model):
    """Оценка руководителя (1–5) и отзыв. Одна оценка — одно назначение (1:1)."""
    assignment = models.OneToOneField(Assignment, on_delete=models.CASCADE, related_name='review')
    rating = models.PositiveIntegerField(default=5, verbose_name="Оценка (1-5)")
    comment = models.TextField(blank=True, verbose_name="Отзыв руководителя")
    created_at = models.DateTimeField(auto_now_add=True)