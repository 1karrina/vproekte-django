from django.contrib import admin
from .models import (Profile, BusinessUnit, Project, Task, Application,
                     Assignment, Payment, PortfolioItem, Review)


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
    list_display = ('title', 'project', 'payment_amount', 'deadline', 'status')
    list_filter = ('status', 'project__business_unit')


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('task', 'student', 'status', 'applied_at')
    list_filter = ('status',)


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('task', 'student', 'status')
    list_filter = ('status',)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('assignment', 'amount', 'status', 'created_at')
    list_filter = ('status',)


@admin.register(PortfolioItem)
class PortfolioItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'student', 'created_at')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('assignment', 'rating', 'created_at')