from django import forms

from .models import Program, Statement, Status, Student, StudyGroup, WorkType


class StatementForm(forms.ModelForm):
    direction = forms.ModelChoiceField(
        queryset=Program.objects.all(),
        label='Направление',
        empty_label=None,
    )
    group = forms.CharField(label='Группа', max_length=50)
    fullname = forms.CharField(label='ФИО студента', max_length=100)
    form_of_education = forms.ChoiceField(label='Форма обучения', choices=Student.FUNDING_CHOICES)

    class Meta:
        model = Statement
        fields = [
            'work_type',
            'other_work_type',
            'direction',
            'fullname',
            'form_of_education',
            'supervisor_degree',
            'supervisor_position',
            'supervisor_fullname',
            'topic',
            'approved',
            'statement',
            'group',
        ]
        widgets = {
            'work_type': forms.RadioSelect(),
            'approved': forms.RadioSelect(),
            'statement': forms.RadioSelect(),
            'other_work_type': forms.TextInput(attrs={'placeholder': 'Например: научно-исследовательская работа'}),
            'supervisor_degree': forms.TextInput(attrs={'placeholder': 'Например: канд. физ.-мат. наук'}),
            'supervisor_position': forms.TextInput(attrs={'placeholder': 'Например: доцент'}),
            'supervisor_fullname': forms.TextInput(attrs={'placeholder': 'Фамилия Имя Отчество'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['work_type'].queryset = WorkType.objects.all()

    def clean(self):
        cleaned_data = super().clean()
        work_type = cleaned_data.get('work_type')
        other_work_type = cleaned_data.get('other_work_type')

        if work_type and work_type.work_type_name == 'Другое' and not other_work_type:
            self.add_error('other_work_type', 'Укажите ваш тип работы.')

        if work_type and work_type.work_type_name != 'Другое':
            cleaned_data['other_work_type'] = ''

        return cleaned_data

    def save(self, commit=True):
        group, _ = StudyGroup.objects.get_or_create(group_name=self.cleaned_data['group'])
        program = self.cleaned_data['direction']
        student, _ = Student.objects.get_or_create(
            fio=self.cleaned_data['fullname'],
            group=group,
            program=program,
            defaults={'education_basis': self.cleaned_data['form_of_education']},
        )
        if student.education_basis != self.cleaned_data['form_of_education']:
            student.education_basis = self.cleaned_data['form_of_education']
            student.save(update_fields=['education_basis'])

        statement = super().save(commit=False)
        statement.student = student
        statement.status = get_status_for_approved(statement.approved)
        if commit:
            statement.save()
        return statement


class StatementEditForm(forms.ModelForm):
    class Meta:
        model = Statement
        fields = [
            'supervisor_degree',
            'supervisor_position',
            'supervisor_fullname',
            'topic',
            'work_type',
            'other_work_type',
            'status',
            'approved',
            'statement',
        ]
        widgets = {
            'work_type': forms.Select(attrs={'class': 'edit-select'}),
            'status': forms.Select(attrs={'class': 'edit-select'}),
            'approved': forms.Select(attrs={'class': 'edit-select'}),
            'statement': forms.Select(attrs={'class': 'edit-select'}),
            'supervisor_degree': forms.TextInput(attrs={'class': 'edit-input'}),
            'supervisor_position': forms.TextInput(attrs={'class': 'edit-input'}),
            'supervisor_fullname': forms.TextInput(attrs={'class': 'edit-input'}),
            'topic': forms.TextInput(attrs={'class': 'edit-input'}),
            'other_work_type': forms.TextInput(attrs={'class': 'edit-input'}),
        }


def get_status_for_approved(approved):
    status_name = 'Согласовано' if approved == 'yes' else 'На рассмотрении'
    status, _ = Status.objects.get_or_create(status_name=status_name)
    return status
