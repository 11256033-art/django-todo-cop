from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import BoardForm, CardForm
from .models import Board, Card


def index(request):
    """看板列表。"""
    boards = Board.objects.all()
    return render(request, 'boards/index.html', {'boards': boards})


def board_create(request):
    form = BoardForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        board = form.save()
        return redirect(board)
    return render(request, 'boards/board_form.html', {'form': form, 'title': '新增看板'})


def board_detail(request, pk):
    """三欄看板：待辦 / 進行中 / 已完成。"""
    board = get_object_or_404(Board, pk=pk)
    cards = board.cards.all()
    columns = [
        {'value': value, 'label': label, 'cards': [c for c in cards if c.status == value]}
        for value, label in Card.Status.choices
    ]
    return render(request, 'boards/board_detail.html', {'board': board, 'columns': columns})


def board_update(request, pk):
    board = get_object_or_404(Board, pk=pk)
    form = BoardForm(request.POST or None, instance=board)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect(board)
    return render(request, 'boards/board_form.html', {'form': form, 'title': '編輯看板'})


def board_delete(request, pk):
    board = get_object_or_404(Board, pk=pk)
    if request.method == 'POST':
        board.delete()
        return redirect('boards:index')
    return render(request, 'boards/confirm_delete.html', {'object': board, 'kind': '看板', 'back': board.get_absolute_url()})


def card_create(request, board_pk):
    board = get_object_or_404(Board, pk=board_pk)
    initial = {'status': request.GET.get('status', Card.Status.TODO)}
    form = CardForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        card = form.save(commit=False)
        card.board = board
        card.save()
        return redirect(board)
    return render(request, 'boards/card_form.html', {'form': form, 'board': board, 'title': '新增卡片'})


def card_update(request, pk):
    card = get_object_or_404(Card, pk=pk)
    form = CardForm(request.POST or None, instance=card)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect(card.board)
    return render(request, 'boards/card_form.html', {'form': form, 'board': card.board, 'title': '編輯卡片'})


def card_delete(request, pk):
    card = get_object_or_404(Card, pk=pk)
    if request.method == 'POST':
        board = card.board
        card.delete()
        return redirect(board)
    return render(request, 'boards/confirm_delete.html', {'object': card, 'kind': '卡片', 'back': card.board.get_absolute_url()})


@require_POST
def card_move(request, pk):
    """移動卡片到指定狀態欄位。"""
    card = get_object_or_404(Card, pk=pk)
    status = request.POST.get('status')
    if status in Card.Status.values:
        card.status = status
        card.save(update_fields=['status', 'updated_at'])
    return redirect(card.board)