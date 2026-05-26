from django.contrib import admin

from .models import (
    ApprovalRoute,
    ApprovalStep,
    AuditLog,
    DocumentVersion,
    Program,
    Statement,
    Status,
    Student,
    StudyGroup,
    WorkType,
)


@admin.register(StudyGroup)
class StudyGroupAdmin(admin.ModelAdmin):
    list_display = ['group_name']
    search_fields = ['group_name']


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ['program_code', 'program_name']
    search_fields = ['program_code', 'program_name']


@admin.register(WorkType)
class WorkTypeAdmin(admin.ModelAdmin):
    list_display = ['work_type_name']
    search_fields = ['work_type_name']


@admin.register(Status)
class StatusAdmin(admin.ModelAdmin):
    list_display = ['status_name']
    search_fields = ['status_name']


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['fio', 'group', 'program', 'education_basis']
    list_filter = ['group', 'program', 'education_basis']
    search_fields = ['fio', 'group__group_name', 'program__program_code']


@admin.register(Statement)
class StatementAdmin(admin.ModelAdmin):
    list_display = ['fullname', 'group', 'work_type', 'status', 'supervisor_fullname', 'created_at']
    list_filter = ['student__group', 'student__program', 'work_type', 'status']
    search_fields = ['student__fio', 'topic', 'supervisor_fullname']


@admin.register(ApprovalRoute)
class ApprovalRouteAdmin(admin.ModelAdmin):
    list_display = ['route_name', 'is_active']


@admin.register(ApprovalStep)
class ApprovalStepAdmin(admin.ModelAdmin):
    list_display = ['route', 'step_no', 'step_name']
    list_filter = ['route']


@admin.register(DocumentVersion)
class DocumentVersionAdmin(admin.ModelAdmin):
    list_display = ['document', 'version_no', 'snapshot_status', 'changed_at']
    list_filter = ['snapshot_status']


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['event_at', 'action_name', 'document']
    list_filter = ['action_name']
