from django.shortcuts import render


def home(request):
    """首頁（共用）。"""
    return render(request, 'home.html')