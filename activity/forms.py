from django import forms
from django.contrib.auth import get_user_model

from .models import ActivityLog, Assignment

User = get_user_model()


def _active_users():
    return User.objects.filter(is_active=True).order_by('username')


def _apply_input_class(form):
    for field in form.fields.values():
        css_class = field.widget.attrs.get('class', '')
        field.widget.attrs['class'] = f'{css_class} field-input'.strip()


class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = ['card_id', 'card_title', 'assignee', 'assigned_by', 'note']
        widgets = {
            'card_id': forms.NumberInput(attrs={'min': 1, 'placeholder': '例如：1'}),
            'card_title': forms.TextInput(attrs={'placeholder': '例如：完成首頁設計'}),
            'note': forms.Textarea(attrs={'rows': 3, 'placeholder': '選填，例如：負責前端切版'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assignee'].queryset = _active_users()
        self.fields['assignee'].empty_label = '請選擇成員'
        self.fields['assigned_by'].queryset = _active_users()
        self.fields['assigned_by'].required = True
        self.fields['assigned_by'].empty_label = '請選擇指派者'
        _apply_input_class(self)

    def clean_card_id(self):
        card_id = self.cleaned_data.get('card_id')
        if card_id is not None and card_id < 1:
            raise forms.ValidationError('卡片 ID 必須是大於 0 的整數。')
        return card_id

    def clean(self):
        cleaned_data = super().clean()
        card_id = cleaned_data.get('card_id')
        assignee = cleaned_data.get('assignee')
        if card_id and assignee:
            duplicate = (
                Assignment.objects.filter(
                    card_id=card_id,
                    assignee=assignee,
                    is_active=True,
                )
                .exclude(pk=self.instance.pk)
                .exists()
            )
            if duplicate:
                self.add_error(
                    'assignee',
                    f'成員「{assignee}」已經被指派到卡片 #{card_id}。',
                )
        return cleaned_data


class UnassignForm(forms.Form):
    actor = forms.ModelChoiceField(
        queryset=User.objects.none(),
        label='操作人',
        empty_label='請選擇操作人',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['actor'].queryset = _active_users()
        _apply_input_class(self)


class ActivityLogForm(forms.ModelForm):
    class Meta:
        model = ActivityLog
        fields = ['action', 'actor', 'card_id', 'card_title', 'detail']
        widgets = {
            'card_id': forms.NumberInput(attrs={'min': 1, 'placeholder': '選填，例如：1'}),
            'card_title': forms.TextInput(attrs={'placeholder': '選填，例如：完成首頁設計'}),
            'detail': forms.Textarea(attrs={'rows': 4, 'placeholder': '例如：將卡片從「待辦」移動到「進行中」'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['actor'].queryset = _active_users()
        self.fields['actor'].required = False
        self.fields['actor'].empty_label = '系統（不指定操作人）'
        self.fields['card_title'].required = False
        self.fields['detail'].required = False
        _apply_input_class(self)

    def clean_card_id(self):
        card_id = self.cleaned_data.get('card_id')
        if card_id is not None and card_id < 1:
            raise forms.ValidationError('卡片 ID 必須是大於 0 的整數。')
        return card_id
