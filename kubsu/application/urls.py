from django.urls import path

from . import views


urlpatterns = [
    path('', views.student_form, name='student_form'),
    path('teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    path('teacher/export/excel/', views.export_to_excel, name='export_excel'),
    path('teacher/statement/<int:statement_id>/docx/', views.download_statement_docx, name='download_statement_docx'),
    path('teacher/delete/<int:statement_id>/', views.delete_statement, name='delete_statement'),
    path('teacher/edit/<int:statement_id>/', views.edit_statement, name='edit_statement'),
    path('teacher/quick-edit/<int:statement_id>/', views.quick_edit_statement, name='quick_edit_statement'),
]
