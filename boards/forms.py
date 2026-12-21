from django import forms

from .models import Board, Card


class BoardForm(forms.ModelForm):
    class Meta:
        model = Board
        fields = ['name', 'description']
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}


class CardForm(forms.ModelForm):
    class Meta:
        model = Card
        fields = ['title', 'description', 'status']
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}