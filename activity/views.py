from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ActivityLogForm, AssignmentForm, UnassignForm
from .models import ActivityLog, Assignment
from .services import create_assignment, unassign_assignment

User = get_user_model()


def index(request):
    active_assignments = Assignment.objects.filter(is_active=True)
    context = {
        'has_users': User.objects.filter(is_active=True).exists(),
        'member_count': User.objects.filter(is_active=True).count(),
        'active_assignment_count': active_assignments.count(),
        'assignment_total': Assignment.objects.count(),
        'log_count': ActivityLog.objects.count(),
        'recent_assignments': (
            active_assignments.select_related('assignee', 'assigned_by')[:5]
        ),
        'recent_logs': ActivityLog.objects.select_related('actor')[:8],
    }
    return render(request, 'activity/index.html', context)


def assignment_list(request):
    status = request.GET.get('status', 'active')
    if status not in ('active', 'inactive', 'all'):
        status = 'active'
    q = request.GET.get('q', '').strip()

    assignments = Assignment.objects.select_related('assignee', 'assigned_by')
    if status == 'active':
        assignments = assignments.filter(is_active=True)
    elif status == 'inactive':
        assignments = assignments.filter(is_active=False)

    if q:
        query = (
            Q(card_title__icontains=q)
            | Q(assignee__username__icontains=q)
            | Q(assigned_by__username__icontains=q)
        )
        if q.isdigit():
            query |= Q(card_id=int(q))
        assignments = assignments.filter(query)

    paginator = Paginator(assignments, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    context = {
        'page_obj': page_obj,
        'status': status,
        'q': q,
        'counts': {
            'active': Assignment.objects.filter(is_active=True).count(),
            'inactive': Assignment.objects.filter(is_active=False).count(),
            'all': Assignment.objects.count(),
        },
    }
    return render(request, 'activity/assignment_list.html', context)


def assignment_create(request):
    initial = {'assigned_by': request.user.pk} if request.user.is_authenticated else {}
    form = AssignmentForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        assignment = create_assignment(**form.cleaned_data)
        messages.success(
            request,
            f'已將「{assignment.assignee}」指派到卡片「{assignment.card_title}」。',
        )
        return redirect('activity:assignment_list')
    return render(
        request,
        'activity/assignment_form.html',
        {
            'form': form,
            'has_users': User.objects.filter(is_active=True).exists(),
        },
    )


def assignment_unassign(request, pk):
    assignment = get_object_or_404(
        Assignment.objects.select_related('assignee', 'assigned_by'),
        pk=pk,
    )
    if not assignment.is_active:
        messages.info(request, '這筆指派已經取消了。')
        return redirect('activity:assignment_list')

    initial = {'actor': request.user.pk} if request.user.is_authenticated else {}
    form = UnassignForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        unassign_assignment(assignment, actor=form.cleaned_data['actor'])
        messages.success(
            request,
            f'已取消「{assignment.assignee}」在卡片「{assignment.card_title}」的指派。',
        )
        return redirect('activity:assignment_list')

    return render(
        request,
        'activity/assignment_unassign.html',
        {
            'assignment': assignment,
            'form': form,
            'has_users': User.objects.filter(is_active=True).exists(),
        },
    )


def log_list(request):
    action = request.GET.get('action', '').strip()
    valid_actions = dict(ActivityLog.Action.choices)
    if action not in valid_actions:
        action = ''

    actor_raw = request.GET.get('actor', '').strip()
    selected_actor_id = int(actor_raw) if actor_raw.isdigit() else None
    q = request.GET.get('q', '').strip()

    logs = ActivityLog.objects.select_related('actor')
    if action:
        logs = logs.filter(action=action)
    if selected_actor_id is not None:
        logs = logs.filter(actor_id=selected_actor_id)
    if q:
        query = (
            Q(card_title__icontains=q)
            | Q(detail__icontains=q)
            | Q(actor__username__icontains=q)
        )
        if q.isdigit():
            query |= Q(card_id=int(q))
        logs = logs.filter(query)

    paginator = Paginator(logs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    context = {
        'page_obj': page_obj,
        'action': action,
        'action_choices': ActivityLog.Action.choices,
        'actors': (
            User.objects.filter(activity_logs__isnull=False)
            .distinct()
            .order_by('username')
        ),
        'selected_actor_id': selected_actor_id,
        'q': q,
    }
    return render(request, 'activity/log_list.html', context)


def log_create(request):
    initial = {'actor': request.user.pk} if request.user.is_authenticated else {}
    form = ActivityLogForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, '操作紀錄已新增。')
        return redirect('activity:log_list')
    return render(request, 'activity/log_form.html', {'form': form})
