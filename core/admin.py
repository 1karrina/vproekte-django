from django.contrib import admin
from .models import Profile, BusinessUnit, Project, Task, Application, Assignment, Payment


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'university', 'balance')
    list_filter = ('role',)


@admin.register(BusinessUnit)
class BusinessUnitAdmin(admin.ModelAdmin):
    list_display = ('name',)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'business_unit', 'manager', 'status')
    list_filter = ('status', 'business_unit')


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    # Изменили rate на payment_amount
    list_display = ('title', 'project', 'payment_amount', 'deadline', 'status')
    list_filter = ('status', 'project__business_unit')


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('task', 'student', 'status', 'applied_at')
    list_filter = ('status',)


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    # Убрали hours
    list_display = ('task', 'student', 'status')
    list_filter = ('status',)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('assignment', 'amount', 'status', 'created_at')
    list_filter = ('status',)