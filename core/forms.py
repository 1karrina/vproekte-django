from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone
from django.core.exceptions import ValidationError
from .models import Project, Task, Application, Assignment, PortfolioItem, Profile


class RegisterForm(UserCreationForm):
    """Форма регистрации: поля User + дополнительные поля Profile (роль, вуз, карта)."""
    ROLE_CHOICES = [
        ('student', 'Студент'),
        ('teacher', 'Преподаватель'),
        ('manager', 'Руководитель проекта'),
        ('curator', 'Куратор программы'),
        ('finance', 'Финансы'),
    ]
    first_name = forms.CharField(label='Имя', max_length=100)
    last_name = forms.CharField(label='Фамилия', max_length=100)
    email = forms.EmailField(label='Email')
    role = forms.ChoiceField(label='Роль', choices=ROLE_CHOICES)
    university = forms.CharField(label='Вуз / организация', required=False)
    card_number = forms.CharField(label='Номер карты (для студентов)', required=False)

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            user.profile.role = self.cleaned_data['role']
            user.profile.university = self.cleaned_data.get('university', '')
            user.profile.card_number = self.cleaned_data.get('card_number', '')
            user.profile.save()
        return user


class ProjectForm(forms.ModelForm):
    """Форма создания проекта: название, описание, бизнес-направление."""
    class Meta:
        model = Project
        fields = ('title', 'description', 'business_unit')


class TaskForm(forms.ModelForm):
    """Форма создания задачи: название, описание, требования, сумма, дедлайн.
    clean_deadline проверяет, что дата не в прошлом."""
    class Meta:
        model = Task
        fields = ('title', 'description', 'requirements', 'payment_amount', 'deadline')
        widgets = {
            'deadline': forms.DateInput(attrs={'type': 'date', 'class': 'form-control',
                                               'min': timezone.now().date().isoformat()}),
        }

    def clean_deadline(self):
        deadline = self.cleaned_data.get('deadline')
        if deadline and deadline < timezone.now().date():
            raise ValidationError('Дедлайн не может быть в прошлом. Выберите будущую дату.')
        return deadline


class ApplicationForm(forms.ModelForm):
    """Форма подачи заявки: только поле мотивации."""
    class Meta:
        model = Application
        fields = ('motivation',)
        widgets = {'motivation': forms.Textarea(attrs={'rows': 5})}


class ResultForm(forms.ModelForm):
    """Форма отправки результата: файл и/или ссылка."""
    class Meta:
        model = Assignment
        fields = ('result_file', 'result_url')


class PortfolioForm(forms.ModelForm):
    """Форма загрузки работы в портфолио: название, описание, файл."""
    class Meta:
        model = PortfolioItem
        fields = ('title', 'description', 'file')


class ProfileForm(forms.ModelForm):
    """Форма редактирования профиля: имя, фамилия, email, вуз, карта, навыки."""
    class Meta:
        model = Profile
        fields = ('first_name', 'last_name', 'email', 'university', 'card_number', 'competencies')

    first_name = forms.CharField(label='Имя', max_length=100, required=False)
    last_name = forms.CharField(label='Фамилия', max_length=100, required=False)
    email = forms.EmailField(label='Email', required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user:
            self.fields['first_name'].initial = self.instance.user.first_name
            self.fields['last_name'].initial = self.instance.user.last_name
            self.fields['email'].initial = self.instance.user.email

    def save(self, commit=True):
        profile = super().save(commit=False)
        if commit:
            user = profile.user
            user.first_name = self.cleaned_data['first_name']
            user.last_name = self.cleaned_data['last_name']
            user.email = self.cleaned_data['email']
            user.save()
            profile.save()
        return profile