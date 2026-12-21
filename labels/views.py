from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .models import Label


def index(request):
    labels = Label.objects.all()

    keyword = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    color = request.GET.get("color", "").strip()

    if keyword:
        labels = labels.filter(
            Q(name__icontains=keyword) | Q(description__icontains=keyword)
        )
    if status == "active":
        labels = labels.filter(is_active=True)
    elif status == "inactive":
        labels = labels.filter(is_active=False)
    if color:
        labels = labels.filter(color__iexact=color)

    colors = (
        Label.objects.exclude(color="")
        .values_list("color", flat=True)
        .distinct()
        .order_by("color")
    )
    return render(
        request,
        "labels/index.html",
        {
            "labels": labels,
            "keyword": keyword,
            "status": status,
            "color": color,
            "colors": colors,
        },
    )


def create_label(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()
        color = request.POST.get("color", "#3B82F6").strip()
        is_active = request.POST.get("is_active") == "on"

        errors = []
        if not name:
            errors.append("請輸入標籤名稱。")
        if name and Label.objects.filter(name__iexact=name).exists():
            errors.append("標籤名稱已存在。")
        if not color:
            errors.append("請輸入標籤顏色。")

        if not errors:
            Label.objects.create(
                name=name,
                description=description,
                color=color,
                is_active=is_active,
            )
            messages.success(request, "標籤已建立。")
            return redirect("labels:index")
        for error in errors:
            messages.error(request, error)
        label = {
            "name": name,
            "description": description,
            "color": color,
            "is_active": is_active,
        }
    else:
        label = {"color": "#3B82F6", "is_active": True}

    return render(request, "labels/form.html", {"label": label})


def edit_label(request, pk):
    label = get_object_or_404(Label, pk=pk)
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()
        color = request.POST.get("color", "#3B82F6").strip()
        is_active = request.POST.get("is_active") == "on"

        errors = []
        if not name:
            errors.append("請輸入標籤名稱。")
        if name and Label.objects.filter(name__iexact=name).exclude(pk=pk).exists():
            errors.append("標籤名稱已存在。")
        if not color:
            errors.append("請輸入標籤顏色。")

        if not errors:
            label.name = name
            label.description = description
            label.color = color
            label.is_active = is_active
            label.save()
            messages.success(request, "標籤已更新。")
            return redirect("labels:index")
        for error in errors:
            messages.error(request, error)
        label.name = name
        label.description = description
        label.color = color
        label.is_active = is_active

    return render(request, "labels/form.html", {"label": label, "editing": True})


def delete_label(request, pk):
    label = get_object_or_404(Label, pk=pk)
    if request.method == "POST":
        label.delete()
        messages.success(request, "標籤已刪除。")
        return redirect("labels:index")
    return render(request, "labels/confirm_delete.html", {"label": label})