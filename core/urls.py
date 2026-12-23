from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Главная и аутентификация
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='core/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Задачи и заявки
    path('tasks/', views.task_list, name='task_list'),
    path('tasks/<int:pk>/', views.task_detail, name='task_detail'),
    path('tasks/<int:pk>/apply/', views.apply_task, name='apply_task'),

    # Руководитель: проекты и задачи
    path('manager/project/create/', views.project_create, name='project_create'),
    path('projects/<int:pk>/', views.project_detail, name='project_detail'),
    path('projects/<int:project_pk>/task/create/', views.task_create, name='task_create'),

    # Руководитель: заявки
    path('manager/applications/', views.incoming_applications, name='incoming_applications'),
    path('manager/applications/<int:pk>/approve/', views.approve_application, name='approve_application'),
    path('manager/applications/<int:pk>/reject/', views.reject_application, name='reject_application'),

    # Студент: мои задачи, выплаты, портфолио, профиль
    path('my/assignments/', views.my_assignments, name='my_assignments'),
    path('my/assignments/<int:pk>/submit/', views.submit_result, name='submit_result'),
    path('my/payments/', views.my_payments, name='my_payments'),
    path('my/portfolio/', views.my_portfolio, name='my_portfolio'),
    path('my/profile/', views.edit_profile, name='edit_profile'),

    # Руководитель: приёмка
    path('manager/reviews/', views.review_assignments, name='review_assignments'),
    path('manager/reviews/<int:pk>/accept/', views.accept_assignment, name='accept_assignment'),
    path('manager/reviews/<int:pk>/revision/', views.request_revision, name='request_revision'),

    # Куратор: дашборд и экспорт
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/export/', views.export_payments_csv, name='export_payments_csv'),
    path('dashboard/export-excel/', views.export_excel, name='export_excel'),

    # Финансы
    path('finance/accruals/', views.finance_accruals, name='finance_accruals'),
    path('finance/accruals/<int:pk>/pay/', views.mark_paid, name='mark_paid'),

    # Рейтинг
    path('rating/', views.student_rating, name='student_rating'),
]